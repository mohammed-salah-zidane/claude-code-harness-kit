#!/usr/bin/env python3
"""How many subagents may work at the same time. With nothing set there is no limit here: every part of the work that can
run on its own may have its agent, up to what Claude Code itself allows. The first of these that is set counts:

  agents 3                      this session, at any time, also while agents work; `agents all` takes the limit away
  KIT_AGENTS=3 claude           a session from its start
  {"agents": 3}                 everybody who works in the project, in its .claude/kit.json

`agents` alone shows the limit and how many agents work now. As a hook this file counts them: --start before an Agent call
(refuses it at the limit), --began when the agent starts, --stop when it ends.
"""
import fcntl
import json
import os
import re
import sys
import time
from pathlib import Path

ROOM = Path.home() / ".claude" / "state" / "kit-agents"
BUILDER = re.compile(r"^(kit:)?builder$")
# A call that never became an agent (somebody refused it) gives its place back, and so does an agent that ended without a
# word: its transcript has been still for longer than the longest suite runs.
ASKED, STILL = 90, 100 * 60

def number(value):
    """1, 2, 3… or "all"; None for anything else."""
    text = str(value).strip().lower()
    if text in ("all", "max", "none", "0"):
        return "all"
    return int(text) if text.isascii() and text.isdigit() else None

class Session:
    """What one session set, and its agents: one small file, changed under a lock because agents start side by side."""

    def __init__(self, name):
        self.file = ROOM / f"{re.sub(r'[^A-Za-z0-9_-]', '_', name)}.json"

    def __enter__(self):
        ROOM.mkdir(parents=True, exist_ok=True)
        self.lock = open(self.file.with_suffix(".lock"), "w")
        fcntl.flock(self.lock, fcntl.LOCK_EX)
        try:
            self.data = json.loads(self.file.read_text())
        except (OSError, ValueError):
            self.data = {}
        self.data = {"limit": None, "asked": [], "works": {}} | self.data
        now = time.time()
        self.data["asked"] = [t for t in self.data["asked"] if now - t < ASKED]
        self.data["works"] = {i: a for i, a in self.data["works"].items() if now - max(a["at"], touched(a["log"])) < STILL}
        return self

    def __exit__(self, *_):
        part = self.file.with_suffix(".part")
        part.write_text(json.dumps(self.data))
        part.replace(self.file)
        self.lock.close()

    def busy(self):
        return len(self.data["works"]) + len(self.data["asked"])

def touched(path):
    try:
        return os.path.getmtime(path)
    except OSError:
        return 0

def project_limit(where):
    for folder in (Path(where), *Path(where).parents):
        try:
            return number(json.loads((folder / ".claude" / "kit.json").read_text()).get("agents"))
        except FileNotFoundError:
            pass
        except (OSError, ValueError, AttributeError):
            return None
        if (folder / ".git").exists():
            return None
    return None

def limit(own, where):
    """(the limit, who set it)"""
    for value, who in ((own, "set for this session"), (number(os.environ.get("KIT_AGENTS", "")), "KIT_AGENTS"), (project_limit(where), ".claude/kit.json")):
        if value is not None:
            return value, who
    return "all", "nothing is set"

def log_of(data):
    """Where the agent's own transcript lies: beside the session's."""
    return data.get("agent_transcript_path") or os.path.join(os.path.splitext(data.get("transcript_path") or "")[0], "subagents", f"agent-{data.get('agent_id')}.jsonl")

def start(data):
    """Takes a place for the agent, or says why there is none."""
    with Session(data["session_id"]) as s:
        most, who = limit(s.data["limit"], data.get("cwd") or os.getcwd())
        if most != "all" and s.busy() >= most:
            return (f"the limit is {most} agent{'s' * (most != 1)} at a time ({who}) and {s.busy()} work now. Wait until one ends, or do this part here. "
                    "Only the person you work for changes the limit: `~/.claude/bin/agents <number>` or `~/.claude/bin/agents all`")
        s.data["asked"].append(time.time())
    return ""

def began(data):
    with Session(data["session_id"]) as s:
        s.data["asked"] = s.data["asked"][1:]
        s.data["works"][str(data.get("agent_id"))] = {"at": time.time(), "log": log_of(data)}

def stop(data):
    with Session(data["session_id"]) as s:
        s.data["works"].pop(str(data.get("agent_id")), None)

def tidy():
    for path in ROOM.glob("*"):
        if time.time() - touched(path) > 14 * 86400:
            path.unlink(missing_ok=True)

def command(words):
    name = os.environ.get("CLAUDE_CODE_SESSION_ID", "")
    if not name:
        sys.exit("agents: this sets the limit of a Claude Code session, so it runs inside one. For a new session: KIT_AGENTS=3 claude")
    with Session(name) as s:
        if words:
            value = number(words[0])
            if value is None or len(words) > 1:
                sys.exit("agents: say a number, or all")
            s.data["limit"] = value
        most, who = limit(s.data["limit"], os.getcwd())
        print(f"{'All agents, no limit' if most == 'all' else f'At most {most} at a time'} ({who}); {s.busy()} work now")

def main(words):
    if not words or not words[0].startswith("--"):
        if words[:1] == ["-h"]:
            print(__doc__.strip())
            return
        return command(words)
    if words[0] == "--help":
        print(__doc__.strip())
        return
    data = json.load(sys.stdin)
    if not data.get("session_id"):
        return
    if words[0] == "--start":
        if reason := start(data):
            print(f"Refused: {reason}.", file=sys.stderr)
            sys.exit(2)
    elif words[0] == "--began":
        began(data)
    elif words[0] == "--stop" and not BUILDER.match(data.get("agent_type") or ""):  # builder_stop.py knows whether a builder goes on
        stop(data)

if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except (OSError, KeyError, ValueError) as e:  # counting never stops the work
        print(f"agents: {type(e).__name__}: {e}", file=sys.stderr)
        sys.exit(1)
