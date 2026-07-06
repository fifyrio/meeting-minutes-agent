"""步骤4：导出 Word。

以模板 docx 为底稿（保留页面设置、样式、字体），克隆模板段落作为格式原型，
清空正文后按 summary.json 重新填充，排版与模板完全一致。
"""
import copy
import json

from docx import Document
from docx.oxml.ns import qn

import config


def _clone_with_text(proto_p, text):
    """深拷贝模板段落 XML，只保留第一个 run 并替换文字，格式原样保留。"""
    p = copy.deepcopy(proto_p)
    runs = p.findall(qn("w:r"))
    for r in runs[1:]:
        p.remove(r)
    run = runs[0]
    for t in run.findall(qn("w:t")):
        run.remove(t)
    t = run.makeelement(qn("w:t"), {qn("xml:space"): "preserve"})
    t.text = text
    run.append(t)
    return p


def export(summary: dict | None = None, out_path=config.FINAL_DOCX):
    if summary is None:
        summary = json.loads(config.SUMMARY_FILE.read_text(encoding="utf-8"))

    doc = Document(str(config.TEMPLATE_DOCX))
    paras = [p for p in doc.paragraphs if p.text.strip()]
    title_proto = paras[0]._p   # “会议纪要”标题段
    body_proto = paras[1]._p    # 正文段

    body_elem = doc.paragraphs[0]._p.getparent()
    sect_pr = body_elem.find(qn("w:sectPr"))

    # 清空原正文
    for p in list(doc.paragraphs):
        body_elem.remove(p._p)

    def add(proto, text):
        node = _clone_with_text(proto, text)
        if sect_pr is not None:
            sect_pr.addprevious(node)
        else:
            body_elem.append(node)

    meta = summary.get("meta", {})
    add(title_proto, "会议纪要")
    add(body_proto, f"时间：{meta.get('time', '')}")
    add(body_proto, f"会议主题：{meta.get('subject', '')}")
    add(body_proto, f"参会人员：{meta.get('attendees', '')}")

    for section in summary.get("sections", []):
        add(body_proto, section.get("heading", ""))
        for line in section.get("lines", []):
            add(body_proto, line)

    doc.save(str(out_path))
    print(f"[export] 会议纪要已导出 {out_path}")
    return out_path


if __name__ == "__main__":
    export()
