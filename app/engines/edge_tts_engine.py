"""Microsoft Edge TTS engine powered by rany2/edge-tts."""
from __future__ import annotations

import asyncio
import random
from typing import Any

import edge_tts
import numpy as np

from app.audio_fx import decode_audio_bytes, shape_voice_acoustics
from app.config import AGE_PROFILES, EMOTION_PROFILES, SEX_PROFILES
from app.engines.base import SynthesisRequest, SynthesisResult

EDGE_AMHARIC_VOICES = [
    {
        "short_name": "am-ET-MekdesNeural",
        "label": "Mekdes (Female, Amharic Neural)",
        "gender": "Female",
        "locale": "am-ET",
    },
    {
        "short_name": "am-ET-AmehaNeural",
        "label": "Ameha (Male, Amharic Neural)",
        "gender": "Male",
        "locale": "am-ET",
    },
]


class EdgeTTSEngine:
    engine_id = "edge-tts"

    def __init__(self) -> None:
        self._voices_cache: list[dict[str, Any]] = []

    async def list_voices(self, locale_prefix: str = "am") -> list[dict[str, Any]]:
        if not self._voices_cache:
            try:
                all_voices = await edge_tts.list_voices()
                self._voices_cache = [
                    {
                        "short_name": v["ShortName"],
                        "label": f"{v.get('FriendlyName', v['ShortName'])}",
                        "gender": v.get("Gender", "Unknown"),
                        "locale": v.get("Locale", ""),
                    }
                    for v in all_voices
                ]
            except Exception:
                return EDGE_AMHARIC_VOICES
        if locale_prefix:
            filtered = [v for v in self._voices_cache if v["locale"].lower().startswith(locale_prefix.lower())]
            return filtered or EDGE_AMHARIC_VOICES
        return self._voices_cache

    async def synthesize(self, req: SynthesisRequest) -> SynthesisResult:
        text = req.normalized_text or req.text
        seed_used = req.seed if req.seed is not None else random.randint(1, 2**31 - 1)
        rng = random.Random(seed_used)

        # Pick Edge voice based on sex / mode
        voice = req.edge_voice or "am-ET-MekdesNeural"
        if req.mode in ("design", "random"):
            if req.sex == "male":
                voice = "am-ET-AmehaNeural"
            elif req.sex == "female":
                voice = "am-ET-MekdesNeural"

        emo = EMOTION_PROFILES.get(req.emotion, EMOTION_PROFILES["neutral"])
        age_prof = AGE_PROFILES.get(req.age, AGE_PROFILES["young_adult"])
        sex_prof = SEX_PROFILES.get(req.sex, SEX_PROFILES["female"])
        intensity = float(np.clip(req.emotion_intensity, 0.0, 1.5))

        # Native Edge-TTS rate & pitch adjustments
        total_rate = float(req.speed) * (1.0 + (emo["speed_mult"] - 1.0) * intensity) * age_prof["speed_mult"]
        rate_pct = int(round((np.clip(total_rate, 0.55, 1.75) - 1.0) * 100.0))
        rate_str = f"{rate_pct:+d}%"

        # Map mild pitch into Edge-TTS Hz param, deeper age/sex timbre into PSOLA
        edge_pitch_hz = int(round((emo["pitch_offset"] * intensity) * 4.5 + req.pitch_shift * 3.0))
        if req.mode == "random":
            edge_pitch_hz += rng.randint(-12, 12)
        edge_pitch_hz = int(np.clip(edge_pitch_hz, -50, 50))
        pitch_str = f"{edge_pitch_hz:+d}Hz"

        communicate = edge_tts.Communicate(
            text=text,
            voice=voice,
            rate=rate_str,
            pitch=pitch_str,
            volume="+0%",
        )

        mp3_chunks: list[bytes] = []
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                mp3_chunks.append(chunk["data"])

        if not mp3_chunks:
            raise RuntimeError(
                "Edge TTS returned no audio. Verify your internet connection or use one of the local offline engines."
            )

        wav, sr = decode_audio_bytes(b"".join(mp3_chunks), target_sr=24000, filename_hint="edge.mp3")

        # Fine age/sex/emotion acoustic shaping if requested
        if req.apply_acoustic_shaping:
            # Since Ameha (Male) and Mekdes (Female) already carry base male/female voice,
            # apply only relative age shift + user pitch/formant/emotion shaping.
            base_sex_is_male = "Ameha" in voice
            rel_sex_pitch = 0.0
            rel_sex_formant = 1.0
            if req.sex == "androgynous":
                rel_sex_pitch = 1.4 if base_sex_is_male else -1.4
                rel_sex_formant = 1.05 if base_sex_is_male else 0.95

            rand_pitch = rng.uniform(-1.1, 1.1) if req.mode == "random" else 0.0
            rand_fmt = rng.uniform(0.95, 1.05) if req.mode == "random" else 1.0

            pitch_st = (
                age_prof["pitch_shift_semitones"]
                + rel_sex_pitch
                + req.pitch_shift * 0.5
                + rand_pitch
            )
            formant_r = (
                age_prof["formant_shift"]
                * rel_sex_formant
                * req.formant_shift
                * rand_fmt
            )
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
                speed=1.0,  # already handled cleanly by Edge-TTS rate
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
            engine_used="edge-tts",
            voice_label=f"Edge TTS ({voice})",
            seed_used=seed_used,
            normalized_text=text,
            meta={"voice": voice, "rate": rate_str, "pitch": pitch_str},
        )
