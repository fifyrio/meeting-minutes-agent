# 会议纪要智能体 (Meeting Minutes Agent)

把一段会议**录音/录像**自动变成一份格式规范的 Word **会议纪要**——版式、字体、编号、章节结构与参考模板保持一致。

---

## 它解决什么问题

开会录了音，还要有人手动听录、整理、套格式写纪要——耗时且容易出错。

本智能体把整个流程自动化：**丢进一个视频，产出一份可直接发的 `会议纪要.docx`**。

## 工作流程

```
输入视频/音频 (input/1.mp4)
   │  ffmpeg 抽音轨  (-vn -acodec libmp3lame -ar 16000 -ac 1)
   ▼
audio.mp3
   │  上传阿里云 OSS，签发 24 小时 GET 链接
   ▼
签名 URL
   │  通义听悟 离线转写任务（开启说话人分离，speaker_count=0 自动识别）
   │  每 15 秒轮询直到 COMPLETED
   ▼
transcript.txt   （每段 "发言人N：……"）
   │  DeepSeek 对话，response_format=json_object，temperature=0.3
   │  system prompt 注入模板的 style_guide
   ▼
summary.json     （meta + sections[]）
   │  python-docx：克隆模板段落 XML 作格式原型，
   │  清空正文，按 summary.json 回填
   ▼
会议纪要.docx
```

**每一步都写入 `output/`，产物已存在则跳过**——可断点续跑。强制全量重跑：`python scripts/main.py --fresh`。

## 四大处理阶段

| 阶段 | 脚本 | 作用 |
|------|------|------|
| 1. 模板分析 | `scripts/template_analyzer.py` | 逆向解析模板 docx → `template_spec.json`（版式 + 骨架 + style_guide） |
| 2. 转写 | `scripts/transcriber.py` | ffmpeg → OSS → 听悟转写 → `transcript.txt` |
| 3. 摘要 | `scripts/summarizer.py` | DeepSeek 结构化摘要 → `summary.json` |
| 4. 导出 | `scripts/doc_exporter.py` | 填充模板克隆 → `会议纪要.docx` |
| 编排 | `scripts/main.py` | 串联全流程（`--fresh` 全量重建） |
| 配置 | `scripts/config.py` | 集中配置，密钥/路径全走 `.env`，绝不硬编码 |

## 快速开始

1. `cp .env.example .env`，填入密钥（见下）。
2. 参考纪要模板放到 `samples/template.docx`（或改 `TEMPLATE_DOCX` 指向别处）。
3. 录像放到 `input/1.mp4`（或设 `INPUT_VIDEO`）。
4. `pip install -r scripts/requirements.txt`——同时需 PATH 上有 `ffmpeg`。
5. `python scripts/main.py`（macOS 可直接双击 `run.command`，自动建 venv）。

## 所需凭证 (.env)

- `DEEPSEEK_API_KEY` — DeepSeek（OpenAI 兼容接口）。
- `ALIBABA_CLOUD_ACCESS_KEY_ID` / `_SECRET` — 听悟 + OSS 共用 AK（需两者权限）。
- `TINGWU_APP_KEY`、`TINGWU_REGION`（默认 `cn-beijing`）。
- `OSS_ENDPOINT`、`OSS_BUCKET_NAME`、`OSS_UPLOAD_PREFIX`。

> **切勿提交 `.env`。** `.gitignore` 已排除 `.env`、`output/`、`input/`、`.venv/`、以及 `samples/*.docx`（含真实 PII 的样例）。

## 关键设计

- **模板保真**：`doc_exporter._clone_with_text` 深拷贝模板段落 XML，保留 run 0、只换文字——每个输出段落都继承模板的字体/字号/对齐。标题与正文用各自的原型段落。
- **风格迁移**：模板里的 `style_guide` 文本驱动 LLM 的编号方案（`1、` / `（1）` / `①`）与公文纪要语气。输出章节固定：**会议内容 → 会议结论 → 下一步行动**（行动标注责任人）。
- **说话人分离**：`speaker_count=0` = 自动检测，段落输出为 `发言人N：text`。若听悟返回 JSON 结构变化，改 `parse_transcription`；原始响应存 `output/tingwu_raw.json` 便于调试。

## 迁移到其它文档类型

- **换文档类型**（访谈纪要、讲座总结）：替换 `samples/template.docx`，重写 `summarizer.py` 里的 `OUTPUT_SCHEMA` 与 system prompt。
- **换转写厂商**：只改 `transcriber.py`，保持 `发言人N：text` 输出契约不变。
