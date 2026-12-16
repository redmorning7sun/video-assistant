# Teach AI to Watch Videos

**让 AI 学会看视频**

[简体中文](./README.md) · **English**

Give your AI a video. It can compare frames, audio, and captions to answer questions, reconstruct a demonstration, and show you where to look in the original.

给 AI 一段视频，让它对照画面、原声和字幕，回答具体问题、还原操作步骤，并标出证据出现的时间。

## Try these prompts

| Task | What to ask |
| --- | --- |
| Inspect a silent recording | What changed on screen when the setting took effect? Flag any clicks you can only infer. |
| Learn from a tutorial | Turn the demonstration into steps I can follow. Include timestamps, button labels, and expected results. |
| Check captions | Compare the captions with the narration and the specs on screen. Flag any product names, numbers, or units that might be wrong. |

This is an open-source skill for AI assistants such as Codex. After installation, type `$video-assistant` and include your request and media. It works with accessible links from Bilibili, YouTube, and other supported sites, as well as local videos, silent screen recordings, GIFs, and audio files.

[Installation](#installation) · [Command examples](#command-examples) · [Follow the v2.1 release candidate](https://github.com/redmorning7sun/video-assistant/pull/1)

## Six modes in the v2.1 release candidate

[Try the candidate](https://github.com/redmorning7sun/video-assistant/tree/codex/video-evidence-v2-1). These options require the candidate branch. The installation instructions below install main.

```sh
git clone --branch codex/video-evidence-v2-1 --single-branch https://github.com/redmorning7sun/video-assistant.git video-assistant-rc
cd video-assistant-rc
```

| Mode | Example request |
| --- | --- |
| quick | Tell me whether this episode is worth watching. |
| watch | Summarize the video with timestamps. |
| deep | Inspect the screen before and after each scene change. |
| verify | Compare the speaker’s claims with primary sources. |
| learn | Walk me through the proof on the board and give me a practice problem. |
| reproduce | List the steps, prerequisites, and expected results. |

Pass `-Mode deep -Reuse` to the Windows launcher or `--mode deep --reuse` to the Python entry point. Quick mode skips transcription when native captions exist. The last four modes sample up to 72 extra frames around scene changes. Reuse is opt-in and expires after one hour for online sources. External verification and desktop actions depend on the assistant’s tools and permissions.

## How it works

- **Media handling.** The skill uses `yt-dlp` for online sources. Local inputs include MP4, MKV, WebM, AVI, FLV, MOV, GIF, MP3, WAV, M4A, FLAC, OGG, AAC, and `file://` paths. Audio-only files skip frame extraction, even if they contain cover art. Silent videos and GIFs skip transcription.
- **Caption timing.** The skill reads matching SRT, ASS, and VTT files, embedded text tracks, and manual or automatic platform captions. When you select a clip with `--start` and `--end`, add `source_offset_seconds` from `manifest.json` to a clip timestamp to find the same moment in the original.
- **Speech recognition.** The default `--lang auto` records the detected language and confidence. The skill retries nearby low-confidence or repetitive passages together and logs revisions in `revisions.json`. Use `recheck` with a glossary to revisit selected passages.
- **Captions burned into the image.** Optical character recognition (OCR) reads text directly from frames and flags mismatches with the transcript. The skill accounts for rotation and samples several regions. Set `--subtitle-region` to `auto`, `top`, `middle`, `bottom`, or `full`.
- **Frame previews.** Start with the nine-frame grid in `quick.jpg`, caption samples in `subs_sample.jpg`, or section previews in `overview_*.jpg`. The manifest points to individual frames via `frames_dir`. If [video-understanding](https://github.com/ztough926/video-understanding) is unavailable, FFmpeg samples frames at regular intervals and the manifest records `ffmpeg_fallback`.
- **Output and privacy.** Folder names include a short hash of the source, playlist item, and clip boundaries. A folder lock prevents simultaneous writes. Logs and manifests redact URL credentials and sensitive parameters. Git ignores `references/interests.md` and `.env`. Review generated files before sharing them.

## Choose an answer format

**Direct answer.** Ask about a scene, a technique, or a step in a tutorial. The assistant uses [SKILL.md](./SKILL.md) to check the available audio and visuals, then answers in chat.

**Written analysis.** Ask for a video analysis or a specific document. The [report templates](./references/report-templates.md) cover a quick overview (`速览.md`), study notes (`知识摘要.md`), and a standalone summary (`总结.md`). Ask for English output if you prefer.

## Repository guide

| Path | Purpose |
| --- | --- |
| [SKILL.md](./SKILL.md) · [agents/openai.yaml](./agents/openai.yaml) | Assistant instructions and Codex display name |
| [references/](./references/) | Report templates and a sample preferences file. Copy `interests.example.md` to `interests.md` for local preferences. |
| [scripts/run.ps1](./scripts/run.ps1) | Windows background launcher |
| [scripts/prepare.py](./scripts/prepare.py) | Media inspection, downloads, clipping, frame extraction, and targeted review |
| [scripts/subtitles.py](./scripts/subtitles.py) | Caption parsing and time conversion |
| [scripts/asr.py](./scripts/asr.py) | Local CPU transcription with faster-whisper |
| [scripts/ocr_subs.py](./scripts/ocr_subs.py) | On-screen caption recognition with RapidOCR |
| [scripts/sync-skill.ps1](./scripts/sync-skill.ps1) | Installs or updates the skill for Codex |
| [scripts/verify.py](./scripts/verify.py) · [tests/test_pipeline.py](./tests/test_pipeline.py) | Syntax checks and offline tests |
| [LICENSE](./LICENSE) | MIT license |

## Installation

**Why does the name `video-assistant` still appear?** The display name is “Teach AI to Watch Videos”. The repository URL, `$video-assistant` command, installation paths, and environment variables stay the same so existing setups keep working. Older releases used the name Video Assistant.

### 1. Clone and install with Windows PowerShell

```powershell
git clone https://github.com/redmorning7sun/video-assistant.git
cd video-assistant
powershell -ExecutionPolicy Bypass -File .\scripts\sync-skill.ps1
```

The sync script copies the skill to `~\.agents\skills\video-assistant` and creates a directory junction at `~\.codex\skills\video-assistant`. It preserves your local `interests.md` and can migrate one from the previous installation.

### 2. Check your dependencies

- **Base tools.** Install Python 3.11 or later, FFmpeg, FFprobe, and Git. Online videos also require `yt-dlp`.
- **Files with an audio track.** The main branch runs transcription even when captions are available. Install `faster-whisper` in a virtual environment and point `VIDEO_ASSISTANT_ASR_PYTHON` to its Python executable. The fallback environments are `~/.cache/video-assistant/whisperx-venv` and `~/.cache/watch/whisperx-venv`. Silent videos and GIFs skip this step.
- **Optional OCR.** Install `rapidocr_onnxruntime` in a separate environment and set `VIDEO_ASSISTANT_OCR_PYTHON` to its Python executable. The fallback environments are `~/.cache/video-assistant/ocr-venv` and `~/.cache/video-brief/ocr-venv`. Without OCR, you can still inspect caption samples visually.

### 3. Optional configuration

The skill checks the following files in order. Existing environment variables take precedence.

1. `$env:VIDEO_ASSISTANT_HOME\.env`
2. `~\.config\video-assistant\.env`
3. `~\.config\watch\.env` (legacy)

```dotenv
VIDEO_ASSISTANT_OUT="D:\MyVideos\video-assistant"
VIDEO_ASSISTANT_WHISPER_MODEL="small"
VIDEO_ASSISTANT_PROXY="http://127.0.0.1:7897"
```

## Command examples

### Prepare media in the background

```powershell
# Online video with automatic language and caption region detection
powershell -ExecutionPolicy Bypass -File "$env:USERPROFILE\.agents\skills\video-assistant\scripts\run.ps1" `
  -Source "https://www.bilibili.com/video/BV1xx?p=2" -Start 3:00 -End 8:00

# Use an authorized browser session and an optional proxy
powershell -ExecutionPolicy Bypass -File "$env:USERPROFILE\.agents\skills\video-assistant\scripts\run.ps1" `
  -Source "<video-url>" -CookiesFromBrowser edge -Proxy "http://127.0.0.1:7897"

# Local video, vertical clip, silent recording, or podcast
powershell -ExecutionPolicy Bypass -File "$env:USERPROFILE\.agents\skills\video-assistant\scripts\run.ps1" `
  -Source "D:\Media\portrait-demo.mp4" -SubtitleRegion auto
```

### Review selected passages

```powershell
# Retry selected transcript segments with a glossary
python scripts\prepare.py recheck "<out_dir>" --terms "WhisperModel,RapidOCR" --segs 3,7

# Capture caption strips at specific times
python scripts\prepare.py strips "<out_dir>" --times "0:41,2:10,3:55"
```

### Run offline checks and tests

```powershell
python scripts\verify.py
```
