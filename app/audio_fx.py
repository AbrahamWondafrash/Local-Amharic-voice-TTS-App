"""Audio decoding, multi-format export, waveform peaks, and acoustic voice shaping."""
from __future__ import annotations

import io
import math
import subprocess
import tempfile
from pathlib import Path
from typing import Optional

import numpy as np
import soundfile as sf
from scipy import signal

try:
    import imageio_ffmpeg
except ImportError:  # pragma: no cover
    imageio_ffmpeg = None

try:
    import parselmouth
    from parselmouth.praat import call as praat_call
    HAS_PARSELMOUTH = True
except ImportError:  # pragma: no cover
    parselmouth = None
    praat_call = None
    HAS_PARSELMOUTH = False

try:
    import librosa
    HAS_LIBROSA = True
except ImportError:  # pragma: no cover
    librosa = None
    HAS_LIBROSA = False


MIME_TYPES = {
    "wav": "audio/wav",
    "mp3": "audio/mpeg",
    "ogg": "audio/ogg",
    "flac": "audio/flac",
    "m4a": "audio/mp4",
}


def get_ffmpeg_exe() -> Optional[str]:
    if imageio_ffmpeg is not None:
        try:
            exe = imageio_ffmpeg.get_ffmpeg_exe()
            if exe and Path(exe).exists():
                return exe
        except Exception:
            pass
    import shutil
    return shutil.which("ffmpeg")


def ensure_ffmpeg_on_path() -> None:
    """Ensure imageio-ffmpeg's bundled binary directory is visible to pydub/omnivoice."""
    import os

    exe = get_ffmpeg_exe()
    if exe:
        parent = str(Path(exe).parent)
        cur_path = os.environ.get("PATH", "")
        if parent not in cur_path.split(os.pathsep):
            os.environ["PATH"] = parent + os.pathsep + cur_path
        try:
            from pydub import AudioSegment

            AudioSegment.converter = exe
            AudioSegment.ffmpeg = exe
        except Exception:
            pass


def resample_audio(audio: np.ndarray, orig_sr: int, target_sr: int) -> np.ndarray:
    audio = np.asarray(audio, dtype=np.float32)
    if orig_sr == target_sr or len(audio) == 0:
        return audio
    g = math.gcd(int(orig_sr), int(target_sr))
    up = int(target_sr) // g
    down = int(orig_sr) // g
    return signal.resample_poly(audio, up, down).astype(np.float32)


def trim_silence(audio: np.ndarray, sr: int, top_db: float = 34.0, pad_ms: int = 80) -> np.ndarray:
    audio = np.asarray(audio, dtype=np.float32)
    if len(audio) == 0:
        return audio
    peak = float(np.max(np.abs(audio)))
    if peak < 1e-6:
        return audio
    thresh = peak * (10.0 ** (-top_db / 20.0))
    frame = max(1, int(sr * 0.02))
    hop = max(1, frame // 2)
    active_indices = []
    for start in range(0, len(audio), hop):
        end = min(len(audio), start + frame)
        rms = float(np.sqrt(np.mean(audio[start:end] ** 2)))
        if rms > thresh:
            active_indices.append((start, end))
    if not active_indices:
        return audio
    pad = int(sr * pad_ms / 1000.0)
    s_idx = max(0, active_indices[0][0] - pad)
    e_idx = min(len(audio), active_indices[-1][1] + pad)
    return audio[s_idx:e_idx]


def normalize_rms(audio: np.ndarray, target_rms: float = 0.11, max_peak: float = 0.94) -> np.ndarray:
    audio = np.asarray(audio, dtype=np.float32)
    if len(audio) == 0:
        return audio
    audio = audio - float(np.mean(audio))
    rms = float(np.sqrt(np.mean(audio ** 2)))
    if rms > 1e-6:
        audio = audio * (target_rms / rms)
    peak = float(np.max(np.abs(audio)))
    if peak > max_peak:
        audio = audio * (max_peak / peak)
    return np.clip(audio, -1.0, 1.0).astype(np.float32)


def decode_audio_bytes(data: bytes, target_sr: int = 24000, filename_hint: str = "") -> tuple[np.ndarray, int]:
    """Decode WAV/FLAC/OGG/MP3/WebM/M4A bytes into mono float32 audio at target_sr."""
    try:
        audio, sr = sf.read(io.BytesIO(data), dtype="float32", always_2d=False)
        if audio.ndim > 1:
            audio = np.mean(audio, axis=1)
        if sr != target_sr:
            audio = resample_audio(audio, sr, target_sr)
        return audio.astype(np.float32), target_sr
    except Exception:
        pass

    ffmpeg_exe = get_ffmpeg_exe()
    if not ffmpeg_exe:
        raise RuntimeError("Cannot decode compressed audio without ffmpeg / imageio-ffmpeg.")

    suffix = Path(filename_hint).suffix if filename_hint else ".webm"
    if not suffix:
        suffix = ".webm"
    with tempfile.TemporaryDirectory() as tmp:
        in_path = Path(tmp) / f"input{suffix}"
        out_path = Path(tmp) / "decoded.wav"
        in_path.write_bytes(data)
        cmd = [
            ffmpeg_exe,
            "-y",
            "-i", str(in_path),
            "-ac", "1",
            "-ar", str(target_sr),
            "-f", "wav",
            str(out_path),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.returncode != 0 or not out_path.exists():
            raise RuntimeError(f"Audio decode failed: {proc.stderr[-300:]}")
        audio, sr = sf.read(str(out_path), dtype="float32")
        if audio.ndim > 1:
            audio = np.mean(audio, axis=1)
        return audio.astype(np.float32), sr


def prepare_reference_audio(
    clips: list[tuple[bytes, str]],
    target_sr: int = 24000,
    max_duration_sec: float = 12.0,
) -> tuple[bytes, float, int]:
    """Decode, clean, stitch, and normalize 1+ reference clips into a clean WAV."""
    segments: list[np.ndarray] = []
    gap = np.zeros(int(target_sr * 0.18), dtype=np.float32)

    for raw_bytes, fname in clips:
        wav, _ = decode_audio_bytes(raw_bytes, target_sr=target_sr, filename_hint=fname)
        wav = trim_silence(wav, target_sr, top_db=34.0, pad_ms=70)
        if len(wav) < int(target_sr * 0.4):
            continue
        wav = normalize_rms(wav, target_rms=0.11, max_peak=0.92)
        if segments:
            segments.append(gap)
        segments.append(wav)

    if not segments:
        raise ValueError("No usable speech detected in the uploaded/recorded audio (need at least 1 second of voice).")

    combined = np.concatenate(segments)
    max_samples = int(max_duration_sec * target_sr)
    if len(combined) > max_samples:
        combined = combined[:max_samples]
        fade = min(int(target_sr * 0.05), len(combined))
        combined[-fade:] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)

    combined = normalize_rms(combined, target_rms=0.11, max_peak=0.92)
    buf = io.BytesIO()
    sf.write(buf, combined, target_sr, format="WAV", subtype="PCM_16")
    duration_sec = len(combined) / float(target_sr)
    return buf.getvalue(), duration_sec, target_sr


def _apply_tilt_and_warmth(
    audio: np.ndarray,
    sr: int,
    brightness: float = 0.0,
    warmth: float = 0.0,
) -> np.ndarray:
    """Gentle spectral tilt / warmth EQ without harshness."""
    if len(audio) < 64 or (abs(brightness) < 0.03 and abs(warmth) < 0.03):
        return audio

    out = audio.astype(np.float64)
    nyq = sr * 0.5
    if abs(warmth) >= 0.03:
        # Low-shelf warmth boost/cut around 260 Hz
        wc = min(0.8, 260.0 / nyq)
        b, a = signal.butter(2, wc, btype="low")
        low = signal.lfilter(b, a, out)
        out = out + (warmth * 0.42) * low

    if abs(brightness) >= 0.03:
        # High-shelf air / intensity around 2600 Hz
        wc = min(0.85, 2600.0 / nyq)
        b, a = signal.butter(2, wc, btype="high")
        high = signal.lfilter(b, a, out)
        out = out + (brightness * 0.38) * high

    return np.clip(out, -1.0, 1.0).astype(np.float32)


def _apply_whisper_texture(audio: np.ndarray, sr: int, mix: float, seed: int = 42) -> np.ndarray:
    """Blend subtle envelope-following breathy aspiration for whisper/intimate feel."""
    if mix <= 0.01 or len(audio) < 64:
        return audio
    rng = np.random.default_rng(seed)
    noise = rng.standard_normal(len(audio)).astype(np.float32)
    # Band-shape noise to vocal breath band (700 Hz - 5500 Hz)
    nyq = sr * 0.5
    low_c = min(0.8, 700.0 / nyq)
    high_c = min(0.92, 5500.0 / nyq)
    if high_c > low_c + 0.05:
        b, a = signal.butter(2, [low_c, high_c], btype="band")
        noise = signal.lfilter(b, a, noise).astype(np.float32)
    # Envelope follower
    env = np.abs(audio)
    win = max(1, int(sr * 0.025))
    kernel = np.ones(win, dtype=np.float32) / float(win)
    env = np.convolve(env, kernel, mode="same")
    # Whisper softens voiced fundamental and adds breathy air
    breathy = noise * (env * 1.45)
    voiced_gain = max(0.28, 1.0 - 0.65 * mix)
    blended = audio * voiced_gain + breathy * (0.75 * mix)
    return blended.astype(np.float32)


def shape_voice_acoustics(
    audio: np.ndarray,
    sr: int,
    *,
    pitch_semitones: float = 0.0,
    formant_ratio: float = 1.0,
    speed: float = 1.0,
    pitch_range_factor: float = 1.0,
    energy_db: float = 0.0,
    brightness: float = 0.0,
    warmth: float = 0.0,
    whisper_mix: float = 0.0,
    seed: int = 42,
) -> np.ndarray:
    """Apply natural PSOLA formant/pitch/prosody/emotion shaping."""
    out = np.asarray(audio, dtype=np.float32).copy()
    if len(out) < max(256, int(sr * 0.08)):
        return out

    needs_psola = (
        abs(pitch_semitones) > 0.08
        or abs(formant_ratio - 1.0) > 0.015
        or abs(speed - 1.0) > 0.015
        or abs(pitch_range_factor - 1.0) > 0.03
    )

    if needs_psola and HAS_PARSELMOUTH:
        try:
            snd = parselmouth.Sound(out.astype(np.float64), sampling_frequency=float(sr))
            pitch = praat_call(snd, "To Pitch", 0.0, 60.0, 600.0)
            median_hz = praat_call(pitch, "Get quantile", 0.0, 0.0, 0.5, "Hertz")
            if not np.isfinite(median_hz) or median_hz <= 40.0:
                median_hz = 165.0
            new_median_hz = float(np.clip(median_hz * (2.0 ** (pitch_semitones / 12.0)), 65.0, 520.0))
            fmt_ratio = float(np.clip(formant_ratio, 0.72, 1.38))
            rng_factor = float(np.clip(pitch_range_factor, 0.55, 1.65))
            dur_factor = float(np.clip(1.0 / max(0.55, speed), 0.55, 1.75))
            changed = praat_call(
                snd,
                "Change gender",
                60.0,
                600.0,
                fmt_ratio,
                new_median_hz,
                rng_factor,
                dur_factor,
            )
            psola_wav = changed.values[0].astype(np.float32)
            if len(psola_wav) > 0 and np.all(np.isfinite(psola_wav)):
                out = psola_wav
        except Exception:
            # Clean fallback to librosa if Praat fails on very short/noisy clips
            if HAS_LIBROSA:
                if abs(speed - 1.0) > 0.02:
                    out = librosa.effects.time_stretch(out, rate=float(np.clip(speed, 0.6, 1.6)))
                if abs(pitch_semitones) > 0.08:
                    out = librosa.effects.pitch_shift(out, sr=sr, n_steps=float(pitch_semitones))
    elif needs_psola and HAS_LIBROSA:
        if abs(speed - 1.0) > 0.02:
            out = librosa.effects.time_stretch(out, rate=float(np.clip(speed, 0.6, 1.6)))
        if abs(pitch_semitones) > 0.08:
            out = librosa.effects.pitch_shift(out, sr=sr, n_steps=float(pitch_semitones))

    out = _apply_whisper_texture(out, sr, whisper_mix, seed=seed)
    out = _apply_tilt_and_warmth(out, sr, brightness=brightness, warmth=warmth)

    if abs(energy_db) > 0.05:
        out = out * (10.0 ** (float(np.clip(energy_db, -12.0, 12.0)) / 20.0))

    # Gentle soft limiter + DC removal
    out = out - float(np.mean(out))
    peak = float(np.max(np.abs(out)))
    if peak > 0.94:
        out = np.tanh(out / peak * 1.15) * 0.92
    return np.clip(out, -1.0, 1.0).astype(np.float32)


def export_audio_bytes(audio: np.ndarray, sr: int, fmt: str = "wav") -> tuple[bytes, str, str]:
    """Export float32 mono waveform to wav, mp3, ogg, flac, or m4a."""
    fmt = fmt.lower().strip().lstrip(".")
    if fmt not in MIME_TYPES:
        fmt = "wav"
    audio = np.clip(np.asarray(audio, dtype=np.float32), -1.0, 1.0)

    if fmt in ("wav", "flac"):
        buf = io.BytesIO()
        sf.write(buf, audio, sr, format=fmt.upper(), subtype="PCM_16")
        return buf.getvalue(), MIME_TYPES[fmt], fmt

    if fmt == "ogg":
        try:
            buf = io.BytesIO()
            sf.write(buf, audio, sr, format="OGG", subtype="VORBIS")
            return buf.getvalue(), MIME_TYPES["ogg"], "ogg"
        except Exception:
            pass

    ffmpeg_exe = get_ffmpeg_exe()
    if not ffmpeg_exe:
        raise RuntimeError(f"FFmpeg is required to export '{fmt}' files.")

    with tempfile.TemporaryDirectory() as tmp:
        in_wav = Path(tmp) / "source.wav"
        out_file = Path(tmp) / f"export.{fmt}"
        sf.write(str(in_wav), audio, sr, format="WAV", subtype="PCM_16")
        codec_args = {
            "mp3": ["-c:a", "libmp3lame", "-b:a", "192k"],
            "ogg": ["-c:a", "libvorbis", "-q:a", "6"],
            "m4a": ["-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart"],
        }[fmt]
        cmd = [ffmpeg_exe, "-y", "-i", str(in_wav), *codec_args, str(out_file)]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.returncode != 0 or not out_file.exists():
            raise RuntimeError(f"Failed to encode {fmt}: {proc.stderr[-300:]}")
        return out_file.read_bytes(), MIME_TYPES[fmt], fmt


def compute_waveform_peaks(audio: np.ndarray, num_bins: int = 96) -> list[float]:
    audio = np.asarray(audio, dtype=np.float32)
    if len(audio) == 0:
        return [0.0] * num_bins
    chunks = np.array_split(np.abs(audio), num_bins)
    peaks = [float(np.max(c)) if len(c) else 0.0 for c in chunks]
    m = max(peaks) if peaks else 1.0
    if m > 1e-6:
        peaks = [round(p / m, 3) for p in peaks]
    return peaks
