"""FastAPI server for the local Amharic Voice Studio application."""
from __future__ import annotations

from app.net_fix import enable_ipv4_preference

enable_ipv4_preference()

import asyncio
import json
import logging
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

import numpy as np
import soundfile as sf
from fastapi import FastAPI, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.audio_fx import (
    HAS_PARSELMOUTH,
    compute_waveform_peaks,
    ensure_ffmpeg_on_path,
    export_audio_bytes,
    get_ffmpeg_exe,
    prepare_reference_audio,
)

ensure_ffmpeg_on_path()
from app.config import (
    AGE_PROFILES,
    EMOTION_PROFILES,
    ENGINE_CATALOG,
    NONVERBAL_TAGS,
    OUTPUTS_DIR,
    SAMPLE_AMHARIC_TEXTS,
    SEX_PROFILES,
    STATIC_DIR,
    VOICE_TRAINING_PROMPTS,
)
from app.engines.base import SynthesisRequest
from app.engines.edge_tts_engine import EDGE_AMHARIC_VOICES, EdgeTTSEngine
from app.engines.mms_engine import MMSEngine
from app.engines.omnivoice_engine import OmniVoiceEngine
from app.text_normalizer import normalize_amharic, split_sentences
from app.voice_profiles import VoiceProfileStore

app = FastAPI(title="Amharic Voice Studio", version="0.1.0")

voice_store = VoiceProfileStore()
omnivoice_engine = OmniVoiceEngine(voice_store=voice_store)
edge_engine = EdgeTTSEngine()
mms_engine = MMSEngine()

app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


class NormalizePayload(BaseModel):
    text: str = ""
    preserve_nonverbal_tags: bool = True
    collapse_homophones: bool = False


class SynthesizePayload(BaseModel):
    text: str = Field(..., min_length=1, max_length=8000)
    normalize: bool = True
    collapse_homophones: bool = False
    engine: str = "omnivoice-amharic"
    mode: str = "design"  # clone | design | random | preset
    voice_id: Optional[str] = None
    sex: str = "female"
    age: str = "young_adult"
    emotion: str = "neutral"
    emotion_intensity: float = Field(0.65, ge=0.0, le=1.5)
    pitch_shift: float = Field(0.0, ge=-8.0, le=8.0)
    formant_shift: float = Field(1.0, ge=0.78, le=1.28)
    speed: float = Field(1.0, ge=0.6, le=1.6)
    warmth: float = Field(0.0, ge=-1.0, le=1.0)
    seed: Optional[int] = None
    num_steps: int = Field(32, ge=8, le=64)
    guidance_scale: float = Field(2.0, ge=0.5, le=4.0)
    edge_voice: str = "am-ET-MekdesNeural"
    apply_acoustic_shaping: bool = True


class VoiceUpdatePayload(BaseModel):
    name: Optional[str] = Field(default=None, max_length=120)
    sex: Optional[str] = None
    age: Optional[str] = None
    ref_text: Optional[str] = None
    notes: Optional[str] = None


class SaveFromOutputPayload(BaseModel):
    clip_id: str
    name: str
    sex: str = "androgynous"
    age: str = "young_adult"
    notes: str = ""


class ModelActionPayload(BaseModel):
    engine: str


def _safe_id(value: str) -> str:
    if (
        not value
        or len(value) > 160
        or ".." in value
        or "/" in value
        or "\\" in value
        or "\x00" in value
        or value.startswith(".")
        or not re.fullmatch(r"[\w\-]+", value, flags=re.UNICODE)
    ):
        raise HTTPException(status_code=400, detail="Invalid identifier")
    return value


def _save_output_clip(
    audio: np.ndarray,
    sr: int,
    *,
    raw_text: str,
    normalized_text: str,
    engine_used: str,
    mode: str,
    voice_label: str,
    seed_used: int,
    instruct_used: Optional[str],
    sex: str,
    age: str,
    emotion: str,
) -> dict[str, Any]:
    clip_id = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_") + uuid.uuid4().hex[:6]
    wav_path = OUTPUTS_DIR / f"{clip_id}.wav"
    meta_path = OUTPUTS_DIR / f"{clip_id}.json"

    clipped = np.clip(np.asarray(audio, dtype=np.float32), -1.0, 1.0)
    sf.write(str(wav_path), clipped, sr, format="WAV", subtype="PCM_16")
    duration_sec = round(len(clipped) / float(sr), 2)
    peaks = compute_waveform_peaks(clipped, num_bins=96)

    meta = {
        "clip_id": clip_id,
        "text": raw_text,
        "normalized_text": normalized_text,
        "engine_used": engine_used,
        "mode": mode,
        "voice_label": voice_label,
        "seed_used": seed_used,
        "instruct_used": instruct_used,
        "sex": sex,
        "age": age,
        "emotion": emotion,
        "sample_rate": sr,
        "duration_sec": duration_sec,
        "peaks": peaks,
        "audio_url": f"/api/outputs/{clip_id}/audio",
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    return meta


@app.get("/")
async def index() -> FileResponse:
    return FileResponse(str(STATIC_DIR / "index.html"))


@app.get("/api/health")
async def health() -> dict[str, Any]:
    cuda_ok = False
    gpu_name = None
    vram_gb = 0.0
    torch_installed = False
    try:
        import torch

        torch_installed = True
        cuda_ok = torch.cuda.is_available()
        gpu_name = torch.cuda.get_device_name(0) if cuda_ok else None
        vram_gb = (
            round(torch.cuda.get_device_properties(0).total_memory / (1024**3), 1)
            if cuda_ok
            else 0.0
        )
    except ImportError:
        pass
    return {
        "status": "ok",
        "torch_installed": torch_installed,
        "cuda_available": cuda_ok,
        "gpu_name": gpu_name,
        "vram_gb": vram_gb,
        "ffmpeg_available": bool(get_ffmpeg_exe()),
        "parselmouth_available": HAS_PARSELMOUTH,
        "loaded_models": [
            *omnivoice_engine.loaded_engines(),
            *(["mms-amharic"] if mms_engine.is_loaded() else []),
        ],
    }


@app.get("/api/catalog")
async def catalog() -> dict[str, Any]:
    return {
        "engines": list(ENGINE_CATALOG.values()),
        "ages": [{"id": k, **v} for k, v in AGE_PROFILES.items()],
        "sexes": [{"id": k, **v} for k, v in SEX_PROFILES.items()],
        "emotions": [{"id": k, **v} for k, v in EMOTION_PROFILES.items()],
        "nonverbal_tags": NONVERBAL_TAGS,
        "samples": SAMPLE_AMHARIC_TEXTS,
        "training_prompts": VOICE_TRAINING_PROMPTS,
        "edge_voices": EDGE_AMHARIC_VOICES,
    }


@app.get("/api/edge-voices")
async def get_edge_voices(locale: str = Query("am")) -> dict[str, Any]:
    voices = await edge_engine.list_voices(locale_prefix=locale)
    return {"voices": voices}


@app.post("/api/normalize")
async def normalize_text_endpoint(payload: NormalizePayload) -> dict[str, Any]:
    norm = normalize_amharic(
        payload.text,
        preserve_nonverbal_tags=payload.preserve_nonverbal_tags,
        collapse_homophones_flag=payload.collapse_homophones,
    )
    return {
        "normalized_text": norm,
        "sentences": split_sentences(norm) if norm else [],
    }


@app.get("/api/voices")
async def list_voices() -> dict[str, Any]:
    return {"voices": voice_store.list_voices()}


@app.get("/api/voices/{voice_id}/audio")
async def get_voice_audio(voice_id: str) -> FileResponse:
    vid = _safe_id(voice_id)
    meta = voice_store.get_voice(vid)
    if not meta or not meta.get("audio_exists"):
        raise HTTPException(status_code=404, detail="Voice audio not found")
    return FileResponse(meta["audio_path"], media_type="audio/wav")


@app.post("/api/voices/train")
async def train_voice_profile(
    name: str = Form(...),
    sex: str = Form("androgynous"),
    age: str = Form("young_adult"),
    ref_text: str = Form(""),
    notes: str = Form(""),
    files: list[UploadFile] = File(...),
) -> dict[str, Any]:
    if not files:
        raise HTTPException(status_code=400, detail="Upload or record at least one audio sample.")

    clips: list[tuple[bytes, str]] = []
    filenames: list[str] = []
    for f in files:
        data = await f.read()
        if data:
            fname = f.filename or "sample.webm"
            clips.append((data, fname))
            filenames.append(fname)

    if not clips:
        raise HTTPException(status_code=400, detail="Uploaded audio files were empty.")

    try:
        wav_bytes, duration_sec, sr = await asyncio.to_thread(
            prepare_reference_audio, clips, 24000, 12.0
        )
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    norm_ref_text = normalize_amharic(ref_text, preserve_nonverbal_tags=False) if ref_text.strip() else ""
    meta = voice_store.create_voice(
        name=name,
        sex=sex,
        age=age,
        ref_text=norm_ref_text,
        notes=notes,
        reference_wav_bytes=wav_bytes,
        duration_sec=duration_sec,
        sample_rate=sr,
        sample_filenames=filenames,
    )
    return {"voice": voice_store.get_voice(meta["id"])}


@app.post("/api/voices/save-from-output")
async def save_voice_from_output(payload: SaveFromOutputPayload) -> dict[str, Any]:
    cid = _safe_id(payload.clip_id)
    wav_path = OUTPUTS_DIR / f"{cid}.wav"
    meta_path = OUTPUTS_DIR / f"{cid}.json"
    if not wav_path.exists():
        raise HTTPException(status_code=404, detail="Generated audio clip not found")

    clip_meta: dict[str, Any] = {}
    if meta_path.exists():
        clip_meta = json.loads(meta_path.read_text(encoding="utf-8"))

    wav_bytes, duration_sec, sr = await asyncio.to_thread(
        prepare_reference_audio, [(wav_path.read_bytes(), f"{cid}.wav")], 24000, 12.0
    )
    meta = voice_store.create_voice(
        name=payload.name,
        sex=payload.sex or clip_meta.get("sex", "androgynous"),
        age=payload.age or clip_meta.get("age", "young_adult"),
        ref_text=clip_meta.get("normalized_text", ""),
        notes=payload.notes or f"Captured from {clip_meta.get('voice_label', 'generated voice')}",
        reference_wav_bytes=wav_bytes,
        duration_sec=duration_sec,
        sample_rate=sr,
        sample_filenames=[f"{cid}.wav"],
    )
    return {"voice": voice_store.get_voice(meta["id"])}


@app.patch("/api/voices/{voice_id}")
async def update_voice(voice_id: str, payload: VoiceUpdatePayload) -> dict[str, Any]:
    vid = _safe_id(voice_id)
    cleaned_name = payload.name
    if payload.name is not None:
        cleaned_name = payload.name.strip()
        if not cleaned_name:
            raise HTTPException(status_code=400, detail="Voice name cannot be empty.")
    updated = voice_store.update_voice_metadata(
        vid,
        name=cleaned_name,
        sex=payload.sex,
        age=payload.age,
        ref_text=payload.ref_text,
        notes=payload.notes,
    )
    if updated is None:
        raise HTTPException(status_code=404, detail="Voice profile not found")
    return {"voice": updated}


@app.delete("/api/voices/{voice_id}")
async def delete_voice(voice_id: str) -> dict[str, Any]:
    vid = _safe_id(voice_id)
    if not voice_store.delete_voice(vid):
        raise HTTPException(status_code=404, detail="Voice profile not found")
    return {"deleted": True, "id": vid}


@app.post("/api/models/load")
async def load_model(payload: ModelActionPayload) -> dict[str, Any]:
    eng = payload.engine
    if eng in ("omnivoice-amharic", "omnivoice-base"):
        await asyncio.to_thread(omnivoice_engine.load, eng)
    elif eng == "mms-amharic":
        await asyncio.to_thread(mms_engine.load)
    elif eng == "edge-tts":
        pass
    else:
        raise HTTPException(status_code=400, detail=f"Unknown engine '{eng}'")
    return {"loaded": eng}


@app.post("/api/models/unload")
async def unload_model(payload: ModelActionPayload) -> dict[str, Any]:
    eng = payload.engine
    if eng in ("omnivoice-amharic", "omnivoice-base"):
        await asyncio.to_thread(omnivoice_engine.unload, eng)
    elif eng == "mms-amharic":
        await asyncio.to_thread(mms_engine.unload)
    return {"unloaded": eng}


@app.post("/api/synthesize")
async def synthesize(payload: SynthesizePayload) -> dict[str, Any]:
    if payload.engine not in ENGINE_CATALOG:
        raise HTTPException(status_code=400, detail=f"Unsupported engine '{payload.engine}'")

    if payload.mode == "clone" and not payload.voice_id:
        raise HTTPException(status_code=400, detail="Select a trained voice profile first.")

    if payload.mode == "clone" and payload.engine in ("edge-tts", "mms-amharic"):
        raise HTTPException(
            status_code=400,
            detail=f"Engine '{payload.engine}' does not support voice cloning. Switch to OmniVoice Amharic or OmniVoice Multilingual.",
        )

    preserve_tags = payload.engine in ("omnivoice-amharic", "omnivoice-base")
    norm_text = (
        normalize_amharic(
            payload.text,
            preserve_nonverbal_tags=preserve_tags,
            collapse_homophones_flag=payload.collapse_homophones,
        )
        if payload.normalize
        else payload.text.strip()
    )
    if not norm_text:
        raise HTTPException(status_code=400, detail="Input text is empty after normalization.")

    req = SynthesisRequest(
        text=payload.text.strip(),
        normalized_text=norm_text,
        engine=payload.engine,
        mode=payload.mode,
        voice_id=payload.voice_id,
        sex=payload.sex,
        age=payload.age,
        emotion=payload.emotion,
        emotion_intensity=payload.emotion_intensity,
        pitch_shift=payload.pitch_shift,
        formant_shift=payload.formant_shift,
        speed=payload.speed,
        warmth=payload.warmth,
        seed=payload.seed,
        num_steps=payload.num_steps,
        guidance_scale=payload.guidance_scale,
        edge_voice=payload.edge_voice,
        apply_acoustic_shaping=payload.apply_acoustic_shaping,
    )

    try:
        if payload.engine == "edge-tts":
            result = await edge_engine.synthesize(req)
        elif payload.engine == "mms-amharic":
            result = await asyncio.to_thread(mms_engine.synthesize, req)
        else:
            result = await asyncio.to_thread(omnivoice_engine.synthesize, req)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        logging.getLogger("uvicorn.error").exception("Synthesis failed for engine=%s mode=%s", payload.engine, payload.mode)
        raise HTTPException(status_code=500, detail=f"Synthesis failed: {exc}") from exc

    clip_meta = _save_output_clip(
        result.audio,
        result.sample_rate,
        raw_text=payload.text.strip(),
        normalized_text=result.normalized_text,
        engine_used=result.engine_used,
        mode=payload.mode,
        voice_label=result.voice_label,
        seed_used=result.seed_used,
        instruct_used=result.instruct_used,
        sex=payload.sex,
        age=payload.age,
        emotion=payload.emotion,
    )
    return {"clip": clip_meta}


@app.get("/api/outputs")
async def list_outputs(limit: int = Query(30, ge=1, le=200)) -> dict[str, Any]:
    items: list[dict[str, Any]] = []
    if OUTPUTS_DIR.exists():
        meta_files = sorted(
            OUTPUTS_DIR.glob("*.json"),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )[:limit]
        for mf in meta_files:
            try:
                data = json.loads(mf.read_text(encoding="utf-8"))
                cid = data.get("clip_id", mf.stem)
                if (OUTPUTS_DIR / f"{cid}.wav").exists():
                    items.append(data)
            except Exception:
                continue
    return {"outputs": items}


@app.get("/api/outputs/{clip_id}/audio")
async def get_output_audio(clip_id: str) -> FileResponse:
    cid = _safe_id(clip_id)
    wav_path = OUTPUTS_DIR / f"{cid}.wav"
    if not wav_path.exists():
        raise HTTPException(status_code=404, detail="Audio clip not found")
    return FileResponse(str(wav_path), media_type="audio/wav")


@app.get("/api/outputs/{clip_id}/export")
async def export_output_audio(
    clip_id: str,
    format: str = Query("wav", pattern="^(wav|mp3|ogg|flac|m4a)$"),
) -> Response:
    cid = _safe_id(clip_id)
    wav_path = OUTPUTS_DIR / f"{cid}.wav"
    if not wav_path.exists():
        raise HTTPException(status_code=404, detail="Audio clip not found")

    audio, sr = sf.read(str(wav_path), dtype="float32")
    if audio.ndim > 1:
        audio = np.mean(audio, axis=1)

    try:
        out_bytes, mime, ext = await asyncio.to_thread(export_audio_bytes, audio, sr, format)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    headers = {
        "Content-Disposition": f'attachment; filename="amharic_voice_{cid}.{ext}"',
        "Cache-Control": "no-store",
    }
    return Response(content=out_bytes, media_type=mime, headers=headers)


@app.delete("/api/outputs/{clip_id}")
async def delete_output(clip_id: str) -> dict[str, Any]:
    cid = _safe_id(clip_id)
    wav_path = OUTPUTS_DIR / f"{cid}.wav"
    meta_path = OUTPUTS_DIR / f"{cid}.json"
    existed = wav_path.exists() or meta_path.exists()
    wav_path.unlink(missing_ok=True)
    meta_path.unlink(missing_ok=True)
    if not existed:
        raise HTTPException(status_code=404, detail="Audio clip not found")
    return {"deleted": True, "clip_id": cid}
