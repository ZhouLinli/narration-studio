# 旁白工作台

在 Apple Silicon Mac 上，保存一次自己的声音样本。之后贴新稿，选英语、普通话或日语，就能试听并导出 WAV。

## 安装和启动

安装 uv 和 FFmpeg。如果你使用 Homebrew：

```bash
brew install uv ffmpeg
```

在终端进入项目目录，运行：

```bash
bash StartNarrationStudio.command
```

首次启动需要联网下载运行环境和依赖，首次生成还会下载模型。使用时保持终端运行，结束时按 Control+C。

## 生成旁白

1. 选一段只有自己说话的干净录音。建议 5–10 秒，也可以用带干净人声的原视频。
2. 填写样本里实际说过的话，点击「保存声音样本」。
3. 在主输入框贴要念的新稿。长稿用空行分段，每段最多 600 字符。
4. 选择语言，点击「生成 WAV」。试听后下载，导入 iMovie，拖到画面下方。
5. 下次直接启动、贴新稿即可。录音样本和导出文件保存在 `~/Library/Application Support/NarrationStudio`。

程序在本机运行，无需订阅 ChatGPT 或 HeyGen。仓库没有附带任何人的录音。建议先用短稿确认三种语言的发音，再生成整篇。

[English README](README.md)
