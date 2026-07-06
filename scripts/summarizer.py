"""步骤3：DeepSeek 总结。

按模板风格描述（template_spec.json 的 style_guide）对转写文本做结构化总结，
输出 output/summary.json，结构与导出模块约定一致。
"""
import json

from openai import OpenAI

import config

OUTPUT_SCHEMA = """{
  "meta": {
    "time": "会议时间，如 2026年04月19日 9:00（转写中无法确定则写 待定）",
    "subject": "会议主题，一句话",
    "attendees": "参会人员，用顿号分隔；无法识别姓名时用 发言人1、发言人2"
  },
  "sections": [
    {
      "heading": "会议内容：",
      "lines": ["1、……", "（1）……", "①……"]
    },
    {
      "heading": "会议结论：",
      "lines": ["（1）……", "（2）……"]
    },
    {
      "heading": "下一步行动",
      "lines": ["1、……（责任人）", "2、……（责任人）"]
    }
  ]
}"""


def summarize(transcript: str | None = None) -> dict:
    if config.SUMMARY_FILE.exists():
        print(f"[summarize] 已存在 {config.SUMMARY_FILE}，跳过总结")
        return json.loads(config.SUMMARY_FILE.read_text(encoding="utf-8"))

    if transcript is None:
        transcript = config.TRANSCRIPT_FILE.read_text(encoding="utf-8")
    spec = json.loads(config.TEMPLATE_SPEC.read_text(encoding="utf-8"))

    ds = config.deepseek_config()
    client = OpenAI(api_key=ds["api_key"], base_url=ds["base_url"])

    system = (
        "你是专业的会议纪要撰写员。请严格按照以下模板风格，把带发言人标识的会议转写文本"
        "整理为会议纪要。\n\n【模板风格】\n" + spec["style_guide"] +
        "\n\n【输出要求】只输出 JSON（不要 markdown 代码块），结构如下：\n" + OUTPUT_SCHEMA +
        "\n\nsections 必须依次包含“会议内容：”“会议结论：”“下一步行动”三节；"
        "会议内容按主题分点、层级编号；下一步行动每条尽量标注责任人。"
        "忠于原文，不要编造转写中不存在的信息。"
    )
    print(f"[summarize] 调用 DeepSeek ({ds['model']}) …")
    resp = client.chat.completions.create(
        model=ds["model"],
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": "会议转写文本如下：\n\n" + transcript},
        ],
        response_format={"type": "json_object"},
        temperature=0.3,
    )
    summary = json.loads(resp.choices[0].message.content)
    config.SUMMARY_FILE.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"[summarize] 总结已写入 {config.SUMMARY_FILE}")
    return summary


if __name__ == "__main__":
    summarize()
