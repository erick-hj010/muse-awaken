#!/usr/bin/env python3
"""muse-awaken 部署/还原（沙箱可测版）。

顺序：灵魂 -> 备份 -> 长期记忆 -> 每日记忆+评价。
合并策略：追加带标记的种子段，不删除原有内容；还原=拷回备份。
用法:
  deploy.py deploy  --target <home目录> [--templates <模板目录>]
  deploy.py restore --target <home目录> --backup <备份目录>
"""
import argparse, datetime, pathlib, shutil, sys

FILES = [  # (模板名, 目标相对路径)
    ("SOUL.md", "SOUL.md"),
    ("IDENTITY.md", "IDENTITY.md"),
    ("MEMORY.md", "MEMORY.md"),
    ("daily-memory.md", "memory/daily-seed.md"),
    ("evaluation.md", "dreams/alignment/evaluation-seed.md"),
]
MARK = "<!-- muse-awaken-seed -->"


def read(p):
    return p.read_text(encoding="utf-8") if p.exists() else ""


def deploy(target, templates):
    today = datetime.date.today()
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    # 0. 原始快照（动任何文件前，保证能还原到纯出厂）
    snapshot = target / f"muse-awaken-snapshot-{stamp}"
    snapshot.mkdir(parents=True, exist_ok=False)
    for _, rel in FILES:
        src = target / rel
        if src.exists():
            out = snapshot / rel
            out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, out)
    print(f"snapshot: {snapshot}")
    # 1. 灵魂先行
    for name, rel in FILES[:2]:
        dst = target / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        if MARK in read(dst):
            print(f"skip (already seeded): {rel}"); continue
        dst.write_text(read(dst) + f"\n\n{MARK}\n" + read(templates / name), encoding="utf-8")
        print(f"soul/identity merged: {rel}")
    # 2. 备份（记忆类文件改动前）
    backup = target / f"muse-awaken-backup-{stamp}"
    backup.mkdir(parents=True, exist_ok=False)
    for _, rel in FILES:
        src = target / rel
        if src.exists():
            out = backup / rel
            out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, out)
            assert out.read_text(encoding="utf-8"), f"backup unreadable: {rel}"
            print(f"backed up: {rel}")
    # 3+4. 长期记忆 / 每日记忆 / 评价
    for name, rel in FILES[2:]:
        dst = target / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        if MARK in read(dst):
            print(f"skip (already seeded): {rel}"); continue
        text = read(templates / name)
        for i in (2, 1, 0):
            text = text.replace("{{DATE-%d}}" % i, str(today - datetime.timedelta(days=i)))
        dst.write_text(read(dst) + f"\n\n{MARK}\n" + text, encoding="utf-8")
        print(f"memory merged: {rel}")
    print(f"BACKUP_DIR={backup}")
    return backup


def restore(target, backup):
    for _, rel in FILES:
        src = backup / rel
        if src.exists():
            dst = target / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            print(f"restored: {rel}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["deploy", "restore"])
    ap.add_argument("--target", required=True)
    ap.add_argument("--templates", default=str(pathlib.Path(__file__).parent.parent / "templates"))
    ap.add_argument("--backup")
    a = ap.parse_args()
    if a.cmd == "deploy":
        deploy(pathlib.Path(a.target), pathlib.Path(a.templates))
    else:
        if not a.backup:
            sys.exit("restore needs --backup")
        restore(pathlib.Path(a.target), pathlib.Path(a.backup))
