#!/usr/bin/env python3
"""SubagentStop for a builder: tidy its own folder, then hand it its next brief.

The lead's first message to the builder names both, each on its own line:
  Scratch: /path/to/scratch/<name>     what the builder may leave behind; `clean builder` tidies it
  Queue: /path/to/queue/<name>         briefs the lead wrote ahead, as 01-….md, 02-….md; the first one is next
A builder without these lines stops as before. So does one that says it is blocked, and one whose queue is empty or
holds a file called STOP.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import agent_limit

def first_message(path):
    try:
        with open(path, errors="replace") as f:
            for line in f:
                row = json.loads(line)
                if row.get("type") == "user":
                    content = (row.get("message") or {}).get("content") or ""
                    return content if isinstance(content, str) else "\n".join(c.get("text", "") for c in content if isinstance(c, dict))
    except (OSError, ValueError):
        pass
    return ""

def named(word, brief):
    found = re.search(rf"(?m)^{word}:\s*`?(/[^`\n]+?)`?\s*$", brief)
    return Path(found[1]) if found else None

def ends(data):
    """The builder gives its place back; with a next brief it keeps it."""
    try:
        if data.get("session_id"):
            agent_limit.stop(data)
    except (OSError, ValueError):
        pass
    sys.exit(0)

data = json.load(sys.stdin)
brief = first_message(data.get("agent_transcript_path") or "")
if scratch := named("Scratch", brief):
    clean = Path.home() / ".claude" / "bin" / "clean"
    if clean.exists() and scratch.is_dir():
        subprocess.run([str(clean), "builder", str(scratch)], capture_output=True, timeout=60)

queue = named("Queue", brief)
last = data.get("last_assistant_message") or ""
if not queue or not queue.is_dir() or (queue / "STOP").exists() or re.match(r"(?i)\W*(status\W+)?blocked\b", last):
    ends(data)
taken = queue / "taken"
taken.mkdir(exist_ok=True)
for path in sorted(queue.glob("*.md")):
    try:
        path = path.rename(taken / path.name)
    except FileNotFoundError:  # somebody else took it
        continue
    print(json.dumps({"decision": "block", "reason":
                      f"Your next brief is ready: {path}. First send the lead your short report of the brief you just finished "
                      "with SendMessage, if you have not. Then read the new brief and start it."}))
    break
else:
    ends(data)
