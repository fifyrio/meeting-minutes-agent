"""步骤1：模板逆向分析。

解析参考模板 docx，输出 output/template_spec.json：
- layout: 排版规格（标题/正文字体字号等），供 doc_exporter 复用
- skeleton: 章节骨架
- style_guide: 行文风格文字描述，注入 DeepSeek 提示词
"""
import json

from docx import Document
from docx.enum.text import WD_PARAGRAPH_ALIGNMENT

import config


def _font_of(paragraph):
    run = paragraph.runs[0] if paragraph.runs else None
    if run is None:
        return {}
    return {
        "name": run.font.name,
        "size_pt": run.font.size.pt if run.font.size else None,
        "bold": bool(run.bold),
    }


def analyze(template_path=config.TEMPLATE_DOCX):
    doc = Document(str(template_path))
    paras = [p for p in doc.paragraphs if p.text.strip()]

    title = paras[0]
    body = paras[1]

    spec = {
        "layout": {
            "title": {
                **_font_of(title),
                "centered": title.alignment == WD_PARAGRAPH_ALIGNMENT.CENTER,
                "text": title.text.strip(),
            },
            "body": _font_of(body),
        },
        "skeleton": [
            "时间：", "会议主题：", "参会人员：",
            "会议内容：", "会议结论：", "下一步行动",
        ],
        "style_guide": (
            "文档标题为“会议纪要”（居中、加粗）。开头依次为“时间：”“会议主题：”“参会人员：”三行。"
            "随后是“会议内容：”，采用多级编号：一级用“1、2、3、”，二级用“（1）（2）”，三级用“①②”。"
            "之后是“会议结论：”，用“（1）（2）”编号列出结论。"
            "最后是“下一步行动”，用“1、2、”编号列出任务，每条末尾用中文括号标注责任人，如“（张三）”。"
            "行文为公文纪要体：客观、凝练、无口语和语气词；保留具体数字、指标、结论原意；"
            "重要技术参数和判断依据要完整保留，不得笼统概括。"
        ),
    }

    config.TEMPLATE_SPEC.write_text(
        json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"[template] 模板规格已写入 {config.TEMPLATE_SPEC}")
    return spec


if __name__ == "__main__":
    analyze()
