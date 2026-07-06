---
name: meeting-minutes-agent
description: >
  Turn a meeting audio/video recording into a formatted Word 会议纪要 (meeting
  minutes) that matches a reference .docx template. Pipeline: ffmpeg audio
  extraction → Aliyun OSS upload → Tongyi Tingwu offline transcription with
  speaker diarization → DeepSeek structured summarization → python-docx export
  that reuses the template's exact layout. Use when a user wants to convert a
  recorded meeting into a polished, template-conformant minutes document, or
  asks about speech-to-text + LLM summarization + docx generation workflows.
---

# Meeting Minutes Agent (会议纪要智能体)

Converts a meeting recording into a formatted Word 会议纪要 that matches a
reference template — layout, fonts, numbering, and section structure preserved.

## Pipeline

```
input video/audio
   │  ffmpeg  (-vn -acodec libmp3lame -ar 16000 -ac 1)
   ▼
audio.mp3
   │  upload → Aliyun OSS, sign 24h GET url
   ▼
signed url
   │  Tongyi Tingwu offline task (diarization_enabled, speaker_count=0=auto)
   │  poll every 15s until COMPLETED
   ▼
transcript.txt   ("发言人N：……" per paragraph)
   │  DeepSeek chat, response_format=json_object, temperature=0.3
   │  system prompt injects the template's style_guide
   ▼
summary.json     (meta + sections[])
   │  python-docx: clone template paragraph XML as format prototype,
   │  clear body, refill from summary.json
   ▼
会议纪要.docx
```

Every stage writes to `output/` and **skips if the artifact already exists** —
resumable. Force full rerun with `python scripts/main.py --fresh`.

## Files

| File | Role |
|------|------|
| `scripts/config.py` | Central config. All secrets/paths from `.env`, never hardcoded. |
| `scripts/template_analyzer.py` | Step 1. Reverse-engineer template docx → `template_spec.json` (layout + skeleton + style_guide). |
| `scripts/transcriber.py` | Step 2. ffmpeg → OSS → Tingwu transcribe → `transcript.txt`. |
| `scripts/summarizer.py` | Step 3. DeepSeek structured summary → `summary.json`. |
| `scripts/doc_exporter.py` | Step 4. Fill template clone → `会议纪要.docx`. |
| `scripts/main.py` | Orchestrator (`--fresh` to rebuild all). |

## Setup

1. `cp .env.example .env`, fill in keys (see below).
2. Put a reference minutes file at `samples/template.docx` (or point `TEMPLATE_DOCX` elsewhere).
3. Put the recording at `input/1.mp4` (or set `INPUT_VIDEO`).
4. `pip install -r scripts/requirements.txt` — needs `ffmpeg` on PATH too.
5. `python scripts/main.py`  (or double-click `run.command` on macOS — auto-creates venv).

## Required credentials (.env)

- `DEEPSEEK_API_KEY` — DeepSeek (OpenAI-compatible).
- `ALIBABA_CLOUD_ACCESS_KEY_ID` / `_SECRET` — shared AK for Tingwu + OSS (needs both perms).
- `TINGWU_APP_KEY`, `TINGWU_REGION` (default `cn-beijing`).
- `OSS_ENDPOINT`, `OSS_BUCKET_NAME`, `OSS_UPLOAD_PREFIX`.

**Never commit `.env`.** `.gitignore` excludes it, `output/`, `input/`, and `.venv/`.

## Key design notes

- **Template fidelity**: `doc_exporter._clone_with_text` deep-copies a template
  paragraph's XML, keeps run 0, swaps only the text — so every output paragraph
  inherits the template's font/size/alignment. Title + body use separate prototypes.
- **Style transfer**: `style_guide` text from the template drives the LLM's
  numbering scheme (`1、` / `（1）` / `①`) and 公文纪要 tone. Output sections are
  fixed: 会议内容 → 会议结论 → 下一步行动 (责任人 tagged).
- **Diarization**: `speaker_count=0` = auto-detect. Paragraphs emitted as
  `发言人N：text`. If Tingwu changes its result JSON shape, adjust
  `parse_transcription`; raw response is saved to `output/tingwu_raw.json` for debugging.

## Adapting

- Different doc type (interview notes, lecture summary): swap `samples/template.docx`
  and rewrite `OUTPUT_SCHEMA` + system prompt in `summarizer.py`.
- Different transcription vendor: replace `transcriber.py` only; keep the
  `发言人N：text` output contract.
