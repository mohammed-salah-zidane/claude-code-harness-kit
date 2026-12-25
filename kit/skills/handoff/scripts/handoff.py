#!/usr/bin/env python3
"""handoff: gathers what a fresh session needs and checks the pages. The session writes the pages; this file never guesses.

  handoff.py collect <name>            into .handoff/<name>/ of the project's main folder (git ignores it)
  handoff.py collect --in <folder>     into a folder that exists, such as the handoff folder of a /graph run
      WORDS.md   everything the person wrote in this conversation, in order, with the time; keys are masked
      TRACE.md   the branch, the files not committed, the worktrees, the pull requests, the queue, and the commands that failed
      START.md, MISTAKES.md, PROMPT.md   as outlines, only where they do not exist yet
  handoff.py check <folder>            the pages are filled in, every path they name exists, no key stands in them

`--log <transcript>` reads another conversation than the one that runs this.
"""
import collections
import glob
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime
from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec, spec_from_loader
from pathlib import Path

sys.dont_write_bytecode = True
KIT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(KIT / "hooks"))
import long_session

GAP = "[[fill in"
NOISE = re.compile(r"<(system-reminder|bash-stdout|bash-stderr|local-command-stdout|local-command-stderr|local-command-caveat)>.*?</\1>", re.S)
START = ["Read first", "What this is", "Where things are", "What the person said and decided", "Planned and discussed", "Running and waiting", "Next steps", "Never"]
PAGES = {
    "START.md": "# {name}: start here\n\nStands at: [[fill in: branch, last commit, date and time]]\n\n" + "\n\n".join(f"## {h}\n\n[[fill in]]" for h in START) + "\n",
    "MISTAKES.md": "# Mistakes of the last session\n\nWrite a new one here in the same step in which it happens.\n\n| What happened | What it cost | The rule that prevents it |\n|---|---|---|\n| [[fill in]] | | |\n",
    "PROMPT.md": """Continue [[fill in: the work in a few words]].

Work in this folder itself: {root}
Read first, in full and in this order: {folder}/START.md, then {folder}/MISTAKES.md.
Look things up in WORDS.md (everything I wrote) and TRACE.md there; search them, never read them whole.

Follow {setup}this project's own rules. [[fill in: the skill to read and follow when the work runs under one, or take this sentence out]]

Then start at once with "Next steps" in START.md, step 1, and go on in that order. Do not ask me whether to begin.

- Keep to the rules in MISTAKES.md. When something new goes wrong, write it there with its rule in the same step.
- Keep the answers of commands small: counts and first lines; long output goes to a file.
- After each finished piece bring START.md up to date.
- [[fill in: the limits that hold for this work, or take this line out]]
""",
}

def sh(*args, cwd=None):
    try:
        r = subprocess.run([str(a) for a in args], cwd=cwd, capture_output=True, text=True, errors="replace", timeout=20)
        return r.stdout.strip() if r.returncode == 0 else ""
    except (OSError, subprocess.TimeoutExpired):
        return ""

def keys():
    """The kit's one pattern for keys and tokens; it stands in sync-setup, which has no .py name."""
    loader = SourceFileLoader("sync_setup", str(KIT / "bin" / "sync-setup"))
    module = module_from_spec(spec_from_loader("sync_setup", loader))
    loader.exec_module(module)
    return module.KEYS

def transcript(argv):
    if "--log" in argv:
        at = argv.index("--log")
        path = argv[at + 1] if at + 1 < len(argv) else ""
        del argv[at:at + 2]
    else:
        name = os.environ.get("CLAUDE_CODE_SESSION_ID", "")
        path = next(iter(glob.glob(str(Path.home() / ".claude" / "projects" / "*" / f"{name}.jsonl"))), "") if name else ""
    if not os.path.isfile(path):
        sys.exit("handoff: this conversation's log was not found; name it with --log <file>")
    return path

def text_of(content):
    if isinstance(content, str):
        return content
    return "\n".join(b.get("text", "") for b in content or [] if isinstance(b, dict) and b.get("type") == "text")

def said(row):
    """What the person wrote in this line of the log, or an empty text."""
    note = row.get("attachment") or {}
    if row.get("type") == "attachment" and note.get("type") == "queued_command":
        source, words = note.get("origin"), text_of(note.get("prompt"))
    elif row.get("type") == "user" and not row.get("isMeta") and not row.get("isCompactSummary"):
        source, words = row.get("origin"), text_of((row.get("message") or {}).get("content"))
    else:
        return ""
    if source and source.get("kind") != "human":
        return ""
    words = NOISE.sub("", words)
    named = re.search(r"<command-name>(.*?)</command-name>", words, re.S)
    if named:
        given = re.search(r"<command-args>(.*?)</command-args>", words, re.S)
        words = f"{named[1]} {given[1] if given else ''}"
    words = re.sub(r"</?bash-input>", "`", words).strip()
    return "" if not source and words.startswith(("<", "This session is being continued", "[Request interrupted")) else words

def read(path):
    """The person's words, the pull requests and the failed commands of one conversation."""
    words, links, failed, names, before = [], {}, collections.Counter(), {}, {}
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            if not re.search(r'"queued_command"|"type":"pr-link"|"tool_use"|"is_error":true|"type":"user"', line):
                continue
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if row.get("isSidechain"):
                continue
            if row.get("type") == "pr-link":
                links[row.get("prUrl")] = None
                continue
            text = said(row)
            when = long_session.seconds(line.encode()) or 0
            if text and when - before.get(text, -9999) > 600:
                before[text] = when
                words.append((when, text))
            content = (row.get("message") or {}).get("content")
            for b in content if isinstance(content, list) else []:
                if b.get("type") == "tool_use":
                    names[b.get("id")] = f"{b.get('name')}: {str((b.get('input') or {}).get('description') or (b.get('input') or {}).get('command') or '')[:90]}"
                elif b.get("type") == "tool_result" and b.get("is_error"):
                    why = [x for x in re.sub(r"</?tool_use_error>", "", text_of(b.get("content"))).splitlines() if x.strip() and not re.fullmatch(r"Exit code \d+", x.strip())]
                    failed[(names.get(b.get("tool_use_id"), "?"), (why or ["no words"])[0].strip()[:160])] += 1
    return words, list(links), failed

def trace(log, root, links, failed):
    rows, _ = long_session.compactions(log)
    began = next((s for line in open(log, "rb") if (s := long_session.seconds(line))), time.time())
    session = Path(log).stem
    out = [f"# Trace, {time.strftime('%d %b %Y %H:%M')}", "", f"The conversation {session} began {time.strftime('%d %b %H:%M', time.localtime(began))} and was compacted {len(rows)} times. Its log: `{log}`", ""]
    if sh("git", "rev-parse", "--git-dir", cwd=root):
        changed = sh("git", "status", "--porcelain", cwd=root).splitlines()
        out += ["## The repository", "", f"- Folder `{root}`, branch `{sh('git', 'branch', '--show-current', cwd=root) or 'none'}`, commit `{sh('git', 'rev-parse', 'HEAD', cwd=root)}`",
                f"- Against its remote: {sh('git', 'rev-list', '--left-right', '--count', '@{u}...HEAD', cwd=root).replace(chr(9), ' behind, ') + ' ahead' if sh('git', 'rev-parse', '@{u}', cwd=root) else 'no remote branch'}",
                f"- Not committed: {len(changed)} files", *[f"  - `{c}`" for c in changed[:40]], "- Worktrees:", *[f"  - {w}" for w in sh("git", "worktree", "list", cwd=root).splitlines()],
                "- Last commits:", *[f"  - {c}" for c in sh("git", "log", "-15", "--format=%h %cd %s", "--date=format:%d %b %H:%M", cwd=root).splitlines()], ""]
    if links:
        out += ["## Pull requests this conversation touched", "", *[f"- {u}" for u in links], ""]
    queue = [x for x in sh(KIT / "bin" / "heavy", "--status").splitlines() if x.startswith(("runs", "waits"))]
    out += ["## Heavy jobs on this machine now, of every session", "", *([f"- {x}" for x in queue] or ["- none"]), ""]
    out += ["## Commands that failed, the most frequent first", "", "Raw material for MISTAKES.md: which of these cost time, and which rule would have prevented them?", "",
            *([f"- {n}x {what} | {why}" for (what, why), n in failed.most_common(40)] or ["- none"]), ""]
    return "\n".join(out)

def collect(argv):
    log = transcript(argv)
    root = Path(sh("git", "rev-parse", "--show-toplevel") or os.getcwd())
    if argv[:1] == ["--in"] and len(argv) == 2:
        folder = Path(argv[1]).expanduser().resolve()
        if not folder.is_dir():
            sys.exit(f"handoff: {folder} does not exist")
        if sh("git", "rev-parse", "--show-toplevel", cwd=folder) and not sh("git", "check-ignore", folder / "WORDS.md", cwd=folder):
            sys.exit(f"handoff: git does not ignore {folder}, and everything the person wrote would go into the repository. Use `collect <name>`, or let git ignore the folder first")
        name = folder.parent.name if folder.name == "handoff" else folder.name
    elif len(argv) == 1 and re.fullmatch(r"[\w.-]*\w", argv[0]):
        name = argv[0]
        common = sh("git", "rev-parse", "--path-format=absolute", "--git-common-dir")
        base = (Path(common).parent if common.endswith("/.git") else root) / ".handoff"  # not under .claude: Claude Code asks before each edit there
        folder = base / name
        folder.mkdir(parents=True, exist_ok=True)
        (base / ".gitignore").write_text("*\n")
    else:
        sys.exit(__doc__)
    secret = keys()
    words, links, failed = read(log)
    lines = [f"# What the person wrote, {len(words)} messages", "", "In order, unshortened. A later word wins over an earlier one.", ""]
    for when, text in words:
        lines += [f"## {time.strftime('%d %b %H:%M', time.localtime(when))}", "", secret.sub("(a key, masked)", text), ""]
    for page, text in (("WORDS.md", "\n".join(lines)), ("TRACE.md", secret.sub("(a key, masked)", trace(log, root, links, failed)))):
        (folder / page).write_text(text)
        (folder / page).chmod(0o600)
    setup = "the shared setup (~/.claude/CLAUDE.md) and " if (Path.home() / ".claude" / "CLAUDE.md").exists() else ""
    for page, text in PAGES.items():
        if not (folder / page).exists():
            (folder / page).write_text(text.replace("{name}", name).replace("{root}", str(root)).replace("{folder}", str(folder)).replace("{setup}", setup))
    print(f"{folder}\nWORDS.md: {len(words)} messages. TRACE.md: {len(links)} pull requests, {sum(failed.values())} failed commands of {len(failed)} kinds")
    return 0

def missing(text):
    """The paths a page names that do not exist here. An unquoted path ends at a space, so one that goes on behind it counts."""
    bare = re.findall(r"(?<![\w`])((?:~|/Users|/home|/private|/tmp)/[\w./@+-]*[\w/])", text)
    quoted = [re.sub(r"(:\d+)+$", "", p) for p in re.findall(r"`((?:~|/)[^`\n*<$ ]+)`", text)]
    tops = set(os.listdir("/"))  # by letter: a Mac's disk takes the route /users for /Users
    for at in sorted({*bare, *quoted}):
        path = Path(at).expanduser()
        here = at.startswith("~") or len(path.parts) > 2 and path.parts[1] in tops
        if here and not path.exists() and not (at in bare and glob.glob(glob.escape(str(path)) + " *")):
            yield at

def check(folder):
    folder, wrong, secret = Path(folder).expanduser().resolve(), [], keys()
    for page in ("START.md", "MISTAKES.md", "PROMPT.md", "WORDS.md", "TRACE.md"):
        path = folder / page
        if not path.is_file():
            wrong.append(f"{page} is missing")
            continue
        text = path.read_text(errors="replace")
        wrong += [f"{page}:{n} is not filled in" for n, line in enumerate(text.splitlines(), 1) if GAP in line and page in PAGES]
        wrong += [f"{page}:{n} holds a key; take it out" for n, line in enumerate(text.splitlines(), 1) if secret.search(line)]
        if page == "START.md":
            wrong += [f'START.md has no "{h}"' for h in START if not re.search(rf"(?mi)^#+ {re.escape(h)}", text)]
        if page in ("START.md", "PROMPT.md"):
            wrong += [f"{page} names {at}, which does not exist" for at in missing(text)]
    prompt = (folder / "PROMPT.md").read_text(errors="replace") if (folder / "PROMPT.md").exists() else ""
    if prompt and str(folder / "START.md") not in prompt.replace("~", str(Path.home())):
        wrong.append("PROMPT.md does not name START.md with its whole path")
    if wrong:
        print("\n".join(sorted(set(wrong))))
        return 1
    session = os.environ.get("CLAUDE_CODE_SESSION_ID", "")
    if session:
        long_session.WRITTEN.mkdir(parents=True, exist_ok=True)
        (long_session.WRITTEN / re.sub(r"[^A-Za-z0-9_-]", "_", session)).write_text(str(folder))
    print(f"ready: {folder}/PROMPT.md")
    return 0

if __name__ == "__main__":
    argv = sys.argv[1:]
    if argv[:1] == ["collect"]:
        sys.exit(collect(argv[1:]))
    if argv[:1] == ["check"] and len(argv) == 2:
        sys.exit(check(argv[1]))
    print(__doc__)
    sys.exit(2)
