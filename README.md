# Narration Studio

## From script to downloadable WAV

Paste your script and choose a language. When the WAV is ready, listen in **Preview** or click **Download WAV**.

| Before generation | After generation |
| --- | --- |
| ![Narration Studio with the script field, language selector, and Generate WAV button](narration-studio-script.png) | ![Completed narration with a waveform preview and Download WAV button](narration-studio-preview.png) |

**You can also find your generated WAV in `~/Library/Application Support/NarrationStudio/exports`.** In Finder, choose **Go → Go to Folder** and paste the path.

## ▶️ Watch the YouTube demo

[**Watch Narration Studio in action on YouTube**](https://youtu.be/7LcVNV4ceNU) for a walkthrough from script to downloadable WAV, with an example of turning a recurring dashboard explanation into a short video. The demo also features my first digital avatar.

🎙️ Turn a script into English, Mandarin Chinese, or Japanese narration using a saved voice sample on an Apple Silicon Mac. Export a WAV for iMovie or another editor. No ChatGPT or HeyGen subscription is required.

📝 [**Read the article**](https://zhoulinli.github.io/posts/2026/11/local-ai-narration-on-mac/) to see why I built the tool and how it can help you reuse narration for dashboards, presentations, and tutorials.

## 1. Download and install

- Use a Mac with an Apple M-series chip. Check the **Chip** field in **Apple menu → About This Mac**.
- Install [Homebrew](https://brew.sh/) if needed. Then open Terminal and run:

```bash
brew install uv ffmpeg
```

- 📦 [Download the project ZIP](https://github.com/ZhouLinli/narration-studio/archive/refs/heads/main.zip), or select **Code → Download ZIP** on GitHub. In Finder, unzip it and keep the extracted folder together. The folder is normally named `narration-studio-main`.

## 2. Start the app

💻 If you extracted the ZIP in Downloads, run these commands in Terminal:

```bash
cd ~/Downloads/narration-studio-main
bash StartNarrationStudio.command
```

If you saved it elsewhere, type `cd ` (with a trailing space), drag the extracted folder into Terminal, and press Return. Then run `bash StartNarrationStudio.command`.

On first launch, uv downloads Python and the dependencies as needed. Keep Terminal open. The app opens in your browser. If it does not, open the local URL printed in Terminal.

### Reopen or stop the app

- **Starting from scratch:** Run the Terminal command above first. It starts the local service and normally opens the browser automatically. If it does not, open the URL printed in Terminal, usually `http://127.0.0.1:7860`.
- **Only the browser tab was closed:** If the Terminal process is still running, reopen the same URL. There is no need to run the command again. A new tab may not show the previous preview, but completed WAVs are in the exports folder below.
- **The service was stopped or the Mac restarted:** Run the Terminal command again. The browser address works only while the local service is running. To stop it, return to Terminal and press **Control+C**.

## 3. Save your voice sample once

1. In **Voice sample**, select a clean recording of your own voice, ideally 5–10 seconds. The app accepts 3–30 seconds and can extract the audio from a video.
2. In **Exact words spoken in the sample**, enter what you actually said in that recording.
3. Click **Save voice sample**. When the page says **Voice sample saved**, you can skip this step on later launches. Upload again only to replace the saved voice.

## 4. Generate and download a WAV

1. Paste the text you want read aloud into **Paste your new script**. Long passages are split automatically. Start with a single sentence to check pronunciation and voice similarity.
2. Choose English, Chinese, or Japanese and click **Generate WAV**. On the first generation, downloading and loading the model can take a while, and the progress bar may stay at **0%** temporarily. Leave the page and Terminal open. If the page reports an error, check the last lines in Terminal.
3. 🎧 Listen under **Preview**, then use **Download WAV** to save the file. In iMovie, import the WAV and drag it below your visuals in the timeline.

**Want another recording?** Paste a new script, choose the language, and click **Generate another WAV**. It starts immediately on the same page. **Download WAV** saves the current result.

**Need to stop?** Click **Stop generation**. The app stops as soon as the current model operation returns. A previous WAV stays available.

## Where your files are saved

The app runs locally with Qwen3-TTS Base through MLX Audio. The reference recording and its transcript are saved under `~/Library/Application Support/NarrationStudio`. WAV files are saved automatically in `~/Library/Application Support/NarrationStudio/exports`. In Finder, use **Go → Go to Folder** to open it. The repository contains no voice samples.

- [Qwen3-TTS](https://github.com/QwenLM/Qwen3-TTS)
- [MLX Audio](https://github.com/Neywa-Labs/mlx-audio)
- [Apple’s iMovie import guide](https://support.apple.com/guide/imovie/mov6fa10197d/mac)
