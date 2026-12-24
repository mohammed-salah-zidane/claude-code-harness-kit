#!/usr/bin/env python3
"""Who merges a pull request in a project. `.claude/kit.json`, in the repository, says it for everyone who works there:

  {"merge": "auto"}     by itself, when every check passed: for one person, and what happens without the file
  {"merge": "owner"}    on the word of the person who started the work
  {"merge": "review"}   after a teammate approved it; "approvals": 2 asks for two, "reviewers": ["name"] says whom to ask

With "review" the guards refuse, in every session: a merge without the approvals, or after code was pushed on top of them;
an automatic merge; an approval given by Claude; and a push straight to the branch that pull requests go to.

As a PreToolUse hook this file guards the merge tools of MCP servers; guard_shell.py asks it about commands.
"""
import json
import os
import re
import shlex
import subprocess
import sys

FILE = ".claude/kit.json"
WORDS = ("auto", "owner", "review")
BASES = ("main", "master", "develop")
WITH_VALUE = {"-R", "--repo", "-b", "--body", "-F", "--body-file", "-t", "--subject", "-A", "--author-email", "--match-head-commit"}
REVIEWS = """query($owner: String!, $name: String!, $number: Int!) { repository(owner: $owner, name: $name) { pullRequest(number: $number) {
  headRefOid author { login }
  latestOpinionatedReviews(first: 50, writersOnly: true) { nodes { state commit { oid } author { login __typename } } }
  reviewThreads(first: 100) { nodes { isResolved } } } } }"""

def out(*args, cwd=None, seconds=8):
    try:
        r = subprocess.run([str(a) for a in args], cwd=cwd, capture_output=True, text=True, timeout=seconds)
        return r.stdout.strip() if r.returncode == 0 else ""
    except (OSError, subprocess.TimeoutExpired):
        return ""

def setting(where):
    """The project's rule. The base branch counts as well as this folder, so a branch cannot switch the rule off for itself."""
    root = out("git", "rev-parse", "--show-toplevel", cwd=where)
    if not root:
        return {}
    texts = [out("git", "show", f"refs/remotes/origin/{b}:{FILE}", cwd=root) for b in ("HEAD", *BASES)]
    try:
        with open(os.path.join(root, FILE)) as f:
            texts.insert(0, f.read())
    except OSError:
        pass
    found = {}
    for text in filter(str.strip, texts):
        try:
            rule = json.loads(text)
            word = rule.get("merge", "auto")
        except (ValueError, AttributeError):
            rule, word = {}, None
        if word not in WORDS:
            return {"merge": "review", "broken": f'{FILE} cannot be read: "merge" is one of {", ".join(WORDS)}'}
        if word == "review":
            return rule
        found = found or rule
    return found

def waits(where):
    return setting(where).get("merge") == "review"

def missing(where, pull="", repo=""):
    """What the pull request still needs before Claude may merge it, or an empty text."""
    rule = setting(where)
    if rule.get("merge") != "review":
        return ""
    if rule.get("broken"):
        return rule["broken"]
    wanted = max(1, rule["approvals"]) if isinstance(rule.get("approvals"), int) else 1
    unread = "its reviews could not be read, so a teammate merges it on the website"
    url = re.search(r"([\w.-]+)/([\w.-]+)/pull/(\d+)", str(pull)) or re.search(
        r"([\w.-]+)/([\w.-]+)/pull/(\d+)", out("gh", "pr", "view", *([pull] if pull else []), *(["--repo", repo] if repo else []), "--json", "url", cwd=where))
    if not url:
        return unread
    answer = out("gh", "api", "graphql", "-f", f"query={REVIEWS}", "-f", f"owner={url[1]}", "-f", f"name={url[2]}", "-F", f"number={url[3]}", cwd=where)
    try:
        found = json.loads(answer)["data"]["repository"]["pullRequest"]
        reviews = [r for r in found["latestOpinionatedReviews"]["nodes"]
                   if r["author"] and r["author"]["__typename"] == "User" and r["author"]["login"] != (found["author"] or {}).get("login")]
        threads = sum(not t["isResolved"] for t in found["reviewThreads"]["nodes"])
    except (ValueError, KeyError, TypeError):
        return unread
    if against := [r["author"]["login"] for r in reviews if r["state"] == "CHANGES_REQUESTED"]:
        return f"{', '.join(against)} asked for changes"
    given = [r for r in reviews if r["state"] == "APPROVED"]
    current = [r for r in given if (r["commit"] or {}).get("oid") == found["headRefOid"]]
    if len(current) < wanted:
        if len(given) >= wanted:
            return "code was pushed after the approval, so a teammate looks at it again"
        return f"a teammate approves it first ({len(current)} of {wanted})"
    return f"{threads} review comments are still open" if threads else ""

def pull_of(segment):
    """The pull request and the repository that a `gh pr merge` names."""
    try:
        words = shlex.split(segment)
    except ValueError:
        words = segment.split()
    pull = repo = ""
    words = iter(w for n, w in enumerate(words) if n > 1 and w != "merge")
    for w in words:
        if w.startswith("--repo=") or w.startswith("-R="):
            repo = w.split("=", 1)[1]
        elif w in WITH_VALUE:
            value = next(words, "")
            repo = value if w in ("-R", "--repo") else repo
        elif not w.startswith("-"):
            pull = pull or w
    return pull, repo

def refused(command, start, seg, folder):
    """Why a project that waits for its reviews does not run this command, or an empty text."""
    for m in re.finditer(start + rf"(gh\s+pr\s+(?:-\S+\s+(?:[^-\s]\S*\s+)?)*merge\b{seg})", command):
        where = folder(m[1])
        if waits(where):
            if re.search(r"\s--(auto|admin)\b", m[1]):
                return "this project's pull requests wait for a teammate, so none is merged automatically or past its rules"
            if why := missing(where, *pull_of(m[1])):
                return f"this pull request is not ready to merge: {why}"
    for m in re.finditer(start + rf"((?:\S*python3?\s+)?\S*gate\.py\b{seg}?\smerge\b{seg})", command):
        inside = re.search(r"\s-C\s+(\S+)", m[1])
        where = os.path.join(folder(m[1]), inside[1].strip("'\"") if inside else "")
        pull = re.search(r"\smerge\b.*?\s(\d+|https?://\S+)(?=\s|$)", m[1])
        if why := missing(where, pull[1] if pull else ""):
            return f"this pull request is not ready to merge: {why}"
    others = (rf"glab\s+mr\s+(merge|approve)\b{seg}", rf"gh\s+api\b{seg}\bpulls/\d+/merge\b", rf"gh\s+api\b{seg}\b(mergePullRequest|enablePullRequestAutoMerge)\b")
    for other in others:
        if (m := re.search(start + f"({other})", command)) and waits(folder(m[1])):
            return "this project's pull requests wait for a teammate: use `gh pr merge <number>`, which checks the approval, or let a teammate merge it"
    m = re.search(start + rf"(gh\s+pr\s+review\b{seg}\s(-a|--approve)\b)", command)
    if m and waits(folder(m[1])):
        return "an approval is a teammate's own word, so Claude gives none"
    return ""

def main():
    data = json.load(sys.stdin)
    tool, given = data.get("tool_name", ""), data.get("tool_input") or {}
    where = data.get("cwd") or os.getcwd()
    if not waits(where):
        return ""
    if tool.endswith("merge_pull_request"):
        named = f"{given.get('owner')}/{given.get('repo')}/pull/{given.get('pullNumber') or given.get('pull_number')}"
        why = missing(where, named)
        return f"this pull request is not ready to merge: {why}" if why else ""
    if tool.endswith("auto_merge"):
        return "" if given.get("enabled") is False else "this project's pull requests wait for a teammate, so none is merged automatically"
    if tool.endswith("pull_request_review_write") and str(given.get("event", "")).upper() == "APPROVE":
        return "an approval is a teammate's own word, so Claude gives none"
    return ""

if __name__ == "__main__":
    if reason := main():
        print(f"Refused: {reason}.", file=sys.stderr)
        sys.exit(2)
