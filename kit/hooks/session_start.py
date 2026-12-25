#!/usr/bin/env python3
"""SessionStart: where the work stands, in a few lines: the branch, what is not committed, the page that names the next
step, whether the conversation grew so long that a handoff is due, the order of a task, who merges when that is a teammate, a limit on agents when one is set, the parts `dev` can build and test, a disk that is nearly full, jobs in the shared queue, and copies of the setup
that differ. First it keeps the kit's fixed addresses, `~/.claude/kit` and `~/.claude/bin/<command>`, for scripts, for a
terminal and for rules that name a file. Never blocks.

  session_start.py --links      only the addresses
"""
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import agent_limit
import long_session
import merge_rule

KIT = Path(__file__).resolve().parent.parent
HOME = Path.home() / ".claude"
BIN = HOME / "bin"
PAGES = [".handoff/*/START.md", "HANDOFF.md", "NEXT.md", ".claude/graph/*/NEXT.md", ".claude/worktrees/*.evidence/graph/handoff/START.md"]

ORDER = ("The shared setup holds here, whether the person names it or not: ~/.claude/CLAUDE.md and this project's own rules. The order of a task: design first "
         "when people see it; all of it built with its tests; one /code-review high; its fixes in one batch; the latest base branch; the full tests "
         "once; one hand test; the pull request. No step is skipped and none is done twice. A small change takes a lighter path: `~/.claude/bin/dev size` "
         "reads the diff and names its steps.")

def out(*args, cwd=None, seconds=4):
    try:
        r = subprocess.run(args, cwd=cwd, capture_output=True, text=True, timeout=seconds)
        return r.stdout.strip() if r.returncode == 0 else ""
    except (OSError, subprocess.TimeoutExpired):
        return ""

def links():
    """A real file or folder at an address is somebody's own and stays. A link moves only when it leads nowhere, or into the
    folder where Claude Code keeps downloaded plugins, one folder per version."""
    BIN.mkdir(parents=True, exist_ok=True)
    at = HOME / "kit"
    if at.is_symlink() and at.resolve() != KIT and (not at.exists() or "/plugins/cache/" in os.readlink(at)):
        at.unlink()
    if not os.path.lexists(at):
        at.symlink_to(KIT)
    if not (at / ".claude-plugin" / "plugin.json").exists():
        return
    for tool in (at / "bin").iterdir():
        if tool.is_file() and not os.path.lexists(BIN / tool.name):
            (BIN / tool.name).symlink_to(Path("..") / "kit" / "bin" / tool.name)

def main():
    data = json.load(sys.stdin)
    try:
        links()
        agent_limit.tidy()
    except OSError:  # two sessions at once, or a folder it may not write
        pass
    lines = [long] if (long := long_session.line(data)) else []
    root = out("git", "rev-parse", "--show-toplevel", cwd=data.get("cwd") or ".")
    if root:
        lines.append(ORDER)
        changed = len(out("git", "status", "--porcelain", cwd=root).splitlines())
        behind = out("git", "rev-list", "--left-right", "--count", "@{u}...HEAD", cwd=root).split()
        apart = f", {behind[1]} ahead and {behind[0]} behind its remote" if len(behind) == 2 and behind != ["0", "0"] else ""
        lines.append(f"{Path(root).name}: on {out('git', 'branch', '--show-current', cwd=root) or 'no branch'}, {changed} files not committed{apart}")
        main = Path(out("git", "rev-parse", "--path-format=absolute", "--git-common-dir", cwd=root)).parent
        pages = [p for r in {root, str(main)} for g in PAGES for p in glob.glob(os.path.join(r, g)) if time.time() - os.path.getmtime(p) < 14 * 86400]
        for p in sorted(pages, key=os.path.getmtime, reverse=True)[:2]:
            lines.append(f"Where the work stands: {os.path.relpath(p, root) if p.startswith(root + os.sep) else p} ({time.strftime('%d %b %H:%M', time.localtime(os.path.getmtime(p)))})")
        if merge_rule.waits(root):
            lines.append("Pull requests here wait for a teammate's approval (.claude/kit.json): open one, ask for the review, and do not merge before it")
    most, who = agent_limit.limit(None, data.get("cwd") or ".")
    if most != "all":
        lines.append(f"At most {most} agents at a time here ({who}); `~/.claude/bin/agents <number>` or `agents all` changes it for this session, on the owner's word")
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

if sys.argv[1:] == ["--links"]:
    links()
    sys.exit(0)
try:
    main()
except Exception:  # a session never fails to start because of this
    pass
