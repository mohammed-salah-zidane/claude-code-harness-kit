#!/usr/bin/env python3
"""Whether a conversation has grown so long that it slows the work. session_start.py asks after each compaction.

A slow compaction alone says nothing: most are prepared ahead and take no time, some take a minute, a few take six. What costs is
how often it happens and the way back after it, when files are read again before the work goes on. So two things count, read from
the session's own transcript:

  - 40 compactions, or
  - from 20 on, a third of the time (0.3) since the last 15 went into compacting and finding the way back.

Measured on 207 conversations of three weeks in December 2026: this names 14 of them, after 2 to 22 hours of work; most never compact
more than a few times.

`{"handoff": 25}` in the project's .claude/kit.json sets another number (the second line then holds from half of it), and
`{"handoff": false}` switches it off. Nothing is ever stopped: the session gets one line that asks for a handoff.

  long_session.py <transcript>      what it finds in one conversation
"""
import json
import os
import re
import sys
import time
from datetime import datetime
from pathlib import Path

NUMBER, LAST, SHARE = 40, 15, 0.3
LONGEST, STEPS, READ = 900, 12, 8  # READ: seconds for the log; the hook itself is stopped after 20
WRITTEN = Path.home() / ".claude" / "state" / "kit-handoffs"
AT = re.compile(rb'"timestamp":"(\d{4}-\d\d-\d\dT[\d:.]+)Z"')
CALL = re.compile(rb'"type":"tool_use"')
WORK = re.compile(rb'"name":"(?:Edit|Write|NotebookEdit|Agent|SendMessage|Workflow)"|"command":"[^\n]{0,400}?(?:git commit|bin/heavy|bin/dev |<<)')

def seconds(line):
    found = AT.search(line)
    return datetime.fromisoformat(found[1].decode()[:19] + "+00:00").timestamp() if found else None

def compactions(transcript, enough=None):
    """[(when, the seconds it cost, the seconds of work before it)] for each compaction, and the seconds of work after the last one.
    Pauses count for ten minutes at most: a person may be away. With `enough` it stops at that many, or after READ seconds:
    one log had 1.4 GB."""
    until = time.monotonic() + READ
    rows, last, worked, open_since, steps = [], None, 0, None, 0
    with open(transcript, "rb") as f:
        for line in f:
            if b'"isSidechain":true' in line:
                continue
            now = seconds(line)
            if now is None:
                continue
            if enough and time.monotonic() > until:
                break
            if b'"subtype":"compact_boundary"' in line:
                rows.append([now, 0, worked])
                open_since, steps, worked = last or now, 0, 0
                if enough and len(rows) >= enough:
                    break
                continue
            if last and now > last:
                worked += min(now - last, 600)
            last = max(last or now, now)
            if open_since is not None and b'"type":"assistant"' in line:
                steps += len(CALL.findall(line))
                rows[-1][1] = min(now - open_since, LONGEST)
                if WORK.search(line) or steps >= STEPS:
                    open_since = None
    return rows, worked

def number(where):
    """The project's own number, or None when it wants no such line."""
    for folder in (Path(where), *Path(where).parents):
        try:
            value = json.loads((folder / ".claude" / "kit.json").read_text()).get("handoff", NUMBER)
            return None if value is False else value if type(value) is int and value > 0 else NUMBER
        except FileNotFoundError:
            pass
        except (OSError, ValueError, AttributeError):
            return NUMBER
        if (folder / ".git").exists():
            return NUMBER
    return NUMBER

def slow(transcript, most=NUMBER):
    """What makes this conversation too long, in a few words; empty when nothing does."""
    rows, after = compactions(transcript, most)
    if len(rows) < most // 2:
        return ""
    recent = rows[-LAST:]
    cost, spent = sum(r[1] for r in recent), sum(r[2] for r in recent[1:]) + after
    share = min(cost / spent, 1) if spent else 0
    if len(rows) >= most or len(recent) == LAST and share >= SHARE:
        return f"{len(rows)}{' or more' if len(rows) >= most else ''} compactions, and {share:.0%} of the time since the last {len(recent)} went into them and the way back"
    return ""

def written(session):
    """The folder of the handoff this conversation wrote, or None."""
    try:
        folder = Path((WRITTEN / re.sub(r"[^A-Za-z0-9_-]", "_", session)).read_text().strip())
        return folder if (folder / "PROMPT.md").exists() else None
    except OSError:
        return None

def line(data):
    """The one line for the session, or an empty one."""
    if data.get("source") not in ("compact", "resume") or data.get("agent_id") or not os.path.exists(data.get("transcript_path") or ""):
        return ""
    most = number(data.get("cwd") or ".")
    why = slow(data["transcript_path"], most) if most else ""
    if not why:
        return ""
    folder = written(data.get("session_id") or "")
    if folder:
        return (f"This conversation is long ({why}). Its handoff is in {folder}: bring it up to date at the end of the piece in hand and give the person "
                "its prompt, so the next piece starts in a fresh session")
    return (f"This conversation is long ({why}): a handoff is due. Stop nothing and leave nothing half done. Go on with the piece in hand, write the handoff "
            "in the waits with the kit:handoff skill, and at the end of that piece give the person the prompt for a fresh session")

if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    print(slow(sys.argv[1]) or f"not long: {len(compactions(sys.argv[1])[0])} compactions")
