"""Shared dataclasses and interface types for TTS engines."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional
import numpy as np


@dataclass
class SynthesisRequest:
    text: str
    normalized_text: str
    engine: str = "omnivoice-amharic"
    mode: str = "design"  # "clone" | "design" | "random" | "preset"

    # Voice cloning
    voice_id: Optional[str] = None
    ref_audio_path: Optional[str] = None
    ref_text: Optional[str] = None

    # Fine voice design / random voice attributes
    sex: str = "female"          # female | male | androgynous
    age: str = "young_adult"     # child | teenager | young_adult | middle_aged | elderly
    emotion: str = "neutral"     # neutral | happy | excited | calm | sad | angry | fearful | whisper | storyteller
    emotion_intensity: float = 0.65  # 0.0 to 1.0
    pitch_shift: float = 0.0     # fine pitch adjustment in semitones (-8 to +8)
    formant_shift: float = 1.0   # fine vocal tract / age-sex timbre factor (0.80 to 1.25)
    speed: float = 1.0           # speaking rate (0.6 to 1.6)
    warmth: float = 0.0          # spectral warmth / brightness (-1.0 to +1.0)
    seed: Optional[int] = None   # random seed (None = random new voice every click)

    # Model-specific knobs
    num_steps: int = 32
    guidance_scale: float = 2.0
    edge_voice: str = "am-ET-MekdesNeural"
    apply_acoustic_shaping: bool = True


@dataclass
class SynthesisResult:
    audio: np.ndarray            # 1D float32 array in [-1, 1]
    sample_rate: int
    engine_used: str
    voice_label: str
    seed_used: int
    normalized_text: str
    instruct_used: Optional[str] = None
    meta: dict[str, Any] = field(default_factory=dict)
