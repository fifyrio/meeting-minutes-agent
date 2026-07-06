"""会议纪要智能体 — 编排入口。

用法：
    python scripts/main.py            # 全流程
    python scripts/main.py --fresh    # 忽略中间产物，全部重跑

各阶段产物落盘（output/），默认存在即跳过，支持断点续跑。
"""
import argparse

import config
import doc_exporter
import summarizer
import template_analyzer
import transcriber


def main():
    parser = argparse.ArgumentParser(description="会议纪要智能体")
    parser.add_argument("--fresh", action="store_true", help="删除中间产物，全部重跑")
    args = parser.parse_args()

    if args.fresh:
        for f in (config.TEMPLATE_SPEC, config.AUDIO_FILE,
                  config.TRANSCRIPT_FILE, config.SUMMARY_FILE):
            f.unlink(missing_ok=True)

    print("=== 1/4 模板逆向分析 ===")
    template_analyzer.analyze()

    print("=== 2/4 音视频转写（通义听悟） ===")
    transcript = transcriber.transcribe()

    print("=== 3/4 DeepSeek 总结 ===")
    summary = summarizer.summarize(transcript)

    print("=== 4/4 导出 Word ===")
    out = doc_exporter.export(summary)
    print(f"\n完成：{out}")


if __name__ == "__main__":
    main()
