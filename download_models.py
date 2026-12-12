"""Resumable IPv4 Hugging Face model downloader using curl -4 -L -C -."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from app.config import LOCAL_REPOS_DIR
from app.net_fix import enable_ipv4_preference

enable_ipv4_preference()


def fetch_repo_files(repo_id: str) -> list[tuple[str, int]]:
    url = f"https://huggingface.co/api/models/{repo_id}/tree/main?recursive=1"
    req = urllib.request.Request(url, headers={"User-Agent": "AmharicVoiceStudio/1.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        items = json.loads(resp.read().decode("utf-8"))
    return [
        (item["path"], int(item.get("size", 0)))
        for item in items
        if item.get("type") == "file"
    ]


def download_file_resumable(url: str, dest: Path, expected_size: int, max_attempts: int = 120) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and expected_size > 0 and dest.stat().st_size == expected_size:
        print(f"  [skip] {dest.name} ({expected_size / 1048576:.1f} MB already complete)")
        return

    for attempt in range(1, max_attempts + 1):
        cur_mb = dest.stat().st_size / 1048576 if dest.exists() else 0.0
        print(f"  [dl attempt {attempt}] {dest.name} ({cur_mb:.1f} / {expected_size / 1048576:.1f} MB)...")
        cmd = [
            "curl.exe",
            "-4",
            "-L",
            "-C",
            "-",
            "--connect-timeout",
            "20",
            "--speed-time",
            "35",
            "--speed-limit",
            "4000",
            "-o",
            str(dest),
            url,
        ]
        proc = subprocess.run(cmd)
        actual = dest.stat().st_size if dest.exists() else 0
        if proc.returncode == 0 and (expected_size == 0 or actual == expected_size):
            print(f"  [ok] {dest.name} ({actual / 1048576:.1f} MB)")
            return
        wait_sec = 15 if proc.returncode == 6 else 5
        print(f"  [retry] code={proc.returncode}, size={actual}/{expected_size}. Sleeping {wait_sec}s...")
        time.sleep(wait_sec)

    raise RuntimeError(f"Failed to download {url} to {dest} after {max_attempts} attempts.")


def download_repo(repo_id: str, dest_dir: Path, ignore: set[str] | None = None) -> None:
    ignore = ignore or set()
    print(f"=== Syncing {repo_id} -> {dest_dir} ===")
    files = fetch_repo_files(repo_id)
    for rel_path, size in files:
        if rel_path in ignore or rel_path.startswith(".git"):
            continue
        url = f"https://huggingface.co/{repo_id}/resolve/main/{rel_path}"
        download_file_resumable(url, dest_dir / rel_path, size)


def main() -> int:
    ap = argparse.ArgumentParser(description="Download local Amharic TTS models.")
    ap.add_argument("--include-base", action="store_true", help="Also download k2-fsa/OmniVoice base model")
    args = ap.parse_args()

    download_repo(
        "facebook/mms-tts-amh",
        LOCAL_REPOS_DIR / "facebook--mms-tts-amh",
        ignore={"pytorch_model.bin", ".gitattributes"},
    )
    omni_am_dir = LOCAL_REPOS_DIR / "Lab-et--omnivoice-amharic"
    download_repo(
        "Lab-et/omnivoice-amharic",
        omni_am_dir,
        ignore={".gitattributes"},
    )
    download_repo(
        "bosonai/higgs-audio-v2-tokenizer",
        omni_am_dir / "audio_tokenizer",
        ignore={".gitattributes"},
    )
    if args.include_base:
        download_repo(
            "k2-fsa/OmniVoice",
            LOCAL_REPOS_DIR / "k2-fsa--OmniVoice",
            ignore={".gitattributes"},
        )
    print("All requested models downloaded and verified!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
