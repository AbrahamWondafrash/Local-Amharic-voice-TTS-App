"""Persistent custom voice profile manager ("Trained / Cloned Voices")."""
from __future__ import annotations

import json
import re
import shutil
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional
from urllib.parse import quote

from app.config import VOICES_DIR


def _slugify(name: str) -> str:
    cleaned = re.sub(r"[^a-z0-9\-]+", "-", name.strip().lower()).strip("-")
    cleaned = re.sub(r"-{2,}", "-", cleaned)
    short_id = uuid.uuid4().hex[:6]
    return f"{cleaned[:28].rstrip('-')}-{short_id}" if cleaned else f"voice-{short_id}"


class VoiceProfileStore:
    """Stores custom user-recorded / uploaded voice profiles on disk."""

    def __init__(self, root_dir: Path = VOICES_DIR):
        self.root_dir = Path(root_dir)
        self.root_dir.mkdir(parents=True, exist_ok=True)

    def _meta_path(self, voice_id: str) -> Path:
        return self.root_dir / voice_id / "metadata.json"

    def list_voices(self) -> list[dict[str, Any]]:
        voices: list[dict[str, Any]] = []
        if not self.root_dir.exists():
            return voices
        for entry in sorted(self.root_dir.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True):
            if not entry.is_dir():
                continue
            meta_file = entry / "metadata.json"
            if not meta_file.exists():
                continue
            try:
                data = json.loads(meta_file.read_text(encoding="utf-8"))
                ref_path = entry / data.get("audio_filename", "reference.wav")
                data["audio_exists"] = ref_path.exists()
                data["audio_url"] = f"/api/voices/{quote(data['id'], safe='')}/audio"
                voices.append(data)
            except Exception:
                continue
        return voices

    def get_voice(self, voice_id: str) -> Optional[dict[str, Any]]:
        meta_file = self._meta_path(voice_id)
        if not meta_file.exists():
            return None
        data = json.loads(meta_file.read_text(encoding="utf-8"))
        ref_path = self.root_dir / voice_id / data.get("audio_filename", "reference.wav")
        data["audio_path"] = str(ref_path)
        data["audio_exists"] = ref_path.exists()
        data["audio_url"] = f"/api/voices/{quote(voice_id, safe='')}/audio"
        return data

    def get_voice_dir(self, voice_id: str) -> Path:
        return self.root_dir / voice_id

    def get_prompt_cache_path(self, voice_id: str, engine_id: str) -> Path:
        safe_engine = re.sub(r"[^a-zA-Z0-9_\-]", "_", engine_id)
        return self.root_dir / voice_id / f"prompt_{safe_engine}.pt"

    def invalidate_prompt_caches(self, voice_id: str) -> None:
        vdir = self.root_dir / voice_id
        if not vdir.exists():
            return
        for pt in vdir.glob("prompt_*.pt"):
            pt.unlink(missing_ok=True)

    def create_voice(
        self,
        *,
        name: str,
        sex: str = "androgynous",
        age: str = "young_adult",
        ref_text: str = "",
        notes: str = "",
        reference_wav_bytes: bytes,
        duration_sec: float,
        sample_rate: int,
        sample_filenames: Optional[list[str]] = None,
    ) -> dict[str, Any]:
        voice_id = _slugify(name)
        vdir = self.root_dir / voice_id
        vdir.mkdir(parents=True, exist_ok=True)
        (vdir / "samples").mkdir(exist_ok=True)

        ref_path = vdir / "reference.wav"
        ref_path.write_bytes(reference_wav_bytes)

        meta = {
            "id": voice_id,
            "name": name.strip() or "My Amharic Voice",
            "sex": sex,
            "age": age,
            "ref_text": ref_text.strip(),
            "notes": notes.strip(),
            "audio_filename": "reference.wav",
            "duration_sec": round(float(duration_sec), 2),
            "sample_rate": int(sample_rate),
            "sample_count": len(sample_filenames) if sample_filenames else 1,
            "samples": sample_filenames or ["reference.wav"],
            "created_at": datetime.now(timezone.utc).isoformat(),
            "audio_url": f"/api/voices/{quote(voice_id, safe='')}/audio",
        }
        self._meta_path(voice_id).write_text(
            json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        return meta

    def update_voice_metadata(
        self,
        voice_id: str,
        *,
        name: Optional[str] = None,
        sex: Optional[str] = None,
        age: Optional[str] = None,
        ref_text: Optional[str] = None,
        notes: Optional[str] = None,
    ) -> Optional[dict[str, Any]]:
        meta = self.get_voice(voice_id)
        if meta is None:
            return None
        if name is not None and name.strip():
            meta["name"] = name.strip()
        if sex is not None:
            meta["sex"] = sex
        if age is not None:
            meta["age"] = age
        if ref_text is not None:
            if ref_text.strip() != meta.get("ref_text", ""):
                self.invalidate_prompt_caches(voice_id)
            meta["ref_text"] = ref_text.strip()
        if notes is not None:
            meta["notes"] = notes.strip()
        meta["updated_at"] = datetime.now(timezone.utc).isoformat()
        meta.pop("audio_path", None)
        meta.pop("audio_exists", None)
        self._meta_path(voice_id).write_text(
            json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        return self.get_voice(voice_id)

    def delete_voice(self, voice_id: str) -> bool:
        vdir = self.root_dir / voice_id
        if not vdir.exists() or not vdir.is_dir():
            return False
        shutil.rmtree(vdir)
        return True
