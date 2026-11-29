# Narration Studio

Turn a script into English, Mandarin Chinese, or Japanese narration using a saved voice sample on an Apple Silicon Mac. Export a WAV for iMovie or another editor. No ChatGPT or HeyGen subscription is required.

## 1. Download and install

- Use a Mac with an Apple M-series chip. Check the **Chip** field in **Apple menu → About This Mac**.
- Install [Homebrew](https://brew.sh/) if needed. Then open Terminal and run:

```bash
brew install uv ffmpeg
```

- [Download the project ZIP](https://github.com/ZhouLinli/narration-studio/archive/refs/heads/main.zip), or select **Code → Download ZIP** on GitHub. In Finder, unzip it and keep the extracted folder together. The folder is normally named `narration-studio-main`.

## 2. Start the app

If you extracted the ZIP in Downloads, run these commands in Terminal:

```bash
cd ~/Downloads/narration-studio-main
bash StartNarrationStudio.command
```

If you saved it elsewhere, type `cd ` (with a trailing space), drag the extracted folder into Terminal, and press Return. Then run `bash StartNarrationStudio.command`.

On first launch, uv downloads Python and the dependencies as needed. Keep Terminal open. The app opens in your browser. If it does not, open the local URL printed in Terminal.

## 3. Save your voice sample once

1. In **Voice sample**, select a clean recording of your own voice, ideally 5–10 seconds. The app accepts 3–30 seconds and can extract the audio from a video.
2. In **Exact words spoken in the sample**, enter what you actually said in that recording.
3. Click **Save voice sample**. When the page says **Voice sample saved**, you can skip this step on later launches. Upload again only to replace the saved voice.

## 4. Generate and download a WAV

1. Paste the text you want read aloud into **Paste your new script**. Long passages are split automatically. Start with a single sentence to check pronunciation and voice similarity.
2. Choose English, Chinese, or Japanese and click **Generate WAV**. On the first generation, downloading and loading the model can take a while, and the progress bar may stay at **0%** temporarily. Leave the page and Terminal open. If the page reports an error, check the last lines in Terminal.
3. Listen under **Preview**, then use **Download WAV** to save the file. In iMovie, import the WAV and drag it below your visuals in the timeline.

When you are done, press **Control+C** in Terminal. To use the app again, run the same startup command from the project folder.

## Where your files are saved

The app runs locally with Qwen3-TTS Base through MLX Audio. The reference recording and its transcript are saved under `~/Library/Application Support/NarrationStudio`. WAV files are also saved in that folder's `exports` subfolder. In Finder, use **Go → Go to Folder** to open it. The repository contains no voice samples.

- [Qwen3-TTS](https://github.com/QwenLM/Qwen3-TTS)
- [MLX Audio](https://github.com/Neywa-Labs/mlx-audio)
- [Apple’s iMovie import guide](https://support.apple.com/guide/imovie/mov6fa10197d/mac)
