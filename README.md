# Amharic Voice Studio

Local Amharic Text-to-Speech, Voice Cloning ("My Trained Voice"), and Fine Voice Design Studio.

## Features

- **Native Amharic Input & Normalization**: Type or paste Ge'ez/Fidel text, numbers, Ge'ez numerals (`፩–፼`), percentages, clock times, and common abbreviations (`ዶ/ር`, `ዓ.ም`, `ጠ/ሚ`).
- **Train, Preview, Rename & Manage Your Voices**: Record directly from your microphone inside the browser (with guided Amharic reading scripts and live level meter) or upload one or more WAV/MP3/OGG/M4A/WebM samples. Preview, rename (**Edit**), and delete saved profiles stored locally under `data/voices/`.
- **Random & Fine-Controlled Voice Design**: Generate brand-new voices or dial in **Sex**, **Age Group** (`Child` to `Elderly`), **Emotion** (`Neutral`, `Happy`, `Excited`, `Calm`, `Sad`, `Angry`, `Urgent`, `Whisper`, `Storyteller`), **Emotion Intensity**, **Pitch Shift**, **Vocal Tract Timbre**, **Speaking Speed**, **Spectral Warmth**, and **Seed Lock**, combining neural conditioning with Praat PSOLA formant/prosody shaping (`praat-parselmouth`).
- **Multiple TTS Engines**:
  - `Lab-et/omnivoice-amharic` (Offline Local GPU/CPU — primary native Amharic synthesis + zero-shot voice cloning)
  - `k2-fsa/OmniVoice` (Offline Local GPU/CPU — 600+ language Voice Design + cloning)
  - `facebook/mms-tts-amh` (Offline Local GPU/CPU — lightweight fast VITS baseline)
  - `rany2/edge-tts` (Online Neural — `am-ET-MekdesNeural` and `am-ET-AmehaNeural` plus all Edge neural voices)
- **Interactive Waveform Playback & Multi-Format Export**: Seekable waveform canvas, adjustable playback speed, generation history, one-click saving of any generated random voice into your Voice Bank, and export to **WAV**, **MP3**, **OGG**, **FLAC**, and **M4A**.

## Quick Start from GitHub (Windows)

```powershell
git clone https://github.com/AbrahamWondafrash/Local-Amharic-voice-TTS-App.git
cd Local-Amharic-voice-TTS-App
```

Then double-click **`setup_other_pc.bat`** (auto-detects NVIDIA GPU vs CPU-only, sets up Python 3.11 + `.venv`, and offers to download the offline AI models via `download_models.py`), followed by **`start_app.bat`** to open `http://127.0.0.1:8765`.

## Running Locally

Double-click `start_app.bat` or run in PowerShell:

```powershell
.\start_app.ps1
```

Then open `http://127.0.0.1:8765` in your browser.

## Moving to Another Windows PC (Including Offline & Lower-Hardware PCs)

- **Zero-download copy (when copying `python/`, `.venv/`, and `models_cache/` together)**:
  1. Copy the folder (`app/`, `static/`, `models_cache/`, `python/`, `.venv/`, `pyproject.toml`, `setup_other_pc.*`, `start_app.*`, `download_models.py`). Include `data/` only if you also want to move your personal voice profiles/outputs.
  2. Double-click **`setup_other_pc.bat`** (or **`start_app.bat`** directly) on the new PC — it automatically relinks `.venv\pyvenv.cfg` to the bundled `python/` folder with **zero internet downloads**.
- **Smaller / fresh setup from GitHub or without `.venv`**:
  1. Copy everything **except `.venv/` and `python/`** (keep `models_cache/` ~6.4 GB to avoid re-downloading AI models).
  2. Double-click **`setup_other_pc.bat`**: detects whether an NVIDIA GPU is available, lets you pick **CPU-only** (~1.5–2 GB download, works on any Windows PC) or **NVIDIA CUDA**, installs `uv` / Python 3.11+ if missing, creates `.venv`, and checks local models.
  3. Double-click **`start_app.bat`** to launch.

> **Lower-hardware tip**: On CPU-only PCs or laptops with limited RAM/VRAM, **Meta MMS Amharic** (offline) and **Microsoft Edge TTS** (online) generate almost instantaneously, while **OmniVoice** cloning/design runs slower on CPU (lowering **Inference Steps** to `8–16` helps).

## Downloading Optional Models

To pre-download or sync models (including the multilingual `k2-fsa/OmniVoice` base checkpoint):

```powershell
.\.venv\Scripts\python.exe download_models.py --include-base
```

## Running Tests

```powershell
.\.venv\Scripts\python.exe -m pytest -v tests/test_studio.py
```

## License & Third-Party Notices

- **Application Source Code**: Licensed under the **GNU General Public License v3.0 (GPL-3.0)** — see [LICENSE](LICENSE) (selected for compatibility with `praat-parselmouth`, which is licensed under GPLv3+).
- **AI Models & Dependencies**: Model weights are **not** included in this repository and are downloaded separately from Hugging Face under their own upstream licenses (note that `facebook/mms-tts-amh` and `k2-fsa/OmniVoice` pre-trained checkpoints are **Non-Commercial / CC-BY-NC**, and `bosonai/higgs-audio-v2-tokenizer` is covered by the **Boson Higgs Audio 2 / Meta Llama 3 Community License**). See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) for complete attributions and terms.
- **Responsible Use**: Only record or clone voices with the speaker's explicit consent.
