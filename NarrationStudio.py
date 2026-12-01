#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["gradio>=5,<7", "mlx-audio", "soundfile", "huggingface-hub"]
# ///
"""Paste scripts and export narration with a reusable local voice sample."""

from functools import lru_cache
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from threading import Event
from time import monotonic, time
from uuid import uuid4

os.environ["GRADIO_ANALYTICS_ENABLED"] = "False"

from huggingface_hub import try_to_load_from_cache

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
    return saved_voice_status()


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
    for part, paragraph in enumerate(paragraphs, start=1):
        if stopped.is_set():
            return None
        yield part, len(paragraphs)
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



def model_download_needed():
    weights = ("model.safetensors", "speech_tokenizer/model.safetensors")
    return not load_voice_model.cache_info().currsize and any(
        not isinstance(try_to_load_from_cache(MODEL, name), str) for name in weights
    )


PAGE_JS = """() => {
    const addFooterLinks = () => {
        const settings = document.querySelector("footer button.settings");
        if (!settings) return false;
        const footer = settings.closest("footer");
        if (footer.classList.contains("narration-footer")) return true;
        footer.classList.add("narration-footer");
        const links = document.createElement("span");
        links.className = "narration-footer-links";
        links.innerHTML = `
            <a href="https://github.com/ZhouLinli/narration-studio#readme"
               target="_blank" rel="noopener"><span aria-hidden="true">📖</span> User guide</a>
            <a href="https://youtu.be/7LcVNV4ceNU" target="_blank" rel="noopener"
               ><span aria-hidden="true">▶️</span> Watch demo</a>`;
        settings.after(links);
        const support = document.createElement("p");
        support.className = "narration-footer-support";
        support.innerHTML = `Like this tool?
            <a target="_blank" rel="noopener"
               href="https://www.youtube.com/channel/UCKQzmwkrXqSPv4Lmw6D9F1w?sub_confirmation=1"
               >Subscribe to Linli Shares Research</a> to support my work.`;
        footer.append(support);
        return true;
    };
    if (!addFooterLinks()) {
        const observer = new MutationObserver(() => {
            if (addFooterLinks()) observer.disconnect();
        });
        observer.observe(document.body, {childList: true, subtree: true});
    }
    const tick = () => {
        const clock = document.querySelector("#generation-status [data-started]");
        if (!clock) return;
        const seconds = Math.max(0, Math.floor((Date.now() - Number(clock.dataset.started)) / 1000));
        const minutes = Math.floor(seconds / 60);
        const elapsed = minutes ? `${minutes}m ${String(seconds % 60).padStart(2, "0")}s` : `${seconds}s`;
        const label = `Elapsed · ${elapsed}`;
        if (clock.textContent !== label) clock.textContent = label;
    };
    tick();
    window.setInterval(tick, 250);
}"""


def waiting_card(headline, stage, detail, job_started, part=None, total=None):
    part_heading = ""
    if part is not None:
        part_heading = (
            '<div style="font-size:clamp(1.8rem,5vw,2.5rem);line-height:1.15;'
            'font-weight:800;margin:4px 0 14px;color:#064f47;">'
            f'Part {part} / {total}</div>'
        )
    return (
        '<section style="background:#eaf7f5;'
        'color:#143a36;border-left:4px solid #168477;border-radius:10px;padding:16px 18px;">'
        '<div style="display:flex;justify-content:space-between;align-items:baseline;'
        'flex-wrap:wrap;gap:4px 16px;">'
        '<div role="status" aria-live="polite">'
        f'<div style="font-size:.9rem;font-weight:650;color:#24605a;">{stage}</div>'
        f'{part_heading}</div>'
        f'<span data-started="{job_started}" style="font-size:.85rem;color:#416762;'
        'font-variant-numeric:tabular-nums;">Elapsed</span></div>'
        f'<div style="font-size:1.25rem;font-weight:750;margin:5px 0;">{headline}</div>'
        f'<div>{detail}</div>'
        '<div style="margin-top:10px;">You can work in another tab. '
        '<strong>Keep this browser tab and Terminal open.</strong></div></section>'
    )


def status_message(title, detail=""):
    return f"<p role='status'><strong>{title}</strong> {detail}</p>"


def run_generation(script, language, previous_audio, seconds_per_character, request: gr.Request):
    if not script or not script.strip():
        raise gr.Error("Paste the script you want to narrate.")
    if seconds_per_character:
        minutes = max(1, round(len(script) * seconds_per_character / 60))
        headline = f"Come back in about {minutes} min"
        detail = "Estimate based on your last run. Longer scripts take more time."
    else:
        headline = "Check back in a few minutes"
        detail = "Long scripts may need more time. A run on this Mac will help estimate future waits."
    job_started = int(time() * 1000)
    if model_download_needed():
        starting = waiting_card(
            "Allow about 5–15 min for the first download",
            "First-time setup · Downloading voice model",
            "The model is several GB. Slow connections can take longer. "
            "Audio generation starts after the download and model loading.",
            job_started,
        )
    else:
        starting = waiting_card(headline, "Preparing voice model", detail, job_started)
    stopped = active_jobs.setdefault(request.session_hash, Event())
    try:
        yield (
            gr.update(visible=False), gr.update(visible=False),
            gr.update(value="Stop generation", visible=True, interactive=True),
            gr.update(interactive=False), gr.update(interactive=False),
            starting,
            gr.skip(), gr.skip(), gr.skip(),
        )
        started = None
        try:
            generation = generate(script, language, stopped)
            while True:
                try:
                    part, total = next(generation)
                except StopIteration as finished:
                    audio = finished.value
                    break
                if started is None:
                    started = monotonic()
                card = waiting_card(headline, "Generating audio", detail, job_started, part, total)
                yield (gr.skip(),) * 5 + (card,) + (gr.skip(),) * 3
        except Exception:
            yield restore_controls(previous_audio, "Generation failed.", "Check Terminal for details.")
            raise
        if audio is None:
            yield restore_controls(previous_audio, "Generation stopped.")
            return
        yield (
            gr.update(value="Generate another WAV", visible=True, variant="secondary"),
            gr.update(value=audio, visible=True), gr.update(visible=False),
            gr.update(interactive=True), gr.update(interactive=True),
            status_message("Your WAV is ready."), audio, audio,
            (monotonic() - started) / max(1, len(script)),
        )
    finally:
        active_jobs.pop(request.session_hash, None)


def restore_controls(previous_audio, title, detail=""):
    return (
        gr.update(value="Generate another WAV" if previous_audio else "Generate WAV",
                  visible=True, variant="secondary" if previous_audio else "primary"),
        gr.update(visible=bool(previous_audio)), gr.update(visible=False),
        gr.update(interactive=True), gr.update(interactive=True),
        status_message(title, detail or ("Your previous WAV is still available." if previous_audio else "")),
        gr.skip(), gr.skip(), gr.skip(),
    )


def saved_voice_status():
    return "**Voice sample saved.** To replace it, open **Voice sample** and upload a new recording."


def voice_status():
    if all((PROFILE / name).is_file() for name in ("reference.wav", "reference.txt")):
        return saved_voice_status()
    return "**Voice sample needed.** Upload a recording and enter the exact words spoken in it."


PAGE_CSS = """
footer .show-api { display: none !important; }
footer.narration-footer { flex-wrap: wrap; align-items: center; gap: 8px 20px; }
footer.narration-footer > div { display: none; }
.narration-footer-links { display: inline-flex; flex-wrap: wrap; gap: 8px 20px; }
.narration-footer-links a, .narration-footer-support a { color: var(--link-text-color); }
.narration-footer-support {
    flex: 0 0 100%; text-align: center; margin: 0; line-height: 1.5;
}
#studio-intro h1 {
    color: light-dark(#0b655a, #7ce1d0);
    font-size: clamp(2rem, 5vw, 3rem);
    letter-spacing: -.035em;
    line-height: 1.08;
    margin: 0 0 8px;
}
#studio-intro p { margin: 0 0 14px; line-height: 1.5; }
#studio-intro h2 { font-size: .95rem; font-weight: 700; margin: 0 0 5px; }
#studio-intro ul { list-style: disc; padding-inline-start: 1.25rem; line-height: 1.55; }
#studio-intro li::marker { color: light-dark(#0b796a, #7ce1d0); }
#script-editor {
    border: 1px solid light-dark(#418c80, #63b5a6);
    border-radius: 12px;
    background: light-dark(#eef8f5, #142e2b);
    padding: 12px;
}
#script-editor textarea:focus-visible {
    outline: 2px solid light-dark(#16776a, #7ce1d0);
    outline-offset: 2px;
}
#studio-help .help-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 18rem), 1fr));
    gap: 14px;
}
#studio-help .help-card {
    border: 1px solid var(--border-color-primary);
    border-radius: 12px;
    padding: 16px 18px;
}
#studio-help .help-files { background: #ebf7f4; color: #163f36; }
#studio-help .help-recording { background: #f0f2fb; color: #30385e; }
#studio-help h3 { font-size: 1rem; font-weight: 700; margin: 0 0 8px; }
#studio-help ul { list-style: disc; padding-inline-start: 1.2rem; line-height: 1.55; }
#studio-help li + li { margin-top: 6px; }
#studio-help code { display: block; margin-top: 4px; overflow-wrap: anywhere; }
#studio-help .help-links {
    display: flex; flex-wrap: wrap; align-items: baseline;
    gap: 6px 20px; margin-top: 14px; line-height: 1.55;
}
#studio-help a { color: var(--link-text-color); text-underline-offset: 3px; }
"""


with gr.Blocks(title="Narration Studio") as app:
    gr.HTML("""
        <section id="studio-intro">
          <h1>Narration Studio</h1>
          <p>Turn a script into a WAV recording in your own voice using a short voice sample.</p>
          <h2>Steps to use</h2>
          <ul>
            <li><strong>Upload and save your voice sample</strong> (first time only).</li>
            <li><strong>Paste your script</strong> and choose a narration language.</li>
            <li>Click <strong>Generate WAV</strong>, then preview or download your recording.</li>
          </ul>
        </section>
    """)
    status = gr.Markdown(voice_status())
    with gr.Accordion("Voice sample (one-time setup or optional replacement)",
                      open=not all((PROFILE / name).is_file() for name in ("reference.wav", "reference.txt"))):
        sample = gr.File(label="Your audio or video (5–10 seconds recommended)", type="filepath")
        source_text = gr.Textbox(label="Exact words spoken in the sample")
        gr.Button("Save voice sample").click(save_voice, [sample, source_text], status)
    script = gr.Textbox(label="Paste your new script", info="Long text is split automatically.", lines=10,
                        elem_id="script-editor")
    language = gr.Dropdown(["English", "Chinese", "Japanese"], value="English", label="Narration language")
    generation_status = gr.HTML(elem_id="generation-status")
    latest_audio = gr.State()
    seconds_per_character = gr.State()
    with gr.Row():
        download = gr.DownloadButton("Download WAV", variant="primary", visible=False)
        generate_button = gr.Button("Generate WAV", variant="primary")
        stop_button = gr.Button("Stop generation", variant="secondary", size="sm", scale=0, visible=False)
    preview = gr.Audio(label="Preview", interactive=False)
    with gr.Accordion("Help & resources", open=False):
        gr.HTML("""
            <div id="studio-help">
              <div class="help-grid">
                <section class="help-card help-files">
                  <h3>Find your WAV</h3>
                  <ul>
                    <li><strong>Download WAV</strong> saves to your browser’s Downloads folder
                        or your chosen location.</li>
                    <li>To find the automatically saved copy, open Finder → <strong>Go → Go to Folder</strong>
                        and paste <code>~/Library/Application Support/NarrationStudio/exports</code></li>
                  </ul>
                </section>
                <section class="help-card help-recording">
                  <h3>Make another recording</h3>
                  <ul>
                    <li>Replace the script and click <strong>Generate another WAV</strong>.</li>
                  </ul>
                </section>
              </div>
              <div class="help-links">
                <a href="?view=api" target="_blank" rel="noopener"><strong>Use via API</strong></a>
              </div>
            </div>
        """)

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
        server_name="127.0.0.1", inbrowser=True, js=PAGE_JS, css=PAGE_CSS,
        footer_links=["api", "settings"],
        allowed_paths=[str(PROFILE / "exports")],
    )
