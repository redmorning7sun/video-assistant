# 让 AI 学会看视频

**Teach AI to Watch Videos**

**简体中文** · [English](./README.en.md)

给 AI 一段视频，让它对照画面、原声和字幕，回答具体问题、还原操作步骤，并标出证据出现的时间。

Give your AI a video. It can compare frames, audio, and captions to answer questions, reconstruct a demonstration, and show you where to look in the original.

## 创作者可以直接这样问

| 你在做什么 | 试着这样说 |
| --- | --- |
| 看无声录屏 | 找出设置生效前后发生了什么变化。截图里看不清的点击动作请标为推测。 |
| 学教程 | 把演示拆成我能照做的步骤，逐步标出时间、按钮名称和预期结果。 |
| 校对字幕 | 对照口播和屏幕上的参数表，标出字幕里可能写错的产品名、数字和单位。 |

这是给 Codex 等 AI 助手使用的开源技能。安装后用 `$video-assistant` 调用，附上你的要求和素材即可。支持可访问的 B 站、YouTube 等平台链接，也能处理本地视频、无声录屏、GIF 和音频。

[安装指南](#安装与环境依赖) · [命令示例](#常用命令示例) · [查看 v2.1 候选版的开发进度](https://github.com/redmorning7sun/video-assistant/pull/1)

## v2.1 候选版的六种模式

[试用候选版](https://github.com/redmorning7sun/video-assistant/tree/codex/video-evidence-v2-1)。以下模式参数仅适用于候选分支。下方常规安装步骤安装的是主分支。

```sh
git clone --branch codex/video-evidence-v2-1 --single-branch https://github.com/redmorning7sun/video-assistant.git video-assistant-rc
cd video-assistant-rc
```

| 模式 | 你可以这样问 |
| --- | --- |
| quick | 快速看看这期值不值得看。 |
| watch | 总结这期内容，标注关键时间。 |
| deep | 逐段检查录屏，找画面变化前后的细节。 |
| verify | 对照原话和外部来源，核查这几条消息。 |
| learn | 按板书解释证明，再给我一道练习。 |
| reproduce | 还原操作步骤，列出前提和验收条件。 |

在 Windows 启动器中传 `-Mode deep -Reuse`，或在 Python 入口传 `--mode deep --reuse`。quick 有原生字幕时跳过转写。后四种模式按场景变化最多补取 72 帧。缓存需要显式开启，在线素材最多复用一小时。联网核查和操作执行由具备相应能力与授权的 AI 助手完成。

---

## 它怎样检查视频

| 你关心的问题 | AI 会怎么检查 |
| --- | --- |
| 一句话出现在第几分钟？ | 对齐语音转写、外挂字幕、内嵌字幕和平台字幕。剪过的片段可以通过 `source_offset_seconds` 换算回原片时间。 |
| 字幕里的人名或数字对吗？ | 对低置信度的语音片段重新转写，用 OCR 读取画面上的字幕，把不一致的地方标出来供你复查。 |
| 无声演示里点了哪里？ | 提取九格预览图和分段关键帧，便于回看操作前后的界面。快速闪过的细节仍需局部回看。 |
| 能处理播客和竖屏视频吗？ | 纯音频跳过抽帧，静音录像跳过转写。竖屏视频会根据旋转信息调整字幕采样区域。 |

**查看结果**　先看 `quick.jpg` 和 `transcript.txt`，再用 `manifest.json` 定位字幕、原图和需要复查的段落。若 [关键帧提取工具](https://github.com/ztough926/video-understanding) 不可用，脚本会改用 FFmpeg 均匀抽帧。

**分享前**　日志会遮蔽部分敏感参数，但画面、字幕和转写可能包含私人信息。请先检查输出内容，保留本机的 `.env` 和 `references/interests.md`。

## 选择回答方式

- **默认观看模式**：你让 Agent 看视频、找案例、学习做法、复现操作或确认某一幕时，Agent 按 `SKILL.md` 完成音画核对后**直接输出结论或推进工作**，不生成多余报告。
- **分析模式（按需触发）**：仅当你明确说“分析视频”或指定产出文档时，才按 [references/report-templates.md](references/report-templates.md) 在输出目录生成《速览.md》《知识摘要.md》或《总结.md》。

---

## 项目文件

| 文件 | 用途 |
| --- | --- |
| [SKILL.md](./SKILL.md) · [agents/openai.yaml](./agents/openai.yaml) | 助手使用说明与 Codex 显示名称 |
| [references/](./references/) | 报告模板和个人偏好示例 |
| [scripts/](./scripts/) | 启动、转写、字幕、抽帧、安装与检查工具 |
| [tests/](./tests/) · [LICENSE](./LICENSE) | 离线测试与 MIT 许可证 |

## 安装与环境依赖

**为什么还有 `video-assistant`？** “让 AI 学会看视频”是项目显示名称。仓库地址、调用命令 `$video-assistant`、安装目录和环境变量继续沿用原标识，已有配置无需迁移。旧版发布记录中的“看视频助手”也是这个项目。

### 1. 克隆并同步技能（Windows PowerShell）

```powershell
git clone https://github.com/redmorning7sun/video-assistant.git
cd video-assistant
powershell -ExecutionPolicy Bypass -File .\scripts\sync-skill.ps1
```

`sync-skill.ps1` 会把技能文件同步到 `~\.agents\skills\video-assistant` 并自动为 `~\.codex\skills\video-assistant` 建立目录联接（同时保留或一次性迁移本地的私人 `interests.md`，不会覆写）。

### 2. 基础运行环境

- **必需**：**Python 3.11+**（支持 3.11–3.15）、**FFmpeg / FFprobe**、**Git**；处理在线链接需要 **yt-dlp**。
- **处理含音轨的媒体时必需**：包含 `faster-whisper` 的虚拟环境（默认按序查找 `VIDEO_ASSISTANT_ASR_PYTHON` → `~/.cache/video-assistant/whisperx-venv` → 旧版 `~/.cache/watch/whisperx-venv`）。当前主分支即使找到原生字幕，也会对音轨进行转写。无声视频和 GIF 可跳过这一步。
- **可选（本地硬字幕 OCR）**：包含 `rapidocr_onnxruntime` 的独立虚拟环境（默认按序查找 `VIDEO_ASSISTANT_OCR_PYTHON` → `~/.cache/video-assistant/ocr-venv` → 旧版 `~/.cache/video-brief/ocr-venv`）；缺失时自动跳过硬字幕对照，仅导出静态采样图。

### 3. 向后兼容配置（可选 `.env`）

脚本会按以下顺序自动读取 `.env` 中 `VIDEO_ASSISTANT_*` / `WATCH_*` 开头的安全配置（不覆盖系统已有环境变量）：

1. `$env:VIDEO_ASSISTANT_HOME\.env`
2. `~\.config\video-assistant\.env`
3. `~\.config\watch\.env`（兼容旧版配置与缓存）

常用变量示例：

```dotenv
VIDEO_ASSISTANT_OUT="D:\MyVideos\video-assistant"
VIDEO_ASSISTANT_WHISPER_MODEL="small"
VIDEO_ASSISTANT_PROXY="http://127.0.0.1:7897"
```

---

## 常用命令示例

### 后台启动媒体准备

```powershell
# 在线视频（自动识别语言与字幕位置）
powershell -ExecutionPolicy Bypass -File "$env:USERPROFILE\.agents\skills\video-assistant\scripts\run.ps1" `
  -Source "https://www.bilibili.com/video/BV1xx?p=2" -Start 3:00 -End 8:00

# 需要登录的外链或指定代理
powershell -ExecutionPolicy Bypass -File "$env:USERPROFILE\.agents\skills\video-assistant\scripts\run.ps1" `
  -Source "<需要登录的视频链接>" -CookiesFromBrowser edge -Proxy "http://127.0.0.1:7897"

# 本地任意视频 / 竖屏短视频 / 静音录屏 / 纯音频播客
powershell -ExecutionPolicy Bypass -File "$env:USERPROFILE\.agents\skills\video-assistant\scripts\run.ps1" `
  -Source "D:\Media\竖屏演示.mp4" -SubtitleRegion auto
```

### 事后精准复核

```powershell
# 使用领域术语表局部重转可疑段落（只解码目标时间窗）
python scripts\prepare.py recheck "<out_dir>" --terms "WhisperModel,RapidOCR" --segs 3,7

# 按视频内时间点补截清晰字幕条
python scripts\prepare.py strips "<out_dir>" --times "0:41,2:10,3:55"
```

### 运行离线自检与单元测试

```powershell
python scripts\verify.py
```
