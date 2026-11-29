# Narration Studio

A local browser interface for creating voiceovers from a script on an Apple Silicon Mac. Save a sample of your own voice once, then generate English, Mandarin Chinese, or Japanese narration and export a WAV for editing.

[中文说明](README.zh-CN.md)

## Setup

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and [FFmpeg](https://ffmpeg.org/download.html). If you use Homebrew, run:

```bash
brew install uv ffmpeg
```

Download or clone this repository, open Terminal in the project folder, and run:

```bash
bash StartNarrationStudio.command
```

The first launch downloads Python and dependencies as needed. The first synthesis downloads the Qwen3-TTS model. Keep Terminal open while using the browser interface. Press Control+C to stop.

## Create a voiceover

1. Choose a clean recording of your own voice, ideally 5–10 seconds, with no music or overlapping voices. The app accepts 3–30 seconds and can extract audio from a video.
2. Enter the exact words spoken in that sample and click **保存声音样本** (Save voice sample).
3. Paste the **new** narration into the main box. Separate paragraphs with blank lines and keep each paragraph at or below 600 characters.
4. Pick English, Chinese, or Japanese and click **生成 WAV** (Generate WAV). Preview or download the file under **下载 WAV**.
5. Import the WAV into iMovie and drag it below your visuals in the timeline.

On later runs, reuse the saved sample and paste a new script. Test one sentence in each language before generating a full episode. Listen for pronunciation and rhythm as well as voice similarity.

## Local files and model

The browser connects to your own Mac at 127.0.0.1. Narration runs with Qwen3-TTS Base via MLX Audio. No ChatGPT or HeyGen subscription is required. The app saves the reference audio, its transcript, and exported WAVs under `~/Library/Application Support/NarrationStudio`. Keep a backup of your reference if you plan to move machines. This repository includes no voice samples.

- [Qwen3-TTS](https://github.com/QwenLM/Qwen3-TTS)
- [MLX Audio](https://github.com/Neywa-Labs/mlx-audio)
- [Apple’s iMovie import guide](https://support.apple.com/guide/imovie/mov6fa10197d/mac)
