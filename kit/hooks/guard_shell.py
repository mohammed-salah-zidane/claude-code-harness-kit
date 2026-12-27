#!/usr/bin/env python3
"""PreToolUse on Bash and Monitor: the rules of guard_common.py, and the rules of this machine.

- No push to main in a repository that has a develop branch: a release does that through its own command.
- A repository with scripts/gate.py opens and merges its pull requests through it.
- A project that waits for a teammate's review (merge_rule.py) merges nothing before it, and pushes nothing past it.
- A pull request with code opens and merges only after a /code-review of it (review_rule.py).
- Heavy jobs wait their turn in ~/.claude/bin/heavy.
- Simulators and emulators are created and removed through ~/.claude/bin/device.
- A script that starts the Chrome app is refused.
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from guard_common import RULES, SEG, broken, relaxed
import merge_rule
import review_rule

data = json.load(sys.stdin)
raw = (data.get("tool_input") or {}).get("command") or ""
cwd = data.get("cwd") or os.getcwd()
BIN = Path.home() / ".claude" / "bin"
START = r"(?m)(?:^|[;&|(]\s*|\b(?:then|do|else)\s+)"
PREFIX = r"(?:(?:\w+=(?:'[^']*'|\"[^\"]*\"|\S*)|env|nohup|time|exec|nice(?:\s+-n\s*\d+)?|timeout\s+\S+)\s+)*"

def refuse(reason):
    print(f"Refused: {reason}. If it is really needed, ask the person.", file=sys.stderr)
    sys.exit(2)

def folder(segment):
    """The folder a git or gh command acts in: its own -C, the last cd before it, or the session's folder."""
    named = re.search(r"\bgit\s+-C\s+(\"[^\"]+\"|'[^']+'|\S+)", segment)
    before = cmd[: cmd.find(segment)] if segment in cmd else ""
    moved = re.findall(START + r"cd\s+(\"[^\"]+\"|'[^']+'|[^\s;&|)]+)", before)
    path = (named[1] if named else moved[-1] if moved else cwd).strip("'\"")
    return Path(os.path.normpath(os.path.join(cwd, os.path.expandvars(os.path.expanduser(path)))))

def git(where, *args):
    r = subprocess.run(["git", "-C", str(where), *args], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else ""

cmd = relaxed(raw)
if reason := broken(cmd, RULES):
    refuse(reason)

for m in re.finditer(START + PREFIX + rf"(git\b{SEG}\bpush\b{SEG})", cmd):
    words = [w.strip("'\"") for w in re.split(r"\bpush\b", m[1], maxsplit=1)[1].split() if not w.startswith("-")]
    targets = {w.split(":")[-1].removeprefix("refs/heads/") for w in words[1:]}
    where = folder(m[1])
    if not targets or targets == {"HEAD"}:
        targets = {git(where, "branch", "--show-current")}
    if targets & {"main", "master"} and git(where, "rev-parse", "-q", "--verify", "refs/remotes/origin/develop"):
        refuse(f"main moves only with a release here, through the project's own release command, or `{BIN}/release-main` where the project allows it")
    if targets & {*merge_rule.BASES, git(where, "rev-parse", "--abbrev-ref", "origin/HEAD").removeprefix("origin/")} and merge_rule.waits(where):
        refuse("changes reach this branch through a pull request that a teammate approved; push your own branch and open one")

if reason := merge_rule.refused(cmd, START + PREFIX, SEG, folder):
    refuse(reason)

if re.search(START + PREFIX + r"gh\s+pr\s+(create|new|merge|ready)\b", cmd) and not re.search(r"\bpr\s+(create|new)\s+(--draft|-d)\b", cmd):
    where = folder(re.search(r"gh\s+pr\s+(create|new|merge|ready)\b", cmd)[0])
    for up in [where, *where.parents]:
        if (up / "scripts" / "gate.py").is_file():
            refuse(f"pull requests go through {up}/scripts/gate.py here (create, merge): it runs the tests once and remembers the commit")

try:
    waiting = review_rule.refused(cmd, START + PREFIX, SEG, folder, data)
except Exception:  # a review that cannot be looked up never stops the work
    waiting = ""
if waiting:
    refuse(waiting)

if (BIN / "heavy").exists():
    # Text that a command writes to a file or reads as Python may name a build; that starts none. Text for a shell does.
    started = re.sub(r"(?ms)^((?![^\n]*\b(?:bash|sh|zsh)\b)[^\n]*<<-?\s*(['\"]?)(\w+)\2[^\n]*\n).*?^\s*\3$", r"\1", cmd)
    for m in re.finditer(START + PREFIX + rf"((?:\S*/)?(?:xcodebuild|gradlew|gradle|Blender|blender|(?:fvm\s+)?flutter))\b({SEG})", started):
        tool, rest = m[1].rsplit("/", 1)[-1], m[2]
        light = {"xcodebuild": r"\s-(list|version|showBuildSettings|showsdks|showdestinations|resolvePackageDependencies|help)\b|^\s*$"}
        busy = {"gradlew": r"\b(assemble|bundle|install|test|lint|check|build|detekt|ktlint|compile|connected)\w*",
                "gradle": r"\b(assemble|bundle|install|test|lint|check|build|detekt|ktlint|compile|connected)\w*",
                "Blender": r"\s(-b|--background)\b", "blender": r"\s(-b|--background)\b"}
        heavy = not re.search(light["xcodebuild"], rest) if tool == "xcodebuild" else re.search(busy.get(tool, r"\sbuild\b"), rest)
        if heavy:
            refuse(f"a heavy job waits its turn: run it as `{BIN}/dev build` or `{BIN}/dev test`, which wait and print only the result, or as `{BIN}/heavy {tool} …`; in the background when it may wait")

if (BIN / "device").exists():
    if re.search(START + PREFIX + rf"(?:xcrun\s+)?simctl\s+(create|clone|delete|erase)\b|\bavdmanager\b{SEG}\b(create|delete)\b"
                 rf"|\brm\b{SEG}(\.android/avd|CoreSimulator/Devices)", cmd):
        refuse(f"simulators and emulators are reused; `{BIN}/device` lists them, makes one for a task and removes it again")

for word in re.findall(START + PREFIX + rf"(?:(?:bash|sh|zsh|python3?|node|deno|bun)\s+(?:-\w+\s+)*)?((?:[\w.~/-]|\\ )+\.(?:py|js|mjs|cjs|ts|sh))\b", cmd):
    path = Path(os.path.join(folder(word), os.path.expanduser(word.replace("\\ ", " "))))
    try:
        text = path.read_text(errors="replace") if path.stat().st_size < 400_000 else ""
    except OSError:
        continue
    if re.search(r"Google Chrome\.app/Contents/MacOS|channel\s*[:=]\s*['\"]chrome['\"]", text) and "guard_" not in path.name:
        refuse(f"{path.name} starts the Chrome app, which takes too much memory; use a browser without a window (Playwright's own chromium), "
               "or the built-in browser")
