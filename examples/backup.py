"""Create a fresh SQLite snapshot, then check it without touching the original."""
import argparse
import sqlite3
from contextlib import closing
from pathlib import Path


def snapshot(source, target):
    source = Path(source).resolve(strict=True)
    target = Path(target).resolve()
    with closing(sqlite3.connect(source.as_uri() + "?mode=ro", uri=True)) as live:
        with target.open("xb"):
            pass
        with closing(sqlite3.connect(target)) as copy:
            live.backup(copy)
            if copy.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
                raise RuntimeError("备份完整性检查失败")
            if copy.execute("PRAGMA foreign_key_check").fetchall():
                raise RuntimeError("存在无效关联")
            return copy.execute("SELECT COUNT(*) FROM bookings").fetchone()[0]


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source")
    parser.add_argument("target")
    args = parser.parse_args()
    print("快照中报名记录数", snapshot(args.source, args.target))
