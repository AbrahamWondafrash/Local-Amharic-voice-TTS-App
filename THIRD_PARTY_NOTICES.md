# Third-Party Licenses & Model Notices

This repository contains the **Amharic Voice Studio** application source code licensed under the **GNU General Public License v3.0 (GPL-3.0)** (see `LICENSE`).

No third-party AI model weights or personal user audio files are redistributed in this repository. Running `download_models.py` downloads model weights locally from their upstream Hugging Face repositories, and running `edge-tts` connects to Microsoft's online service.

---

## 1. AI Models & Online Services (Downloaded Separately)

| Component | Upstream Source | License / Restrictions |
|---|---|---|
| **OmniVoice Amharic** | [Lab-et/omnivoice-amharic](https://huggingface.co/Lab-et/omnivoice-amharic) | Model card specifies **Apache-2.0**; fine-tuned from `k2-fsa/OmniVoice` and uses `bosonai/higgs-audio-v2-tokenizer` below. |
| **OmniVoice Base (Multilingual)** | [k2-fsa/OmniVoice](https://huggingface.co/k2-fsa/OmniVoice) | Code: **Apache-2.0**; Pre-trained weights: **CC-BY-NC** (Non-Commercial use only, per upstream model card). |
| **Higgs Audio v2 Tokenizer** | [bosonai/higgs-audio-v2-tokenizer](https://huggingface.co/bosonai/higgs-audio-v2-tokenizer) | **Boson Higgs Audio 2 Community License Agreement** (based on Meta Llama 3 Community License). Includes acceptable-use restrictions, non-improvement clause for competing LLMs, and additional commercial license requirement above 100,000 annual active users. |
| **Meta MMS-TTS Amharic** | [facebook/mms-tts-amh](https://huggingface.co/facebook/mms-tts-amh) | **CC-BY-NC-4.0** (Attribution-NonCommercial 4.0 — **Non-Commercial use only**). |
| **Edge TTS Voices** | [rany2/edge-tts](https://github.com/rany2/edge-tts) | Client library is **LGPL-3.0-only AND MIT**; streaming audio uses Microsoft Edge's online Read Aloud endpoint and is subject to Microsoft's service terms. |

### Required Attribution Notices (Boson Higgs Audio 2 / Meta Llama 3)

Built with Higgs Materials licensed from Boson AI USA, Inc., Copyright Boson AI USA, Inc., All Rights Reserved and Meta Llama 3 licensed under the Meta Llama 3 Community License, Copyright Meta Platforms, Inc., All Rights Reserved, based on Meta Llama 3:

> Meta Llama 3 is licensed under the Meta Llama 3 Community License, Copyright © Meta Platforms, Inc. All Rights Reserved.
>
> Boson Higgs Audio 2 is licensed under the Boson Community License, Copyright © Boson AI USA, Inc. All Rights Reserved.

---

## 2. Core Python Libraries (Installed Locally by `setup_other_pc.bat`)

- **praat-parselmouth**: GPLv3+ (`GNU General Public License v3 or later`)
- **edge-tts**: LGPL-3.0-only AND MIT
- **num2words**: LGPL
- **omnivoice**, **transformers**, **peft**, **python-multipart**, **uroman**: Apache-2.0
- **fastapi**, **pydub**, **pytest**: MIT
- **uvicorn**, **torch**, **torchaudio**, **soundfile**, **scipy**, **imageio-ffmpeg**: BSD (2-Clause / 3-Clause; bundled FFmpeg binaries fetched by `imageio-ffmpeg` remain subject to upstream FFmpeg LGPL/GPL terms)
- **librosa**: ISC

---

## 3. Responsible Voice Cloning Notice

Use voice cloning only with the speaker's explicit consent, and ensure any outputs comply with applicable laws, copyright/publicity rights, and the acceptable-use policies of upstream model licenses.
