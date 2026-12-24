#!/usr/bin/env python3
"""A pull request that changes code is opened, and merged, only after a `/code-review` of that work. It holds in every
project and every session, whether anybody named the rule or not. guard_shell.py asks this file about each
command, and as a PreToolUse hook it guards the pull request tools of MCP servers.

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
import sys
import time
from datetime import datetime
from pathlib import Path

sys.dont_write_bytecode = True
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

def around(repo):
    """The project's folder, and each project it lies in: their sessions work on it too."""
    return [repo, *(str(up) for up in Path(repo).parents if (up / ".git").exists())]

def missing(where, data, pull=None, head=""):
    """Why this pull request waits, or an empty text. `pull` is the number of one that is merged, None for one that opens
    from the branch `head`, or from the one the folder is on."""
    repo = main_folder(where)
    if not repo or merge_rule.setting(where).get("review") is False:
        return ""
    before = opened(repo)
    if pull is None:
        branch = head or out("git", "branch", "--show-current", cwd=where)
        base = next((b for b in ("origin/develop", "origin/HEAD", "origin/main", "origin/master") if out("git", "rev-parse", "-q", "--verify", b, cwd=where)), "")
        files = out("git", "diff", "--name-only", f"{base}...{head or 'HEAD'}", cwd=where).splitlines() if base else []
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
        names = [str(HOME / "projects" / re.sub(r"[^A-Za-z0-9]", "-", up)) for up in around(repo)]
        if not reviews({f for name in names for f in glob.glob(os.path.join(glob.escape(name) + "*", "*.jsonl"))}, since):
            return ("this work changes code and no /code-review of it ran. The setup asks for one in every project: run the code-review skill once at "
                    "`high`, fix what it finds in one batch, then open or merge the pull request")
    if pull is None:
        remember(repo, branch)
    return ""

def same(where, repo):
    """Whether `owner/name`, or its address, is the repository of this folder. Nothing named means this one."""
    if not repo:
        return True
    here = re.sub(r"\.git$", "", out("git", "remote", "get-url", "origin", cwd=where)).lower()
    return re.split(r"[/:]", here)[-2:] == re.sub(r"\.git$", "", repo).lower().split("/")[-2:]

def refused(command, start, seg, folder, data):
    """Why this command waits for the review, or an empty text."""
    for m in re.finditer(start + rf"(gh\s+pr\s+(?:(?:-R|--repo)[\s=]\S+\s+)?(create|new|ready|merge)\b{seg})", command):
        text, word = m[1], m[2]
        if re.search(r"\s(--draft|-d)\b" if word in ("create", "new") else r"\s(--undo|--disable-auto)\b", text) or re.search(r"\s(--help|-h)\b", text):
            continue
        where = folder(text)
        named = re.search(r"\s(?:-R|--repo)[\s=]['\"]?([^\s'\"]+)", text)
        if not same(where, named[1] if named else ""):
            continue
        pull = None if word in ("create", "new") else merge_rule.pull_of(re.sub(rf"\s{word}\b", " merge", text, count=1))[0]
        head = re.search(r"\s(?:-H|--head)[\s=]['\"]?([^\s'\"]+)", text) if pull is None else None
        if why := missing(where, data, pull, head[1].split(":")[-1] if head else ""):
            return why
    for m in re.finditer(start + rf"((?:\S*python3?\s+)?(?:\"[^\"\n]*gate\.py\"|'[^'\n]*gate\.py'|(?:\\.|\S)*gate\.py)(?=\s){seg}?\s(create|open|ready|merge)\b{seg})", command):
        text, word = m[1], m[2]
        inside = re.search(r"\s-C\s+(\"[^\"]+\"|'[^']+'|(?:\\.|\S)+)", text)
        where = os.path.join(folder(text), os.path.expanduser(re.sub(r"\\(.)", r"\1", inside[1].strip("'\"")))) if inside else folder(text)
        named = re.search(rf"\s{word}\b.*?\s(\d+|https?://\S+)(?=\s|$)", text)
        if why := missing(where, data, None if word in ("create", "open") else named[1] if named else ""):
            return why
    return ""

def main():
    """The pull request tools of an MCP server."""
    data = json.load(sys.stdin)
    tool, given = data.get("tool_name", ""), data.get("tool_input") or {}
    where = data.get("cwd") or os.getcwd()
    if not (given.get("owner") and given.get("repo")) or not same(where, f"{given['owner']}/{given['repo']}"):
        return ""
    if tool.endswith("create_pull_request"):
        return "" if given.get("draft") else missing(where, data, head=str(given.get("head") or "").split(":")[-1])
    if tool.endswith("merge_pull_request"):
        return missing(where, data, str(given.get("pullNumber") or given.get("pull_number") or ""))
    return ""

if __name__ == "__main__":
    try:
        reason = main()
    except Exception:  # a review that cannot be looked up never stops the work
        reason = ""
    if reason:
        print(f"Refused: {reason}.", file=sys.stderr)
        sys.exit(2)
