#!/usr/bin/env python3
"""Where a ticket run's time and tokens went, read from the session transcripts.

  ship-metrics.py <KEY>                       every session that worked on the ticket, from the ship log's start time
  ship-metrics.py <session.jsonl> [since]     one transcript; since = UTC time such as 2026-12-02T20:16

Run it from the project's folder. It reads the transcripts Claude Code keeps for that folder and the
ticket's ship log (<project>/.claude/ship-ticket/runs/<KEY>/log.md, or <project>/.claude/worktrees/<KEY>.ship-log.md).
Other layouts: set SHIP_LOG to the log's path, SHIP_TRANSCRIPTS to the transcript folder. It sends nothing anywhere.

Prints: wall time, the lead's calls and tokens, compactions, who the run waited for, each agent type's
runs, and how many steps held one read command (reads that could have gone out together). An agent run is
counted for a ticket only when its brief names the ticket key. When several tickets share one session and
the same hours, the lead's figures cover all of them: say so beside the numbers.
Run it at the end of a ticket and paste the first lines under the ship log's "Timing" heading.
"""
import collections
import datetime as dt
import glob
import json
import os
import re
import sys



def project_root():
    """The git top level of the folder the script is run from, the main checkout when run inside a worktree."""
    here = os.getcwd()
    try:
        import subprocess
        common = subprocess.run(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
                                capture_output=True, text=True, cwd=here).stdout.strip()
        if common.endswith("/.git"):
            return common[:-5]
    except OSError:
        pass
    return here


ROOT = project_root()
PROJECTS = os.environ.get("SHIP_TRANSCRIPTS",
                          os.path.expanduser("~/.claude/projects/" + re.sub(r"[^A-Za-z0-9]", "-", ROOT)))
NOT_THE_OWNER = ("This session is being continued", "<local-command", "<command-", "[Image", "Base directory for this skill",
                 "<system-reminder>", "[SYSTEM NOTIFICATION", "Another Claude session sent", "<task-notification", "Caveat:")
UNTIL = None   # set from the ship log's last edit, so a later ticket in the same session is not counted
READ_ONE = re.compile(r"^\s*(cd [^;&]+(;|&&)\s*)?(sed -n|cat|grep|head|tail|ls|wc|awk)\b")


def ts(s):
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))


def text_of(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return " ".join(x.get("text", "") for x in content if isinstance(x, dict) and x.get("type") == "text")
    return ""


def read(path, since):
    for raw in open(path, errors="replace"):
        try:
            o = json.loads(raw)
        except ValueError:
            continue
        if "timestamp" in o and o.get("type") in ("user", "assistant") and (not since or o["timestamp"] >= since) \
                and (not UNTIL or o["timestamp"] <= UNTIL):
            yield o


def ran_the_skill(path):
    """True when the owner's /ship-ticket was loaded in this session (a transcript that only mentions the log is not a run)."""
    for raw in open(path, errors="replace"):
        if "skills/ship-ticket" not in raw or '"type":"user"' not in raw.replace(" ", ""):
            continue
        try:
            o = json.loads(raw)
        except ValueError:
            continue
        content = o.get("message", {}).get("content") if isinstance(o.get("message"), dict) else None
        if o.get("type") == "user" and not o.get("isSidechain") and text_of(content).lstrip().startswith("Base directory for this skill") \
                and "skills/ship-ticket" in text_of(content)[:200]:
            return True
    return False


def lead(files, since):
    calls, waits, marks = {}, collections.Counter(), []
    per_message = collections.defaultdict(list)
    compactions = 0
    context, at_compaction = 0, []
    first = last = prev = None
    for f in files:
        prev = None
        for o in read(f, since):
            if o.get("isSidechain"):
                continue
            t = ts(o["timestamp"])
            first, last = min(first or t, t), max(last or t, t)
            gap = max(0.0, (t - prev).total_seconds()) if prev else 0
            m = o.get("message", {})
            content = m.get("content")
            if o["type"] == "assistant":
                u = m.get("usage", {})
                context = (u.get("input_tokens", 0) + u.get("cache_read_input_tokens", 0) + u.get("cache_creation_input_tokens", 0)) or context
                calls[m.get("id") or o.get("uuid")] = (u.get("output_tokens", 0), u.get("cache_read_input_tokens", 0),
                                                       u.get("cache_creation_input_tokens", 0), u.get("input_tokens", 0))
                waits["model"] += gap if gap < 900 else 0
                uses = [x for x in content if isinstance(x, dict) and x.get("type") == "tool_use"] if isinstance(content, list) else []
                per_message[m.get("id") or o.get("uuid")].extend(uses)
                for x in uses:
                    name, inp = x["name"], x.get("input", {})
                    if name == "Skill":
                        marks.append((t, "skill " + str(inp.get("skill", ""))))
                    elif name == "Agent":
                        marks.append((t, "agent " + str(inp.get("subagent_type", "")) + ": " + str(inp.get("description", ""))[:50]))
                    elif name == "Bash" and inp.get("run_in_background"):
                        marks.append((t, "background: " + str(inp.get("description", ""))[:60]))
            else:
                if isinstance(content, list) and any(isinstance(x, dict) and x.get("type") == "tool_result" for x in content):
                    waits["tools"] += gap
                else:
                    txt = text_of(content)
                    if "continued from a previous conversation" in txt[:200]:
                        compactions += 1   # its minutes are not counted: the summary carries an unreliable time stamp
                        at_compaction.append(context)
                    elif "task-notification" in txt[:300] or "SYSTEM NOTIFICATION" in txt[:60]:
                        waits["agents and builds"] += gap
                    elif txt.strip() and not txt.lstrip().startswith(NOT_THE_OWNER):
                        waits["the owner"] += gap
            prev = t
    single_reads = sum(1 for uses in per_message.values() if len(uses) == 1 and (
        uses[0]["name"] == "Read" or
        (uses[0]["name"] == "Bash" and READ_ONE.match(uses[0].get("input", {}).get("command", "")))))
    near = sorted(at_compaction)[len(at_compaction) * 3 // 4] // 1000 if at_compaction else 0   # the usual size at a full-window compaction
    return calls, waits, marks, compactions, single_reads, first, last, near


def agents(files, since, key=None):
    by = collections.defaultdict(lambda: [0, 0.0, {}])
    for f in files:
        for meta in glob.glob(f[:-6] + "/subagents/*.meta.json"):
            path = meta.replace(".meta.json", ".jsonl")
            if not os.path.exists(path):
                continue
            kind = json.load(open(meta)).get("agentType", "?")
            active, prev, seen = 0.0, None, {}
            n = 0
            named = key is None
            for o in read(path, since):
                if not named and n < 3 and o["type"] == "user" and key in text_of(o.get("message", {}).get("content")):
                    named = True
                t = ts(o["timestamp"])
                if prev and (t - prev).total_seconds() < 600:
                    active += (t - prev).total_seconds()
                prev = t
                n += 1
                if o["type"] == "assistant":
                    m = o.get("message", {})
                    u = m.get("usage", {})
                    seen[m.get("id") or o.get("uuid")] = (u.get("output_tokens", 0), u.get("cache_read_input_tokens", 0))
            if n and named:
                by[kind][0] += 1
                by[kind][1] += active
                by[kind][2].update(seen)
    return by


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    arg, since = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else None)
    if arg.endswith(".jsonl"):
        files, title = [arg], os.path.basename(arg)[:8]
    else:
        log = os.environ.get("SHIP_LOG", os.path.join(ROOT, ".claude", "worktrees", arg + ".ship-log.md"))
        if not os.path.exists(log) and os.path.exists(os.path.join(ROOT, ".claude", "ship-ticket", "runs", arg, "log.md")):
            log = os.path.join(ROOT, ".claude", "ship-ticket", "runs", arg, "log.md")
        head = open(log).read(600) if os.path.exists(log) else ""
        started = re.search(r"Started: (\d{4}-\d\d-\d\d \d\d:\d\d)", head)
        if started and not since:
            local = dt.datetime.strptime(started.group(1), "%Y-%m-%d %H:%M").astimezone()
            since = local.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M")
        if os.path.exists(log):
            global UNTIL
            edited = dt.datetime.fromtimestamp(os.path.getmtime(log) + 600).astimezone(dt.timezone.utc)
            UNTIL = edited.strftime("%Y-%m-%dT%H:%M")
        needle = os.path.basename(log) if os.path.basename(log) != "log.md" else "/".join(log.split("/")[-2:])
        files = [f for f in sorted(glob.glob(PROJECTS + "/*.jsonl"), key=os.path.getmtime)[-40:]
                 if needle in open(f, errors="replace").read() and ran_the_skill(f)]
        title = arg
    if not files:
        print("no transcript found for " + arg)
        sys.exit(1)
    calls, waits, marks, compactions, single_reads, first, last, near = lead(files, since)
    if not calls:
        print("no lead activity found" + (" since " + since if since else ""))
        sys.exit(1)
    out, cached, written = (sum(v[i] for v in calls.values()) for i in (0, 1, 2))
    print(f"{title}: {first:%d %b %H:%M} to {last:%d %b %H:%M} UTC, {(last - first).total_seconds() / 3600:.1f} h, {len(files)} session(s)")
    print(f"Lead: {len(calls)} calls, {out / 1e6:.2f}M tokens written, {cached / 1e6:.0f}M cached tokens read "
          f"({cached / max(len(calls), 1) / 1000:.0f}K per call), {compactions} compactions ({100 * compactions / max(len(calls), 1):.1f} per 100 calls{', near ' + str(near) + 'K' if near else ''}), {single_reads} steps held one read command "
          f"({100 * single_reads // max(len(calls), 1)}%)")
    print("Waited for: " + ", ".join(f"{k} {v / 60:.0f} min" for k, v in waits.most_common()))
    for kind, (runs, active, seen) in sorted(agents(files, since, None if arg.endswith('.jsonl') else arg).items()):
        if not runs:
            continue
        print(f"Agent {kind}: {runs} runs, {active / 60:.0f} min active, {len(seen)} calls, "
              f"{sum(v[1] for v in seen.values()) / 1e6:.0f}M cached tokens read")
    for t, what in marks:
        print(f"  {t:%d %H:%M} {what}")


if __name__ == "__main__":
    main()
