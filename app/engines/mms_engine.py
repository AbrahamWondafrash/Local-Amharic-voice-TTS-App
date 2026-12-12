"""Meta MMS-TTS Amharic (facebook/mms-tts-amh) offline lightweight engine."""
from __future__ import annotations

import random
import threading
from typing import Optional

import numpy as np

from app.audio_fx import resample_audio, shape_voice_acoustics
from app.config import AGE_PROFILES, EMOTION_PROFILES, LOCAL_REPOS_DIR, SEX_PROFILES
from app.engines.base import SynthesisRequest, SynthesisResult
from app.text_normalizer import split_sentences


class MMSEngine:
    engine_id = "mms-amharic"
    repo_id = "facebook/mms-tts-amh"

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._model = None
        self._tokenizer = None
        self._device = None

    def is_loaded(self) -> bool:
        return self._model is not None

    def load(self) -> None:
        import torch

        with self._lock:
            if self._model is not None:
                return
            from transformers import AutoTokenizer, VitsModel

            local_dir = LOCAL_REPOS_DIR / "facebook--mms-tts-amh"
            src = str(local_dir) if (local_dir / "model.safetensors").exists() else self.repo_id

            self._device = "cuda" if torch.cuda.is_available() else "cpu"
            self._tokenizer = AutoTokenizer.from_pretrained(src)
            self._model = VitsModel.from_pretrained(src).to(self._device)
            self._model.eval()

    def unload(self) -> None:
        import torch

        with self._lock:
            self._model = None
            self._tokenizer = None
            if torch.cuda.is_available():
                torch.cuda.empty_cache()

    def synthesize(self, req: SynthesisRequest) -> SynthesisResult:
        import torch

        self.load()
        text = req.normalized_text or req.text
        seed_used = req.seed if req.seed is not None else random.randint(1, 2**31 - 1)
        rng = random.Random(seed_used)

        chunks = split_sentences(text) or [text]
        native_sr = int(self._model.config.sampling_rate)
        gap = np.zeros(int(native_sr * 0.18), dtype=np.float32)
        wavs: list[np.ndarray] = []

        # Map speed to VITS speaking_rate (higher = slower in VITS duration predictor)
        emo = EMOTION_PROFILES.get(req.emotion, EMOTION_PROFILES["neutral"])
        age_prof = AGE_PROFILES.get(req.age, AGE_PROFILES["young_adult"])
        sex_prof = SEX_PROFILES.get(req.sex, SEX_PROFILES["female"])
        intensity = float(np.clip(req.emotion_intensity, 0.0, 1.5))

        target_speed = float(req.speed) * (1.0 + (emo["speed_mult"] - 1.0) * intensity) * age_prof["speed_mult"]
        target_speed = float(np.clip(target_speed, 0.65, 1.55))

        with self._lock:
            torch.manual_seed(seed_used)
            self._model.speaking_rate = 1.0 / target_speed
            self._model.noise_scale = 0.667 + (0.18 if req.mode == "random" else 0.0)
            for i, chunk in enumerate(chunks):
                inputs = self._tokenizer(chunk, return_tensors="pt")
                inputs = {k: v.to(self._device) for k, v in inputs.items()}
                with torch.no_grad():
                    out = self._model(**inputs).waveform
                arr = out.squeeze().detach().cpu().float().numpy()
                wavs.append(arr)
                if i < len(chunks) - 1:
                    wavs.append(gap)

        wav = np.concatenate(wavs).astype(np.float32)
        wav = resample_audio(wav, native_sr, 24000)
        sr = 24000

        if req.apply_acoustic_shaping:
            # MMS baseline is a neutral adult male voice (~120 Hz)
            rel_sex_pitch = 0.0
            rel_sex_fmt = 1.0
            if req.sex == "female":
                rel_sex_pitch = 5.2
                rel_sex_fmt = 1.16
            elif req.sex == "androgynous":
                rel_sex_pitch = 2.4
                rel_sex_fmt = 1.07

            rand_pitch = rng.uniform(-1.5, 1.5) if req.mode == "random" else 0.0
            rand_fmt = rng.uniform(0.94, 1.06) if req.mode == "random" else 1.0

            pitch_st = (
                age_prof["pitch_shift_semitones"]
                + rel_sex_pitch
                + emo["pitch_offset"] * intensity
                + req.pitch_shift
                + rand_pitch
            )
            formant_r = age_prof["formant_shift"] * rel_sex_fmt * req.formant_shift * rand_fmt
            pitch_range = 1.0
            if req.emotion in ("happy", "excited", "angry", "storyteller"):
                pitch_range = 1.0 + 0.35 * intensity
            elif req.emotion in ("sad", "calm"):
                pitch_range = max(0.65, 1.0 - 0.25 * intensity)

            wav = shape_voice_acoustics(
                wav,
                sr,
                pitch_semitones=pitch_st,
                formant_ratio=formant_r,
                speed=1.0,  # speaking_rate handled by VITS
                pitch_range_factor=pitch_range,
                energy_db=emo["energy_db"] * intensity,
                brightness=emo["brightness"] * intensity,
                warmth=(emo["warmth"] * intensity) + req.warmth * 0.6,
                whisper_mix=emo["whisper_mix"] * intensity,
                seed=seed_used,
            )

        return SynthesisResult(
            audio=wav,
            sample_rate=sr,
            engine_used="mms-amharic",
            voice_label=f"MMS Amharic ({sex_prof['label']}, {age_prof['label']})",
            seed_used=seed_used,
            normalized_text=text,
        )
