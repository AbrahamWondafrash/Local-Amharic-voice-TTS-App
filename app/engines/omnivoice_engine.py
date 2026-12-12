"""OmniVoice TTS engine supporting both Lab-et/omnivoice-amharic and k2-fsa/OmniVoice."""
from __future__ import annotations

import os
import random
import threading
from pathlib import Path
from typing import Any, Optional

import numpy as np

from app.audio_fx import ensure_ffmpeg_on_path, shape_voice_acoustics
from app.config import AGE_PROFILES, EMOTION_PROFILES, LOCAL_REPOS_DIR, MODELS_CACHE_DIR, SEX_PROFILES
from app.engines.base import SynthesisRequest, SynthesisResult
from app.text_normalizer import split_sentences
from app.voice_profiles import VoiceProfileStore


def _resolve_local_model_source(repo_id: str) -> str:
    """Return a local model directory if cached on disk, else the Hugging Face repo ID."""
    local_dir = LOCAL_REPOS_DIR / repo_id.replace("/", "--")
    if (local_dir / "model.safetensors").exists():
        return str(local_dir)

    hf_home = Path(os.environ.get("HF_HOME", str(MODELS_CACHE_DIR / "huggingface")))
    snapshots_dir = hf_home / "hub" / f"models--{repo_id.replace('/', '--')}" / "snapshots"
    if snapshots_dir.is_dir():
        for snap in sorted(snapshots_dir.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True):
            if (snap / "model.safetensors").exists():
                return str(snap)
    return repo_id


class OmniVoiceEngine:
    """Manages Lab-et/omnivoice-amharic and k2-fsa/OmniVoice with VRAM caching."""

    REPO_MAP = {
        "omnivoice-amharic": "Lab-et/omnivoice-amharic",
        "omnivoice-base": "k2-fsa/OmniVoice",
    }

    def __init__(self, voice_store: VoiceProfileStore) -> None:
        self.voice_store = voice_store
        self._lock = threading.Lock()
        self._models: dict[str, Any] = {}
        self._active_engine_id: Optional[str] = None
        self._device = None
        self._dtype = None

    def _ensure_device(self) -> tuple[str, Any]:
        import torch

        if self._device is None:
            self._device = "cuda:0" if torch.cuda.is_available() else "cpu"
            self._dtype = torch.float16 if torch.cuda.is_available() else torch.float32
        return self._device, self._dtype

    def is_loaded(self, engine_id: str) -> bool:
        return engine_id in self._models

    def loaded_engines(self) -> list[str]:
        return list(self._models.keys())

    def load(self, engine_id: str = "omnivoice-amharic") -> Any:
        if engine_id not in self.REPO_MAP:
            raise ValueError(f"Unknown OmniVoice engine id: {engine_id}")

        import torch

        device, dtype = self._ensure_device()
        with self._lock:
            if engine_id in self._models:
                self._active_engine_id = engine_id
                return self._models[engine_id]

            # Keep only 1 OmniVoice model resident on GPU by default to conserve VRAM
            if self._models and torch.cuda.is_available():
                self._models.clear()
                torch.cuda.empty_cache()

            os.environ.setdefault("USE_HUB_KERNELS", "NO")
            ensure_ffmpeg_on_path()
            from omnivoice import OmniVoice

            repo_id = self.REPO_MAP[engine_id]
            src = _resolve_local_model_source(repo_id)
            model = OmniVoice.from_pretrained(
                src,
                device_map=device,
                dtype=dtype,
                load_asr=False,
                use_kernels=False,
            )
            model.eval()
            self._models[engine_id] = model
            self._active_engine_id = engine_id
            return model

    def unload(self, engine_id: Optional[str] = None) -> None:
        import torch

        with self._lock:
            if engine_id is None:
                self._models.clear()
                self._active_engine_id = None
            elif engine_id in self._models:
                del self._models[engine_id]
                if self._active_engine_id == engine_id:
                    self._active_engine_id = None
            if torch.cuda.is_available():
                torch.cuda.empty_cache()

    def _build_instruct(self, req: SynthesisRequest, rng: random.Random) -> Optional[str]:
        parts: list[str] = []
        sex_prof = SEX_PROFILES.get(req.sex, SEX_PROFILES["female"])
        age_prof = AGE_PROFILES.get(req.age, AGE_PROFILES["young_adult"])
        emo_prof = EMOTION_PROFILES.get(req.emotion, EMOTION_PROFILES["neutral"])

        if sex_prof["instruct"]:
            parts.append(sex_prof["instruct"])
        if age_prof["instruct"]:
            parts.append(age_prof["instruct"])

        # Pitch instruction from emotion + explicit pitch slider + random jitter
        pitch_score = req.pitch_shift + emo_prof["pitch_offset"] * req.emotion_intensity
        if req.mode == "random":
            pitch_score += rng.uniform(-1.5, 1.5)

        if pitch_score <= -3.0:
            parts.append("very low pitch")
        elif pitch_score <= -1.0:
            parts.append("low pitch")
        elif pitch_score >= 3.0:
            parts.append("very high pitch")
        elif pitch_score >= 1.2:
            parts.append("high pitch")
        else:
            parts.append(emo_prof.get("pitch_hint", "moderate pitch"))

        if emo_prof.get("instruct_style"):
            parts.append(emo_prof["instruct_style"])

        return ", ".join(parts) if parts else None

    def _get_or_create_prompt(self, model: Any, engine_id: str, req: SynthesisRequest):
        from omnivoice import VoiceClonePrompt

        if req.voice_id:
            meta = self.voice_store.get_voice(req.voice_id)
            if not meta or not meta.get("audio_exists"):
                raise FileNotFoundError(f"Saved voice '{req.voice_id}' not found or missing audio.")
            cache_path = self.voice_store.get_prompt_cache_path(req.voice_id, engine_id)
            if cache_path.exists():
                try:
                    return VoiceClonePrompt.load(str(cache_path), map_location="cpu"), meta["name"]
                except Exception:
                    cache_path.unlink(missing_ok=True)

            # Passing "" instead of None avoids loading a separate 1.5GB Whisper model
            # while still encoding the speaker's audio tokens cleanly.
            ref_text = meta.get("ref_text", "") or ""
            prompt = model.create_voice_clone_prompt(
                ref_audio=meta["audio_path"],
                ref_text=ref_text,
                preprocess_prompt=True,
            )
            prompt.save(str(cache_path))
            return prompt, meta["name"]

        if req.ref_audio_path and Path(req.ref_audio_path).exists():
            ref_text = (req.ref_text or "").strip()
            prompt = model.create_voice_clone_prompt(
                ref_audio=req.ref_audio_path,
                ref_text=ref_text,
                preprocess_prompt=True,
            )
            return prompt, "Reference Audio"

        raise ValueError("Clone mode requires either a saved voice_id or a reference audio file.")

    def synthesize(self, req: SynthesisRequest) -> SynthesisResult:
        import torch
        from omnivoice import OmniVoiceGenerationConfig

        engine_id = req.engine if req.engine in self.REPO_MAP else "omnivoice-amharic"
        model = self.load(engine_id)

        text = req.normalized_text or req.text
        seed_used = req.seed if req.seed is not None else random.randint(1, 2**31 - 1)
        rng = random.Random(seed_used)

        emo = EMOTION_PROFILES.get(req.emotion, EMOTION_PROFILES["neutral"])
        age_prof = AGE_PROFILES.get(req.age, AGE_PROFILES["young_adult"])
        sex_prof = SEX_PROFILES.get(req.sex, SEX_PROFILES["female"])
        intensity = float(np.clip(req.emotion_intensity, 0.0, 1.5))

        # Generative decoding parameters
        class_temp = emo["class_temperature"]
        pos_temp = emo["position_temperature"]
        if req.mode == "random":
            class_temp = max(class_temp, 0.35)
            pos_temp = max(pos_temp, 5.5)

        gen_speed = float(req.speed) * (1.0 + (emo["speed_mult"] - 1.0) * intensity) * age_prof["speed_mult"]
        gen_speed = float(np.clip(gen_speed, 0.65, 1.55))

        gen_config = OmniVoiceGenerationConfig(
            num_step=int(np.clip(req.num_steps, 8, 64)),
            guidance_scale=float(np.clip(req.guidance_scale or emo["guidance_scale"], 0.5, 4.0)),
            class_temperature=float(class_temp),
            position_temperature=float(pos_temp),
            denoise=True,
            preprocess_prompt=True,
            postprocess_output=True,
        )

        voice_clone_prompt = None
        instruct: Optional[str] = None
        voice_label = "Auto Voice"

        if req.mode == "clone":
            voice_clone_prompt, voice_label = self._get_or_create_prompt(model, engine_id, req)
        else:
            instruct = self._build_instruct(req, rng)
            voice_label = f"{sex_prof['label']} · {age_prof['label']} · {emo['label']}"

        # Split long paragraphs cleanly at sentence boundaries so prosody stays natural,
        # while maintaining speaker identity across chunks when no ref_audio was given.
        chunks = split_sentences(text) or [text]
        sr = int(model.sampling_rate or 24000)
        gap = np.zeros(int(sr * 0.16), dtype=np.float32)
        audio_parts: list[np.ndarray] = []

        with self._lock:
            torch.manual_seed(seed_used)
            if torch.cuda.is_available():
                torch.cuda.manual_seed_all(seed_used)

            first_chunk_prompt = voice_clone_prompt
            for idx, chunk in enumerate(chunks):
                kw: dict[str, Any] = {
                    "text": chunk,
                    "language": "am",
                    "speed": gen_speed,
                    "generation_config": gen_config,
                }
                if first_chunk_prompt is not None:
                    kw["voice_clone_prompt"] = first_chunk_prompt
                elif instruct:
                    kw["instruct"] = instruct

                generated = model.generate(**kw)
                wav_chunk = np.asarray(generated[0], dtype=np.float32)
                audio_parts.append(wav_chunk)

                # If multi-sentence without an explicit voice prompt, lock speaker timbre
                # to sentence 0 so the voice doesn't drift across sentences!
                if first_chunk_prompt is None and idx == 0 and len(chunks) > 1 and len(wav_chunk) >= int(sr * 1.2):
                    try:
                        first_chunk_prompt = model.create_voice_clone_prompt(
                            ref_audio=(torch.from_numpy(wav_chunk).unsqueeze(0), sr),
                            ref_text=chunk,
                            preprocess_prompt=True,
                        )
                    except Exception:
                        pass

                if idx < len(chunks) - 1:
                    audio_parts.append(gap)

        wav = np.concatenate(audio_parts).astype(np.float32)

        # Fine acoustic & emotional shaping
        # OmniVoice natively models sex/age/whisper via `instruct` and speaker cloning via prompt,
        # so we avoid double-shifting age/sex pitch/formants and apply only subtle emotion prosody,
        # random timbre variation (in random mode), and explicit user pitch/formant/warmth sliders.
        if req.apply_acoustic_shaping:
            if req.mode == "clone":
                pitch_st = (emo["pitch_offset"] * intensity * 0.55) + req.pitch_shift
                formant_r = req.formant_shift
                whisper_amt = emo["whisper_mix"] * intensity
            else:
                rand_pitch = rng.uniform(-0.7, 0.7) if req.mode == "random" else 0.0
                rand_fmt = rng.uniform(0.96, 1.04) if req.mode == "random" else 1.0

                # Subtle fine age/sex emphasis beyond neural instruct only when explicitly desired
                pitch_st = (
                    (emo["pitch_offset"] * intensity * 0.45)
                    + req.pitch_shift
                    + rand_pitch
                )
                formant_r = req.formant_shift * rand_fmt
                # Neural instruct already adds whisper when emotion=="whisper"
                whisper_amt = 0.0 if req.emotion == "whisper" else (emo["whisper_mix"] * intensity)

            pitch_range = 1.0
            if req.emotion in ("happy", "excited", "angry", "storyteller"):
                pitch_range = 1.0 + 0.28 * intensity
            elif req.emotion in ("sad", "calm"):
                pitch_range = max(0.70, 1.0 - 0.20 * intensity)

            wav = shape_voice_acoustics(
                wav,
                sr,
                pitch_semitones=pitch_st,
                formant_ratio=formant_r,
                speed=1.0,  # speed already applied during OmniVoice duration estimation
                pitch_range_factor=pitch_range,
                energy_db=emo["energy_db"] * intensity * 0.75,
                brightness=emo["brightness"] * intensity * 0.75,
                warmth=(emo["warmth"] * intensity * 0.75) + req.warmth * 0.6,
                whisper_mix=whisper_amt,
                seed=seed_used,
            )

        return SynthesisResult(
            audio=wav,
            sample_rate=sr,
            engine_used=engine_id,
            voice_label=voice_label,
            seed_used=seed_used,
            normalized_text=text,
            instruct_used=instruct,
            meta={"speed": gen_speed, "num_steps": gen_config.num_step},
        )
