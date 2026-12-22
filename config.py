"""Where the project's files and tools are. Every script takes its paths from here.

Paths are built from the project folder (the folder this file is in), so the project runs from any
folder on any machine. Settings that depend on the machine (where ffmpeg is, the Ollama address, the
model names, the speech-model cache) have defaults that work for the setup guide and can be changed
in config.ini; copy config.example.ini to config.ini to do so. A relative path in config.ini is read
from the project folder.
"""
import configparser
import os
import shutil

ROOT = os.path.dirname(os.path.abspath(__file__))

_settings = configparser.ConfigParser()
_settings.read(os.path.join(ROOT, "config.ini"), encoding="utf-8")


def _setting(section, key, default):
    value = _settings.get(section, key, fallback="").strip()
    return value or default


def _path_setting(section, key, default):
    value = _setting(section, key, "")
    return os.path.normpath(os.path.join(ROOT, value)) if value else default


def project_path(*parts):
    """A path inside the project folder."""
    return os.path.join(ROOT, *parts)


# ---- machine settings --------------------------------------------------------------------------

def _find_ffmpeg():
    bundled = project_path("tools", "ffmpeg", "bin", "ffmpeg.exe" if os.name == "nt" else "ffmpeg")
    if os.path.exists(bundled):
        return bundled
    return shutil.which("ffmpeg") or bundled


FFMPEG = _path_setting("tools", "ffmpeg", None) or _find_ffmpeg()

OLLAMA_BASE_URL = _setting("ollama", "url", "http://localhost:11434").rstrip("/")
OLLAMA_URL = f"{OLLAMA_BASE_URL}/api/generate"
OLLAMA_TAGS_URL = f"{OLLAMA_BASE_URL}/api/tags"
TEXT_MODEL = _setting("ollama", "text_model", "qwen2.5:7b-instruct")
VISION_MODEL = _setting("ollama", "vision_model", "qwen2.5vl:7b")

# Speech models (faster-whisper, ReazonSpeech) are downloaded into this folder. It must be set before
# faster_whisper or huggingface_hub is imported, so every script imports config first. A value in
# config.ini wins; otherwise an HF_HOME already set on the machine is kept.
HF_HOME = _path_setting("models", "hf_home", None)
if HF_HOME:
    os.environ["HF_HOME"] = HF_HOME
else:
    HF_HOME = os.environ.setdefault("HF_HOME", project_path("hf_cache"))


# ---- project folders ---------------------------------------------------------------------------

LANGUAGE_FOLDERS = {"Japanese": "japanese", "English": "english"}
# speech-recognition transcripts used by the pipeline (Japanese: large-v3 with the vocabulary hint)
TRANSCRIPT_DIRS = {"Japanese": "Transcript_vocab_v3", "English": "Transcript"}


def reference_path(language, *parts):
    """reference/<Language>/..."""
    return project_path("reference", language, *parts)


def sops_path(language, filename=""):
    """reference/<Language>/SOPs/<filename>: everything the pipeline writes for a video."""
    return reference_path(language, "SOPs", filename) if filename else reference_path(language, "SOPs")


def transcript_path(video, language):
    return reference_path(language, TRANSCRIPT_DIRS[language], f"{video}.txt")


def videos_path(language, filename=""):
    """videos/japanese or videos/english."""
    folder = project_path("videos", LANGUAGE_FOLDERS[language])
    return os.path.join(folder, filename) if filename else folder


def video_path(video, language):
    return videos_path(language, f"{video}.mp4")


def audio_path(video, language):
    return videos_path(language, f"{video}_audio.wav")


def photos_path(video, language):
    """Scene photos and step_frames/ for a video. Japanese: photos/<video>; English: photos/English/<video>."""
    return project_path("photos", video) if language == "Japanese" else project_path("photos", "English", video)
