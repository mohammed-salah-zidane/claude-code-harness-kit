#!/usr/bin/env python3
"""Stop: a session that changed a shared setup file does not end its turn while the copies of the setup differ.
It says so once; `sync-setup` copies the change, or names the question for the owner."""
import json
import os
import subprocess
import sys
from pathlib import Path

HOME = Path(os.environ.get("SETUP_HOME") or Path.home() / ".claude")

def main():
    data = json.load(sys.stdin)
    script, listed = HOME / "bin" / "sync-setup", HOME / "sync-setup.json"
    log = Path(data.get("transcript_path") or "/nonexistent")
    if data.get("stop_hook_active") or not script.exists() or not listed.exists() or not log.exists():
        return
    r = subprocess.run([str(script), "check"], capture_output=True, text=True, timeout=20)
    if r.returncode != 1:
        return
    # Linux keeps no birth date for a file; the path in the transcript then decides alone
    conf, began, text = json.loads(listed.read_text()), getattr(log.stat(), "st_birthtime", 0), None
    for line in r.stdout.splitlines():
        for copy, where in conf["files"].get(line.split(": ")[0], {}).items():
            path = Path(os.path.expanduser(conf["copies"][copy]["root"])) / where
            if path.exists() and path.stat().st_mtime > began:
                text = text if text is not None else log.read_text(errors="replace")
                if where in text:
                    print(json.dumps({"decision": "block", "reason":
                                      f"The copies of the shared setup differ:\n{r.stdout.strip()}\nRun `{script}`, commit the copies the way their "
                                      "projects ask, and end the turn. Where it names a question, put that to the owner instead."}))
                    return

try:
    main()
except Exception:  # never keeps a session from ending
    pass
