from __future__ import annotations

import argparse
from pathlib import Path

from pipeline import run_pipeline


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Video Knowledge Pipeline: B站/微信视频号 -> 原稿提取 -> 联网纠错 -> 多维知识生成"
    )
    parser.add_argument("url", help="B站或微信视频号视频链接")
    parser.add_argument("-o", "--output", type=Path, default=None, help="输出目录（默认在 ./output/<任务名>）")
    args = parser.parse_args()

    artifacts = run_pipeline(args.url, output_dir=args.output)
    print(f"处理完成，共生成 {len(artifacts)} 份产物：")
    for item in artifacts:
        print(f"  - [{item.skill_name}] {item.filename}")


if __name__ == "__main__":
    main()
