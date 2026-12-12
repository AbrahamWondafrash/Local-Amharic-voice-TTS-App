"""Automated tests for Amharic Voice Studio."""
from __future__ import annotations

import io
import numpy as np
import pytest
import soundfile as sf
from fastapi.testclient import TestClient

from app.audio_fx import (
    compute_waveform_peaks,
    export_audio_bytes,
    prepare_reference_audio,
    shape_voice_acoustics,
)
from app.main import app
from app.text_normalizer import normalize_amharic, split_sentences


def _make_sine_wav(freq: float = 180.0, duration: float = 2.0, sr: int = 24000) -> bytes:
    t = np.linspace(0.0, duration, int(sr * duration), endpoint=False, dtype=np.float32)
    # Mix fundamental + harmonics so Praat pitch tracker tracks clean F0
    sig = 0.25 * np.sin(2 * np.pi * freq * t) + 0.12 * np.sin(2 * np.pi * freq * 2 * t)
    buf = io.BytesIO()
    sf.write(buf, sig.astype(np.float32), sr, format="WAV", subtype="PCM_16")
    return buf.getvalue()


def test_amharic_normalization_numbers_abbreviations_and_tags():
    raw = "[laughter] ዶ/ር አበበ በ2018 ዓ.ም. 75% ድምፅ በ3:30 አገኙ። ፬፻፳፪"
    norm = normalize_amharic(raw, preserve_nonverbal_tags=True)
    assert "[laughter]" in norm
    assert "ዶክተር አበበ" in norm
    assert "ሁለት ሺህ አስራ ስምንት" in norm or "ሁለት ሺህ አሥራ ስምንት" in norm
    assert "ዓመተ ምሕረት" in norm
    assert "ሰባ አምስት በመቶ" in norm
    assert "ሦስት ሰዓት ተኩል" in norm
    assert "አራት መቶ ሃያ ሁለት" in norm


def test_split_sentences():
    text = "ሰላም እንዴት ናችሁ? ዛሬ ጥሩ ቀን ነው። በጣም ደስ ይላል!"
    chunks = split_sentences(text)
    assert len(chunks) == 3


def test_audio_fx_shaping_and_exports():
    wav_bytes = _make_sine_wav(freq=160.0, duration=1.8, sr=24000)
    combined_bytes, dur, sr = prepare_reference_audio([(wav_bytes, "test.wav")], target_sr=24000)
    assert sr == 24000
    assert 1.5 <= dur <= 2.1

    arr, _ = sf.read(io.BytesIO(combined_bytes), dtype="float32")
    shaped = shape_voice_acoustics(
        arr,
        24000,
        pitch_semitones=3.0,
        formant_ratio=1.12,
        speed=1.05,
        pitch_range_factor=1.2,
        energy_db=1.0,
        brightness=0.2,
        warmth=0.1,
        whisper_mix=0.2,
    )
    assert len(shaped) > 0
    assert float(np.max(np.abs(shaped))) <= 1.0

    peaks = compute_waveform_peaks(shaped, num_bins=32)
    assert len(peaks) == 32

    for fmt in ("wav", "mp3", "ogg", "flac", "m4a"):
        out_bytes, mime, ext = export_audio_bytes(shaped, 24000, fmt)
        assert ext == fmt
        assert len(out_bytes) > 500


def test_api_catalog_normalize_and_voice_crud():
    client = TestClient(app)

    r_health = client.get("/api/health")
    assert r_health.status_code == 200
    assert r_health.json()["status"] == "ok"

    r_cat = client.get("/api/catalog")
    assert r_cat.status_code == 200
    cat = r_cat.json()
    assert any(e["id"] == "omnivoice-amharic" for e in cat["engines"])
    assert any(e["id"] == "edge-tts" for e in cat["engines"])

    r_norm = client.post("/api/normalize", json={"text": "ዶ/ር አበበ 50%"})
    assert r_norm.status_code == 200
    assert "ዶክተር" in r_norm.json()["normalized_text"]

    # Train voice profile with synthetic wav
    wav_bytes = _make_sine_wav(freq=175.0, duration=2.2, sr=24000)
    r_train = client.post(
        "/api/voices/train",
        data={"name": "Test Speaker", "sex": "female", "age": "young_adult", "ref_text": "ሰላም"},
        files=[("files", ("sample.wav", wav_bytes, "audio/wav"))],
    )
    assert r_train.status_code == 200
    vid = r_train.json()["voice"]["id"]

    r_list = client.get("/api/voices")
    assert any(v["id"] == vid for v in r_list.json()["voices"])

    r_audio = client.get(f"/api/voices/{vid}/audio")
    assert r_audio.status_code == 200

    # Rename voice profile (including Amharic text) and reject blank name
    r_rename_bad = client.patch(f"/api/voices/{vid}", json={"name": "   "})
    assert r_rename_bad.status_code == 400

    r_rename = client.patch(f"/api/voices/{vid}", json={"name": "አዲስ ድምፅ"})
    assert r_rename.status_code == 200
    assert r_rename.json()["voice"]["name"] == "አዲስ ድምፅ"
    assert r_rename.json()["voice"]["id"] == vid
    assert client.get(f"/api/voices/{vid}/audio").status_code == 200

    r_list_after = client.get("/api/voices")
    assert any(v["id"] == vid and v["name"] == "አዲስ ድምፅ" for v in r_list_after.json()["voices"])

    r_rename_missing = client.patch("/api/voices/missing-voice-id", json={"name": "Other"})
    assert r_rename_missing.status_code == 404

    r_del = client.delete(f"/api/voices/{vid}")
    assert r_del.status_code == 200

    # Regression check: Amharic voice name and legacy Unicode voice IDs
    r_am = client.post(
        "/api/voices/train",
        data={"name": "ሰላም ድምፅ", "sex": "male", "age": "young_adult", "ref_text": "ሰላም"},
        files=[("files", ("am.wav", wav_bytes, "audio/wav"))],
    )
    assert r_am.status_code == 200
    am_vid = r_am.json()["voice"]["id"]
    assert client.get(f"/api/voices/{am_vid}/audio").status_code == 200
    assert client.delete(f"/api/voices/{am_vid}").status_code == 200

    # Simulate legacy Unicode folder ID (e.g. abel-ዶር-አበበ-55de4d)
    from urllib.parse import quote
    from app.main import voice_store
    legacy_dir = voice_store.root_dir / "abel-ዶር-አበበ-test01"
    legacy_dir.mkdir(parents=True, exist_ok=True)
    (legacy_dir / "reference.wav").write_bytes(wav_bytes)
    (legacy_dir / "metadata.json").write_text(
        '{"id": "abel-ዶር-አበበ-test01", "name": "abel ዶ/ር", "sex": "male", "age": "young_adult", "audio_filename": "reference.wav", "duration_sec": 2.2, "sample_rate": 24000}',
        encoding="utf-8",
    )
    assert client.get(f"/api/voices/{quote('abel-ዶር-አበበ-test01', safe='')}/audio").status_code == 200
    assert client.delete(f"/api/voices/{quote('abel-ዶር-አበበ-test01', safe='')}").status_code == 200


def test_offline_kernel_disabled_and_local_repo_resolution():
    import os
    import app.config  # noqa: F401
    from pathlib import Path
    from app.engines.omnivoice_engine import _resolve_local_model_source

    assert os.environ.get("USE_HUB_KERNELS") == "NO"
    omni_am = _resolve_local_model_source("Lab-et/omnivoice-amharic")
    if Path(omni_am).is_dir():
        assert (Path(omni_am) / "model.safetensors").exists()
