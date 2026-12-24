#!/usr/bin/env python3
"""A pull request that changes code is opened, and merged, only after a `/code-review` of that work. It holds in every
project and every session, whether anybody named the rule or not. guard_shell.py asks this file about each command.

What counts is a review that ran, not what it found: the fixes after it ask for no second round here. It may have run in this
session, in one of its agents, or in another session of the same project. One review is enough for the two repositories of
one task. A draft, a release, and a change of texts or pictures alone need none. `{"review": false}` in the project's
.claude/kit.json switches the rule off there.

When something cannot be read (no base branch, no transcript, no answer from GitHub) the command runs: this prevents a
forgotten step and is no lock.
"""
import glob
import json
import os
import re
import subprocess
import time
from datetime import datetime
from pathlib import Path

import merge_rule

HOME = Path.home() / ".claude"
OPENED = HOME / "state" / "kit-reviews" / "opened.jsonl"
CODE = re.compile(r"\.(swift|kts?|java|mm?|c|cc|cpp|h|hpp|cs|fs|dart|[cm]?[jt]sx?|vue|svelte|py|rb|go|rs|php|sh|sql)$")
WORDS = ('code-review"', "code-review</command-name>")
DAYS = 14 * 86400

def out(*args, cwd=None, seconds=6):
    try:
        r = subprocess.run([str(a) for a in args], cwd=cwd, capture_output=True, text=True, errors="replace", timeout=seconds)
        return r.stdout.strip() if r.returncode == 0 else ""
    except (OSError, subprocess.TimeoutExpired):
        return ""

def reviews(files, since):
    """Whether a review started after `since` in one of these transcripts. Too much to read in time counts as yes."""
    files = [f for f in files if os.path.exists(f) and os.path.getmtime(f) > since]
    if not files:
        return False
    try:
        lines = subprocess.run(["grep", "-hF", *(w for word in WORDS for w in ("-e", word)), *files], capture_output=True, text=True, errors="replace", timeout=8).stdout.splitlines()
    except (OSError, subprocess.TimeoutExpired):
        return True
    for line in lines:
        try:
            row = json.loads(line)
            at = datetime.fromisoformat(row["timestamp"].replace("Z", "+00:00")).timestamp()
        except (ValueError, KeyError):
            continue
        said = (row.get("message") or {}).get("content")
        typed = row.get("type") == "user" and isinstance(said, str) and re.search(r"<command-name>/(?:[\w-]+:)?code-review<", said)
        called = row.get("type") == "assistant" and isinstance(said, list) and any(
            b.get("name") == "Skill" and re.fullmatch(r"(?:[\w-]+:)?code-review", str((b.get("input") or {}).get("skill"))) for b in said if isinstance(b, dict))
        if at > since and (typed or called):
            return True
    return False

def opened(repo):
    """{branch: when its pull request was opened from this Mac}"""
    try:
        rows = [json.loads(line) for line in OPENED.read_text().splitlines()]
    except (OSError, ValueError):
        return {}
    return {r["branch"]: r["at"] for r in rows if r["repo"] == repo}

def remember(repo, branch):
    try:
        OPENED.parent.mkdir(parents=True, exist_ok=True)
        with open(OPENED, "a") as f:
            f.write(json.dumps({"repo": repo, "branch": branch, "at": time.time()}) + "\n")
    except OSError:
        pass

def main_folder(where):
    """The project's own folder, also from one of its worktrees."""
    common = out("git", "rev-parse", "--path-format=absolute", "--git-common-dir", cwd=where)
    return str(Path(common).parent) if common else ""

def missing(where, data, pull=None):
    """Why this pull request waits, or an empty text. `pull` is the number of one that is merged, None for one that opens."""
    repo = main_folder(where)
    if not repo or merge_rule.setting(where).get("review") is False:
        return ""
    before = opened(repo)
    if pull is None:
        branch = out("git", "branch", "--show-current", cwd=where)
        base = next((b for b in ("origin/develop", "origin/HEAD", "origin/main", "origin/master") if out("git", "rev-parse", "-q", "--verify", b, cwd=where)), "")
        files = out("git", "diff", "--name-only", f"{base}...HEAD", cwd=where).splitlines() if base else []
    else:
        try:
            found = json.loads(out("gh", "pr", "view", *([pull] if pull else []), "--json", "headRefName,files", cwd=where, seconds=8))
        except ValueError:
            return ""
        branch, files = found["headRefName"], [f["path"] for f in found["files"]]
        if branch in before or not out("git", "rev-parse", "-q", "--verify", f"refs/heads/{branch}", cwd=where):  # passed when it opened, or somebody else's
            return ""
    if not branch or branch in merge_rule.BASES or branch.startswith("release") or not any(CODE.search(f) for f in files):
        return ""
    made = out("git", "reflog", "show", "--format=%ct", f"refs/heads/{branch}", "--", cwd=where).splitlines()
    others = [at for b, at in before.items() if b != branch]
    since = max(time.time() - DAYS, min(float(made[-1]) if made else 0, max(others, default=0)))
    log = data.get("transcript_path") or ""
    own = [log, *glob.glob(os.path.join(glob.escape(os.path.splitext(log)[0]), "subagents", "*.jsonl"))] if log else []
    if not log or not os.path.exists(log):
        return ""
    if not reviews(own, since):
        name = re.sub(r"[^A-Za-z0-9]", "-", repo)
        if not reviews(glob.glob(os.path.join(glob.escape(str(HOME / "projects" / name)) + "*", "*.jsonl")), since):
            return ("this work changes code and no /code-review of it ran. The setup asks for one in every project: run the code-review skill once at "
                    "`high`, fix what it finds in one batch, then open or merge the pull request")
    if pull is None:
        remember(repo, branch)
    return ""

def refused(command, start, seg, folder, data):
    """Why this command waits for the review, or an empty text."""
    for m in re.finditer(start + rf"(gh\s+pr\s+(create|new|ready|merge)\b{seg}|(?:\S*python3?\s+)?\S*gate\.py\b{seg}?\s(create|open|ready|merge)\b{seg})", command):
        text, word = m[1], m[2] or m[3]
        if re.search(r"\s(--draft|-d|--undo|--disable-auto|--help|-h)\b", text):
            continue
        inside = re.search(r"gate\.py\s+-C\s+(\S+)", text)
        where = os.path.join(folder(text), os.path.expanduser(inside[1].strip("'\""))) if inside else folder(text)
        named = re.search(rf"\s{word}\b.*?\s(\d+|https?://\S+)(?=\s|$)", text)
        if why := missing(where, data, None if word in ("create", "new", "open") else named[1] if named else ""):
            return why
    return ""
