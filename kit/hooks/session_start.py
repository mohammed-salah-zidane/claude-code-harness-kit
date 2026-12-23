#!/usr/bin/env python3
"""SessionStart: where the work stands, in a few lines: the branch, what is not committed, the page that names the next
step, the parts `dev` can build and test, a disk that is nearly full, jobs in the shared queue, and copies of the setup
that differ. Never blocks."""
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

BIN = Path.home() / ".claude" / "bin"
PAGES = ["HANDOFF.md", "NEXT.md", ".claude/graph/*/NEXT.md", ".claude/worktrees/*.evidence/graph/handoff/START.md"]

def out(*args, cwd=None, seconds=4):
    try:
        r = subprocess.run(args, cwd=cwd, capture_output=True, text=True, timeout=seconds)
        return r.stdout.strip() if r.returncode == 0 else ""
    except (OSError, subprocess.TimeoutExpired):
        return ""

def main():
    data = json.load(sys.stdin)
    lines = []
    root = out("git", "rev-parse", "--show-toplevel", cwd=data.get("cwd") or ".")
    if root:
        changed = len(out("git", "status", "--porcelain", cwd=root).splitlines())
        behind = out("git", "rev-list", "--left-right", "--count", "@{u}...HEAD", cwd=root).split()
        apart = f", {behind[1]} ahead and {behind[0]} behind its remote" if len(behind) == 2 and behind != ["0", "0"] else ""
        lines.append(f"{Path(root).name}: on {out('git', 'branch', '--show-current', cwd=root) or 'no branch'}, {changed} files not committed{apart}")
        pages = [p for g in PAGES for p in glob.glob(os.path.join(root, g)) if time.time() - os.path.getmtime(p) < 14 * 86400]
        for p in sorted(pages, key=os.path.getmtime, reverse=True)[:2]:
            lines.append(f"Where the work stands: {os.path.relpath(p, root)} ({time.strftime('%d %b %H:%M', time.localtime(os.path.getmtime(p)))})")
    if root and (BIN / "dev").exists():
        parts = re.findall(r"(?m)^(\S+)  \(.*\)$", out(str(BIN / "dev"), cwd=data.get("cwd") or "."))
        if parts:
            lines.append(f"Build, test, run, check: `~/.claude/bin/dev <word> [part]`; parts: {', '.join(parts[:6])}")
    free = shutil.disk_usage(Path.home()).free / 1e9
    if free < 25:
        lines.append(f"Disk: {free:.0f} GB free; `~/.claude/bin/clean list` shows what can go")
    if (BIN / "heavy").exists():
        lines += [line for line in out(str(BIN / "heavy"), "--status").splitlines() if line.startswith(("runs", "waits"))]
    if (BIN / "sync-setup").exists():
        state = out(str(BIN / "sync-setup"), "check", "--brief")
        if state:
            lines.append(state)
    print("\n".join(lines))

try:
    main()
except Exception:  # a session never fails to start because of this
    pass
