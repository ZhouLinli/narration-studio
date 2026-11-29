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
from uuid import uuid4

os.environ["GRADIO_ANALYTICS_ENABLED"] = "False"

import gradio as gr
import numpy as np
import soundfile as sf

PROFILE = Path.home() / "Library" / "Application Support" / "NarrationStudio"
MODEL = "mlx-community/Qwen3-TTS-12Hz-1.7B-Base-8bit"


def save_voice(source, reference_text):
    if not source or not reference_text.strip():
        raise gr.Error("请选择本人录音或视频，并填写这段样本实际说的话。")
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
            raise gr.Error("无法提取音频，请确认文件有可播放的音轨且已安装 ffmpeg。") from error
        duration = sf.info(wav).duration
        if not 3 <= duration <= 30:
            raise gr.Error("请选取 3–30 秒的样本，建议先试 5–10 秒。")
        wav.replace(PROFILE / "reference.wav")
    (PROFILE / "reference.txt").write_text(reference_text.strip(), encoding="utf-8")
    return "已保存声音样本。以后直接贴新稿即可。"


@lru_cache(maxsize=1)
def load_voice_model():
    from mlx_audio.tts.utils import load_model

    return load_model(MODEL)


def generate(script, language, progress=gr.Progress()):
    reference_audio = PROFILE / "reference.wav"
    reference_text = PROFILE / "reference.txt"
    if not reference_audio.exists() or not reference_text.exists():
        raise gr.Error("请先保存声音样本。")
    paragraphs = [part.strip() for part in re.split(r"\n\s*\n", script) if part.strip()]
    if not paragraphs:
        raise gr.Error("请粘贴要朗读的新稿。")
    if any(len(part) > 600 for part in paragraphs):
        raise gr.Error("请用空行把长稿分段，每段最多 600 字符。")
    progress(0, desc="加载模型，首次运行需要下载")
    model = load_voice_model()
    transcript = reference_text.read_text(encoding="utf-8")
    parts = []
    for index, paragraph in enumerate(paragraphs):
        progress(index / len(paragraphs), desc=f"朗读第 {index + 1} 段")
        for result in model.generate(
            text=paragraph, lang_code=language.lower(),
            ref_audio=str(reference_audio), ref_text=transcript,
        ):
            rate = result.sample_rate
            if parts:
                parts.append(np.zeros(int(rate * 0.25), dtype=np.float32))
            parts.append(np.asarray(result.audio, dtype=np.float32).reshape(-1))
    if not parts:
        raise gr.Error("模型没有返回音频，请先试一句短稿。")
    destination = PROFILE / "exports"
    destination.mkdir(exist_ok=True)
    output = destination / f"{language.lower()}-{uuid4().hex[:10]}.wav"
    sf.write(output, np.concatenate(parts), rate)
    return str(output), str(output)


with gr.Blocks(title="旁白工作台") as app:
    gr.Markdown("# 旁白工作台")
    with gr.Accordion("首次设置或更换声音样本", open=not (PROFILE / "reference.txt").exists()):
        sample = gr.File(label="本人录音或视频（建议 5–10 秒）", type="filepath")
        source_text = gr.Textbox(label="这段录音实际说的话")
        status = gr.Textbox(label="状态", interactive=False)
        gr.Button("保存声音样本").click(save_voice, [sample, source_text], status)
    script = gr.Textbox(label="粘贴要念的新稿，段落之间留空行", lines=10)
    language = gr.Dropdown(["English", "Chinese", "Japanese"], value="English", label="朗读语言")
    preview = gr.Audio(label="试听", interactive=False)
    download = gr.File(label="下载 WAV", interactive=False)
    gr.Button("生成 WAV", variant="primary").click(generate, [script, language], [preview, download])

if __name__ == "__main__":
    app.queue(default_concurrency_limit=1).launch(
        server_name="127.0.0.1", inbrowser=True,
        allowed_paths=[str(PROFILE / "exports")],
    )
