# Narration Studio

A local browser interface for creating voiceovers from a script on an Apple Silicon Mac. Save a sample of your own voice once, then generate English, Mandarin Chinese, or Japanese narration and export a WAV for editing.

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
2. Enter the exact words spoken in that sample and click **Save voice sample**.
3. Paste the **new** narration into the main box. Paste the whole script. Long passages are split automatically.
4. Pick English, Chinese, or Japanese and click **Generate WAV**. Preview or download the file under **Download WAV**.
5. Import the WAV into iMovie and drag it below your visuals in the timeline.

When the page says **Voice sample saved**, paste a new script and generate. Upload again only if you want to replace your saved voice sample. Test one sentence in each language before generating a full episode. Listen for pronunciation and rhythm as well as voice similarity.

## Local files and model

The browser connects to your own Mac at 127.0.0.1. Narration runs with Qwen3-TTS Base via MLX Audio. No ChatGPT or HeyGen subscription is required. The app saves the reference audio, its transcript, and exported WAVs under `~/Library/Application Support/NarrationStudio`. Keep a backup of your reference if you plan to move machines. This repository includes no voice samples.

- [Qwen3-TTS](https://github.com/QwenLM/Qwen3-TTS)
- [MLX Audio](https://github.com/Neywa-Labs/mlx-audio)
- [Apple’s iMovie import guide](https://support.apple.com/guide/imovie/mov6fa10197d/mac)
