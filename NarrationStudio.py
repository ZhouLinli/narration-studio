#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["gradio>=5,<7", "mlx-audio", "soundfile"]
# ///
"""Paste scripts and export narration with a reusable local voice sample."""

from functools import lru_cache
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from threading import Event
from time import monotonic
from uuid import uuid4

os.environ["GRADIO_ANALYTICS_ENABLED"] = "False"

import gradio as gr
import numpy as np
import soundfile as sf

PROFILE = Path.home() / "Library" / "Application Support" / "NarrationStudio"
MODEL = "mlx-community/Qwen3-TTS-12Hz-1.7B-Base-8bit"


def save_voice(source, reference_text):
    if not source or not reference_text.strip():
        raise gr.Error("Choose a recording of your own voice and enter the exact words spoken in it.")
    PROFILE.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=PROFILE) as folder:
        wav = Path(folder) / "reference.wav"
        try:
            subprocess.run(
                ["ffmpeg", "-nostdin", "-v", "error", "-i", source,
                 "-vn", "-ac", "1", "-ar", "24000", str(wav)],
                check=True, capture_output=True,
            )
        except (OSError, subprocess.CalledProcessError) as error:
            raise gr.Error("Could not extract audio. Check that the file has a playable audio track and FFmpeg is installed.") from error
        duration = sf.info(wav).duration
        if not 3 <= duration <= 30:
            raise gr.Error("Choose a sample between 3 and 30 seconds. Start with 5–10 seconds.")
        wav.replace(PROFILE / "reference.wav")
    (PROFILE / "reference.txt").write_text(reference_text.strip(), encoding="utf-8")
    return "Voice sample saved. Paste a new script below and click Generate WAV."


@lru_cache(maxsize=1)
def load_voice_model():
    from mlx_audio.tts.utils import load_model

    return load_model(MODEL)


def split_script(script):
    # Keep model requests short while accepting the entire script in one paste.
    chunk_size = 600
    for paragraph in re.split(r"\n\s*\n", script):
        remaining = paragraph.strip()
        while len(remaining) > chunk_size:
            window = remaining[:chunk_size]
            sentence_ends = [
                match.end() for match in re.finditer(r"[.!?]+(?=\s|$)|[。！？]+", window)
                if match.end() >= chunk_size // 2
            ]
            spaces = list(re.finditer(r"\s+", window))
            cut = sentence_ends[-1] if sentence_ends else (spaces[-1].start() if spaces else chunk_size)
            if cut < chunk_size // 2:
                cut = chunk_size
            yield remaining[:cut].strip()
            remaining = remaining[cut:].lstrip()
        if remaining:
            yield remaining


active_jobs = {}


def stop_generation(request: gr.Request):
    job = active_jobs.get(request.session_hash)
    if job is None:
        return gr.skip()
    job.set()
    return gr.update(value="Stopping…", interactive=False)


def generate(script, language, stopped):
    reference_audio = PROFILE / "reference.wav"
    reference_text = PROFILE / "reference.txt"
    if not reference_audio.exists() or not reference_text.exists():
        raise gr.Error("Save a voice sample before generating narration.")
    paragraphs = list(split_script(script))
    if not paragraphs:
        raise gr.Error("Paste the new script you want to narrate.")
    if stopped.is_set():
        return None
    model = load_voice_model()
    transcript = reference_text.read_text(encoding="utf-8")
    parts = []
    for paragraph in paragraphs:
        if stopped.is_set():
            return None
        for result in model.generate(
            text=paragraph, lang_code=language.lower(),
            ref_audio=str(reference_audio), ref_text=transcript,
        ):
            if stopped.is_set():
                return None
            rate = result.sample_rate
            if parts:
                parts.append(np.zeros(int(rate * 0.25), dtype=np.float32))
            parts.append(np.asarray(result.audio, dtype=np.float32).reshape(-1))
    if stopped.is_set():
        return None
    if not parts:
        raise gr.Error("The model returned no audio. Try a short sentence first.")
    destination = PROFILE / "exports"
    destination.mkdir(exist_ok=True)
    output = destination / f"{language.lower()}-{uuid4().hex[:10]}.wav"
    with TemporaryDirectory(dir=destination) as folder:
        staged = Path(folder) / output.name
        sf.write(staged, np.concatenate(parts), rate)
        if stopped.is_set():
            return None
        staged.replace(output)
    return str(output)



def run_generation(script, language, previous_audio, seconds_per_character, request: gr.Request):
    if not script or not script.strip():
        raise gr.Error("Paste the script you want to narrate.")
    if seconds_per_character:
        minutes = max(1, round(len(script) * seconds_per_character / 60))
        estimate = f"About {minutes} min based on your last run."
    else:
        estimate = "This may take several minutes, or longer for long scripts or the first model download."
    stopped = active_jobs.setdefault(request.session_hash, Event())
    try:
        yield (
            gr.update(visible=False), gr.update(visible=False),
            gr.update(value="Stop generation", visible=True, interactive=True),
            gr.update(interactive=False), gr.update(interactive=False),
            f"**Generating audio.** {estimate} Keep this tab and Terminal open.",
            gr.skip(), gr.skip(), gr.skip(),
        )
        started = monotonic()
        try:
            audio = generate(script, language, stopped)
        except Exception:
            yield restore_controls(previous_audio, "**Generation failed.** Check Terminal for details.")
            raise
        if audio is None:
            yield restore_controls(previous_audio, "**Generation stopped.**")
            return
        yield (
            gr.update(value="Generate another WAV", visible=True, variant="secondary"),
            gr.update(value=audio, visible=True), gr.update(visible=False),
            gr.update(interactive=True), gr.update(interactive=True),
            "**Your WAV is ready.**", audio, audio,
            (monotonic() - started) / max(1, len(script)),
        )
    finally:
        active_jobs.pop(request.session_hash, None)


def restore_controls(previous_audio, message):
    return (
        gr.update(value="Generate another WAV" if previous_audio else "Generate WAV",
                  visible=True, variant="secondary" if previous_audio else "primary"),
        gr.update(visible=bool(previous_audio)), gr.update(visible=False),
        gr.update(interactive=True), gr.update(interactive=True),
        message + (" Your previous WAV is still available." if previous_audio else ""),
        gr.skip(), gr.skip(), gr.skip(),
    )


def voice_status():
    if all((PROFILE / name).is_file() for name in ("reference.wav", "reference.txt")):
        return "**Voice sample saved.** Paste a script, choose a language, and click **Generate WAV**. No upload needed."
    return "**Set up your voice once.** Add a recording and its exact transcript below, then click **Save voice sample**."


with gr.Blocks(title="Narration Studio") as app:
    gr.Markdown("# Narration Studio")
    gr.Markdown("[▶️ Watch the YouTube demo](https://youtu.be/7LcVNV4ceNU) · [📖 User guide](https://github.com/ZhouLinli/narration-studio#readme)")
    status = gr.Markdown(voice_status())
    with gr.Accordion("Voice sample (one-time setup or optional replacement)",
                      open=not all((PROFILE / name).is_file() for name in ("reference.wav", "reference.txt"))):
        sample = gr.File(label="Your audio or video (5–10 seconds recommended)", type="filepath")
        source_text = gr.Textbox(label="Exact words spoken in the sample")
        gr.Button("Save voice sample").click(save_voice, [sample, source_text], status)
    script = gr.Textbox(label="Paste your new script", info="Long text is split automatically.", lines=10)
    language = gr.Dropdown(["English", "Chinese", "Japanese"], value="English", label="Narration language")
    generation_status = gr.Markdown()
    latest_audio = gr.State()
    seconds_per_character = gr.State()
    with gr.Row():
        download = gr.DownloadButton("Download WAV", variant="primary", visible=False)
        generate_button = gr.Button("Generate WAV", variant="primary")
        stop_button = gr.Button("Stop generation", variant="stop", visible=False)
    preview = gr.Audio(label="Preview", interactive=False)
    gr.Markdown("**Saved WAVs:** In Finder, choose **Go → Go to Folder** and enter "
                "`~/Library/Application Support/NarrationStudio/exports`.")
    with gr.Accordion("Quick start", open=False):
        launcher = Path(__file__).resolve().with_name("StartNarrationStudio.command")
        gr.Markdown(
            f'Run in Terminal:\n\n```bash\nbash "{launcher}"\n```\n\n'
            "Keep Terminal open. Reopen [http://127.0.0.1:7860](http://127.0.0.1:7860) "
            "while the app is running, or use the address printed in Terminal."
        )

    stop_button.click(stop_generation, outputs=stop_button, queue=False, show_progress="hidden")

    generate_button.click(
        run_generation,
        inputs=[script, language, latest_audio, seconds_per_character],
        outputs=[
            generate_button, download, stop_button, script, language, generation_status,
            preview, latest_audio, seconds_per_character,
        ],
        trigger_mode="once",
        show_progress="hidden",
    )

if __name__ == "__main__":
    app.queue(default_concurrency_limit=1).launch(
        server_name="127.0.0.1", inbrowser=True,
        allowed_paths=[str(PROFILE / "exports")],
    )
