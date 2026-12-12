"""Application configuration, model catalog, presets, and storage paths."""
from __future__ import annotations

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
VOICES_DIR = DATA_DIR / "voices"
OUTPUTS_DIR = DATA_DIR / "outputs"
MODELS_CACHE_DIR = BASE_DIR / "models_cache"
LOCAL_REPOS_DIR = MODELS_CACHE_DIR / "repos"
STATIC_DIR = BASE_DIR / "static"

for _d in (DATA_DIR, VOICES_DIR, OUTPUTS_DIR, MODELS_CACHE_DIR, LOCAL_REPOS_DIR):
    _d.mkdir(parents=True, exist_ok=True)

# Keep Hugging Face downloads self-contained inside the app folder unless overridden
os.environ.setdefault("HF_HOME", str(MODELS_CACHE_DIR / "huggingface"))
os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")
os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
os.environ.setdefault("HF_HUB_DOWNLOAD_TIMEOUT", "120")
os.environ.setdefault("HF_HUB_ETAG_TIMEOUT", "30")
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
# Prevent transformers>=5 from making online Hugging Face kernel lookups when loading local weights
os.environ.setdefault("USE_HUB_KERNELS", "NO")

# Supported TTS Engines
ENGINE_CATALOG = {
    "omnivoice-amharic": {
        "id": "omnivoice-amharic",
        "name": "OmniVoice Amharic (Best Native Amharic + Cloning)",
        "repo_id": "Lab-et/omnivoice-amharic",
        "mode": "local",
        "supports_cloning": True,
        "supports_voice_design": True,
        "supports_random_voice": True,
        "sample_rate": 24000,
        "description": "Fine-tuned on ~331h Amharic speech; excels at ejectives, gemination, and 10s voice cloning.",
    },
    "omnivoice-base": {
        "id": "omnivoice-base",
        "name": "OmniVoice Multilingual (Voice Design + Cloning)",
        "repo_id": "k2-fsa/OmniVoice",
        "mode": "local",
        "supports_cloning": True,
        "supports_voice_design": True,
        "supports_random_voice": True,
        "sample_rate": 24000,
        "description": "600+ language zero-shot TTS with explicit Voice Design attributes (sex, age, pitch, whisper).",
    },
    "mms-amharic": {
        "id": "mms-amharic",
        "name": "Meta MMS Amharic (Ultra-Fast Offline)",
        "repo_id": "facebook/mms-tts-amh",
        "mode": "local",
        "supports_cloning": False,
        "supports_voice_design": False,
        "supports_random_voice": False,
        "sample_rate": 16000,
        "description": "Lightweight VITS model (~150 MB) for instant offline Amharic synthesis with DSP age/sex/emotion shaping.",
    },
    "edge-tts": {
        "id": "edge-tts",
        "name": "Microsoft Edge TTS (Online Neural: Ameha & Mekdes)",
        "repo_id": "rany2/edge-tts",
        "mode": "online",
        "supports_cloning": False,
        "supports_voice_design": False,
        "supports_random_voice": False,
        "sample_rate": 24000,
        "description": "Uses rany2/edge-tts with am-ET-AmehaNeural (Male) and am-ET-MekdesNeural (Female).",
    },
}

AGE_PROFILES = {
    "child": {
        "label": "Child (6–11)",
        "instruct": "child",
        "pitch_shift_semitones": 4.2,
        "formant_shift": 1.18,
        "speed_mult": 1.04,
    },
    "teenager": {
        "label": "Teenager (12–19)",
        "instruct": "teenager",
        "pitch_shift_semitones": 1.8,
        "formant_shift": 1.08,
        "speed_mult": 1.03,
    },
    "young_adult": {
        "label": "Young Adult (20–34)",
        "instruct": "young adult",
        "pitch_shift_semitones": 0.0,
        "formant_shift": 1.0,
        "speed_mult": 1.0,
    },
    "middle_aged": {
        "label": "Middle-Aged (35–59)",
        "instruct": "middle-aged",
        "pitch_shift_semitones": -0.8,
        "formant_shift": 0.97,
        "speed_mult": 0.97,
    },
    "elderly": {
        "label": "Elderly (60+)",
        "instruct": "elderly",
        "pitch_shift_semitones": -1.8,
        "formant_shift": 0.93,
        "speed_mult": 0.91,
    },
}

SEX_PROFILES = {
    "female": {
        "label": "Female",
        "instruct": "female",
        "pitch_shift_semitones": 3.2,
        "formant_shift": 1.12,
    },
    "male": {
        "label": "Male",
        "instruct": "male",
        "pitch_shift_semitones": -3.2,
        "formant_shift": 0.90,
    },
    "androgynous": {
        "label": "Neutral / Androgynous",
        "instruct": "",
        "pitch_shift_semitones": 0.0,
        "formant_shift": 1.0,
    },
}

EMOTION_PROFILES = {
    "neutral": {
        "label": "Neutral / Natural",
        "pitch_offset": 0.0,
        "speed_mult": 1.0,
        "energy_db": 0.0,
        "brightness": 0.0,
        "whisper_mix": 0.0,
        "warmth": 0.0,
        "guidance_scale": 2.0,
        "class_temperature": 0.0,
        "position_temperature": 5.0,
        "instruct_style": None,
        "pitch_hint": "moderate pitch",
    },
    "happy": {
        "label": "Happy / Joyful",
        "pitch_offset": 1.5,
        "speed_mult": 1.06,
        "energy_db": 1.5,
        "brightness": 0.35,
        "whisper_mix": 0.0,
        "warmth": 0.2,
        "guidance_scale": 2.3,
        "class_temperature": 0.15,
        "position_temperature": 5.0,
        "instruct_style": None,
        "pitch_hint": "high pitch",
    },
    "excited": {
        "label": "Excited / Energetic",
        "pitch_offset": 2.4,
        "speed_mult": 1.12,
        "energy_db": 2.5,
        "brightness": 0.5,
        "whisper_mix": 0.0,
        "warmth": 0.1,
        "guidance_scale": 2.5,
        "class_temperature": 0.25,
        "position_temperature": 5.5,
        "instruct_style": None,
        "pitch_hint": "high pitch",
    },
    "calm": {
        "label": "Calm / Warm",
        "pitch_offset": -0.6,
        "speed_mult": 0.92,
        "energy_db": -0.5,
        "brightness": -0.2,
        "whisper_mix": 0.05,
        "warmth": 0.45,
        "guidance_scale": 1.8,
        "class_temperature": 0.0,
        "position_temperature": 4.0,
        "instruct_style": None,
        "pitch_hint": "low pitch",
    },
    "sad": {
        "label": "Sad / Melancholic",
        "pitch_offset": -1.6,
        "speed_mult": 0.87,
        "energy_db": -2.0,
        "brightness": -0.4,
        "whisper_mix": 0.12,
        "warmth": 0.3,
        "guidance_scale": 1.7,
        "class_temperature": 0.0,
        "position_temperature": 3.5,
        "instruct_style": None,
        "pitch_hint": "low pitch",
    },
    "angry": {
        "label": "Angry / Firm",
        "pitch_offset": 0.8,
        "speed_mult": 1.09,
        "energy_db": 3.0,
        "brightness": 0.55,
        "whisper_mix": 0.0,
        "warmth": -0.1,
        "guidance_scale": 2.6,
        "class_temperature": 0.2,
        "position_temperature": 5.5,
        "instruct_style": None,
        "pitch_hint": "moderate pitch",
    },
    "fearful": {
        "label": "Urgent / Tense",
        "pitch_offset": 2.0,
        "speed_mult": 1.11,
        "energy_db": 0.5,
        "brightness": 0.25,
        "whisper_mix": 0.18,
        "warmth": -0.15,
        "guidance_scale": 2.4,
        "class_temperature": 0.2,
        "position_temperature": 5.5,
        "instruct_style": None,
        "pitch_hint": "high pitch",
    },
    "whisper": {
        "label": "Whisper / Intimate",
        "pitch_offset": 0.0,
        "speed_mult": 0.90,
        "energy_db": -3.0,
        "brightness": -0.1,
        "whisper_mix": 0.65,
        "warmth": 0.2,
        "guidance_scale": 2.0,
        "class_temperature": 0.05,
        "position_temperature": 4.5,
        "instruct_style": "whisper",
        "pitch_hint": "moderate pitch",
    },
    "storyteller": {
        "label": "Storyteller / Expressive",
        "pitch_offset": 0.5,
        "speed_mult": 0.96,
        "energy_db": 1.0,
        "brightness": 0.15,
        "whisper_mix": 0.0,
        "warmth": 0.35,
        "guidance_scale": 2.4,
        "class_temperature": 0.2,
        "position_temperature": 5.0,
        "instruct_style": None,
        "pitch_hint": "moderate pitch",
    },
}

NONVERBAL_TAGS = [
    {"tag": "[laughter]", "label": "Laughter"},
    {"tag": "[sigh]", "label": "Sigh"},
    {"tag": "[surprise-oh]", "label": "Surprise (Oh)"},
    {"tag": "[surprise-ah]", "label": "Surprise (Ah)"},
    {"tag": "[question-ei]", "label": "Question (Ei)"},
    {"tag": "[dissatisfaction-hnn]", "label": "Disapproval (Hnn)"},
]

SAMPLE_AMHARIC_TEXTS = [
    {
        "title": "ሰላምታ (Greeting)",
        "text": "ሰላም እንዴት ናችሁ? ዛሬ በአማርኛ ድምፅ ማመንጫ መተግበሪያችን አዲስ ሙከራ እያደረግን ነው።",
    },
    {
        "title": "ዜና እና ቁጥሮች (News & Numbers)",
        "text": "ዶ/ር አበበ በ2018 ዓ.ም. በተካሄደው ስብሰባ 75% ድምፅ አግኝተዋል። ስብሰባው ከጠዋቱ 3:30 ሰዓት ተጀመረ።",
    },
    {
        "title": "ስሜታዊ ንግግር (Expressive)",
        "text": "[laughter] በእውነት ይህን አስደናቂ ዜና ስሰማ በጣም ደስ አለኝ! እንዴት ያለ ግሩም ቀን ነው!",
    },
    {
        "title": "ተረት (Storytelling)",
        "text": "በአንድ ወቅት በአዲስ አበባ ከተማ ውስጥ አንድ ብልህ ወጣት ነበር። ሁልጊዜም አዳዲስ ነገሮችን መፍጠር ይወድ ነበር።",
    },
]

VOICE_TRAINING_PROMPTS = [
    "ሰላም፣ ስሜ [ስም] ይባላል። ዛሬ ድምፄን ለአማርኛ ንግግር ስርዓት እየቀዳሁ ነው። ጸሐይ በጠዋት ስትወጣ አዲስ ቀን ይጀምራል።",
    "ጠዋት በሰዓቱ ተነስቼ ቡና ጠጣሁና ወደ ሥራ ሄድኩ። ጨረቃና ከዋክብት በሌሊት ሰማይ ላይ ያበራሉ።",
    "ዶክተር አበበ ከአዲስ አበባ ወደ ባሕር ዳር ተጓዙ። በመንገድ ላይ ቆንጆ ተራሮችንና ወንዞችን አዩ።",
]
