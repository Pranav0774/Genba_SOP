# Setup guide

How to install and run the Genba Video → SOP Generator on a new Windows machine. Everything runs
offline after the first setup.

The project can be in any folder. In this guide `C:\genba-sop` is used as the example; use your own
folder wherever it appears. All commands below are run in PowerShell from the project folder.

## 1. What you need

| Item | Notes |
|---|---|
| Windows 10 or 11 | Tested on Windows 11 |
| Python 3.14 | Tested on 3.14.3. In the installer, tick "Add python.exe to PATH" |
| Git | To clone the repository |
| Disk space | About 15 GB free (models about 10 GB, plus videos and outputs) |
| Memory | 16 GB. The text model needs about 5 GB of free memory while it runs |
| GPU (optional) | A 4 GB NVIDIA GPU speeds up Ollama. Without one everything still runs, on the CPU, more slowly |

## 2. Get the code

```powershell
git clone https://github.com/Pranav0774/Genba_SOP.git C:\genba-sop
cd C:\genba-sop
```

## 3. Python packages

```powershell
python -m venv venv
venv\Scripts\python.exe -m pip install -r requirements.txt
```

This takes a few minutes. To activate the environment in PowerShell, use `venv\Scripts\Activate.ps1`
(not `activate.bat`).

Keep `av` at 18.1.1. Version 19 does not work with this faster-whisper version.

## 4. ffmpeg

Download a Windows build of ffmpeg (for example the "essentials" build from https://www.gyan.dev/ffmpeg/builds/),
and copy `ffmpeg.exe` from its `bin` folder to `tools\ffmpeg\bin\ffmpeg.exe` inside the project folder.
If ffmpeg is already installed and on the PATH, this step can be skipped. ffmpeg is run as a separate
program, never linked into the code.

## 5. Ollama (text model)

1. Install Ollama from https://ollama.com and start it.
2. Download the model used for steps, tools and translation:

```powershell
ollama pull qwen2.5:7b-instruct
```

3. Check that it is listed:

```powershell
ollama list
```

`qwen2.5vl:7b` is only needed for the optional photo-by-content mode and can be skipped. The app does not use it; see [why](reference/Task6_image_model/README.md).

The models are about 5 GB each. To keep them off the C: drive, open the Ollama window, go to
**Settings**, and set **Model location** to a folder on another drive. Then quit Ollama from its tray
icon and start it again. This setting overrides the `OLLAMA_MODELS` environment variable.

## 6. Speech models (downloaded automatically)

These download on first use into the `hf_cache` folder inside the project:

| Model | Used for | Size |
|---|---|---|
| faster-whisper large-v3 | Japanese speech to text | about 3 GB |
| faster-whisper small | English speech to text | about 0.5 GB |
| ReazonSpeech k2-v2 (sherpa-onnx) | Second Japanese recogniser for the accuracy check | about 160 MB |

To keep them somewhere else, set `hf_home` in `config.ini` (step 7).

## 7. Machine settings (optional)

Nothing needs to be set for a standard install. To change where ffmpeg or the speech models are,
the Ollama address, or the model names, copy the example file and edit the copy:

```powershell
Copy-Item config.example.ini config.ini
notepad config.ini
```

Every setting is explained in the file. `config.ini` is not stored in git, so each machine keeps its own.
All other paths are worked out from the project folder by `config.py`.

## 8. Videos

Put videos in `videos\japanese\` or `videos\english\` (create the folders if they are missing), or add
them with **Add a new video** in the app. The name decides the language: `jap_....mp4` is Japanese,
`eng_....mp4` is English. Videos are not stored in the repository.

## 9. Run the review app

```powershell
venv\Scripts\python.exe -m streamlit run app.py
```

The app opens in the browser. Pick a video, run the stages, correct the steps, tools and photos,
then build the Word SOP. Output goes to `reference\<Language>\SOPs\`.

## 10. Run the stages without the app (optional)

```powershell
venv\Scripts\python.exe transcribe_video.py eng_07
venv\Scripts\python.exe step_split.py eng_07
venv\Scripts\python.exe merge_steps.py eng_07
venv\Scripts\python.exe extract_tools_safety.py eng_07
venv\Scripts\python.exe generate_sop_docx.py eng_07
```

## 11. Check that it works

Put a short video (under 2 minutes) in `videos\english\` as `eng_test.mp4` and run all stages from
the app. The first run downloads the speech model, so it takes longer. The Word file
`reference\English\SOPs\eng_test_SOP_reviewed.docx` should have a title, tools, safety points and one
photo per step.

## Problems

| Problem | Fix |
|---|---|
| "model not found" from Ollama | Run `ollama pull qwen2.5:7b-instruct` and make sure Ollama is running |
| `ollama list` is empty although the models were downloaded | Ollama is looking in a different folder. Set **Model location** in Ollama's Settings (step 5), then restart Ollama |
| ffmpeg not found | Check `tools\ffmpeg\bin\ffmpeg.exe` exists in the project folder, or set `ffmpeg` in `config.ini` |
| Speech models download again, or go to an unexpected folder | An `HF_HOME` environment variable set earlier is used if `config.ini` has no `hf_home`. Set `hf_home` in `config.ini`, or remove the variable |
| C: drive fills up | Move the Ollama models (step 5) and the speech models (`hf_home` in step 7) to another drive |
| Text model is very slow | It runs on the CPU when there is no NVIDIA GPU. Close other programs to free memory |
| Japanese text shows as boxes in the console | Run `chcp 65001` first, or set `PYTHONIOENCODING=utf-8` |

## Related files

| File | What it is |
|---|---|
| `README.md` | How the pipeline works, the review app, repository layout |
| `requirements.txt` | Python packages with exact versions |
| `config.py`, `config.example.ini` | Project paths and the optional machine settings |
| `app.py`, `app_core.py` | The review app |
| `video_config.py` | Reads the video name and language from the command line |
| `reference/Japanese/genba_vocabulary.txt` | Word hints for Japanese speech recognition |
| `reference/Japanese/tool_vocabulary.txt` | Equipment names used to complete the tools list |
| `reference/Japanese/not_tool_words.txt` | Words that are never a tool (places, states, actions, roles) |
| `reference/Japanese/asr_corrections.txt` | Known speech-recognition errors fixed before extraction |
| `reference/glossary.txt` | Fixed English–Japanese terms for translation |
