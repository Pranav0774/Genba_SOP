import subprocess
import os

import config  # sets the speech-model folder (HF_HOME) before faster_whisper is imported
from faster_whisper import WhisperModel


VIDEO_PATH = config.video_path("eng_01", "English")
AUDIO_PATH = config.videos_path("English", "eng_01_new_audio.wav")
MODEL_SIZE = "small"

print("Extracting audio from video...")
subprocess.run([
    config.FFMPEG,
    "-y",
    "-i", VIDEO_PATH,
    "-ar", "16000",
    "-ac", "1",
    AUDIO_PATH
], check=True)

print(f"Audio extracted to: {AUDIO_PATH}")

print(f"Loading faster-whisper model ({MODEL_SIZE})...")

model = WhisperModel(MODEL_SIZE, device="cpu", compute_type="int8")

print("Transcribing...")
segments, info = model.transcribe(
    AUDIO_PATH,
    vad_filter=True,
    language=None
)

print(f"\nDetected language: {info.language} (confidence: {info.language_probability:.2f})\n")
print("=" * 60)
print("TRANSCRIPT")
print("=" * 60)

for segment in segments:
    print(f"[{segment.start:.1f}s -> {segment.end:.1f}s] {segment.text}")

print("=" * 60)
print("\nTranscription Complete.")
