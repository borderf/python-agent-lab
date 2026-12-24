"""为 docs/ 下的 AI 精讲、实践与原课页面刷新顶部「本站导学」容器（幂等）。"""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from learning_overlays import apply_all, iter_targets  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="只检查是否有页面需要更新，不写入")
    args = parser.parse_args()
    targets = iter_targets()
    changed = apply_all(write=not args.check)
    if args.check:
        if changed:
            print(f"有 {len(changed)}/{len(targets)} 篇页面的导学层需要更新：")
            for rel in changed:
                print(" -", rel)
            raise SystemExit(1)
        print(f"全部 {len(targets)} 篇页面的导学层均为最新")
    else:
        print(f"已刷新 {changed}/{len(targets)} 篇页面的导学层（其余已是最新）")


if __name__ == "__main__":
    main()
