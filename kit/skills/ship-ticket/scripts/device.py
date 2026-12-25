#!/usr/bin/env python3
"""One device helper for hand tests, the same commands on an iOS simulator and an Android emulator.

  device.py <target> <command> [args]

  target   an iOS simulator UDID, or an Android serial such as emulator-5554

  ready                         is the device booted, awake and unlocked; exit 3 = it needs a person
  tree [regex]                  the screen as text: kind | label | value | centre (passwords and emails masked)
  tap <label | id | @x,y>       tap the element with that text or accessibility id, or a point; prints the new screen once it stops changing
  wait <regex> [seconds]        until the screen shows it (default 10 s); on a timeout prints the screen, exit 1
  gone <regex> [seconds]        until the screen no longer shows it
  go <label | @x,y> <regex> [seconds]
                                tap, wait for the regex, print the new screen; tapped once more only when the screen did not change at all
  type <text>                   type into the focused field (never a password: see the project's test-account rules)
  shot <file.png>               save a screenshot
  launch <bundle id | package>  start the app        stop <bundle id | package>   end it
  open <url>                    a link into the app, for example the debug build's door to one screen
  play <file> <folder> [n,n]    a whole case list in one step: one line per case, the screen's text and a picture of each
                                failure in the folder. [n,n] plays only those cases again.

A case list is one command per line; a line with # starts a case, and every case opens its own screen:

  # 1 an expense is saved
  open myapp://add
  go "Amount" "Done"
  type 12.50
  go "Save" "12.50"
  shot 1-saved.png

A label matches an element whose text equals it (case ignored); when none does, the one element that contains it.
Every command keeps the device for this session for five minutes; another session is refused meanwhile.
Exit codes: 0 done, 1 not found or timed out, 2 wrong use, 3 the device needs a person, 4 another session uses the device.
DEVICE_TREE_FILE=<saved dump> reads the screen from a file instead of the device (for the self-test).
"""
import contextlib
import io
import json
import os
import re
import shlex
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

TAPPABLE = re.compile(r"Button|Cell|Link|Tab|Switch|Toggle|TextField|SearchField|MenuItem|Slider|Stepper|Picker", re.I)
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
TAP_SETTLE = float(os.environ.get("DEVICE_TAP_SETTLE", "0.4"))
POLL = 0.5
MAX_LINES = 70
HEAVY = Path(__file__).resolve().parents[3] / "bin" / "heavy"


def run(cmd, timeout=40):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired:
        return 124, "", "timed out: " + " ".join(cmd[:4])


def is_ios(target):
    return re.fullmatch(r"[0-9A-Fa-f]{8}(-[0-9A-Fa-f]{4}){3}-[0-9A-Fa-f]{12}", target) is not None


# ── reading the screen ──────────────────────────────────────────────────────────────────────────

def ios_elements(raw):
    data = json.loads(raw)
    out = []

    def walk(node):
        kind = node.get("type") or node.get("role_description") or ""
        label = node.get("AXLabel") or ""
        value = node.get("AXValue")
        value = "" if value is None else str(value)
        frame = node.get("frame") or {}
        if "Secure" in kind:
            value = "<masked>" if value else ""
        if label or value:
            out.append({
                "kind": kind, "label": label, "value": value, "id": node.get("AXUniqueId") or "",
                "x": int(frame.get("x", 0) + frame.get("width", 0) / 2),
                "y": int(frame.get("y", 0) + frame.get("height", 0) / 2),
                "flags": "",
            })
        for child in node.get("children") or []:
            walk(child)

    for root in data if isinstance(data, list) else [data]:
        walk(root)
    return out


def android_elements(raw):
    out = []
    for node in ET.fromstring(raw).iter("node"):
        text = node.get("text") or ""
        desc = node.get("content-desc") or ""
        cls = (node.get("class") or "").split(".")[-1]
        password = node.get("password") == "true"
        flags = "".join(mark for mark, key in (("F", "focused"), ("C", "clickable"), ("S", "selected"), ("K", "checked"))
                        if node.get(key) == "true") + ("P" if password else "")
        if not (text or desc or cls.endswith("EditText")):
            continue
        nums = list(map(int, re.findall(r"-?\d+", node.get("bounds") or "")))
        if len(nums) != 4:
            continue
        out.append({
            "kind": cls, "label": desc or text, "value": "<masked>" if password and text else (text if desc else ""),
            "id": (node.get("resource-id") or "").split("/")[-1],
            "x": (nums[0] + nums[2]) // 2, "y": (nums[1] + nums[3]) // 2, "flags": flags,
        })
    return out


def elements(target):
    saved = os.environ.get("DEVICE_TREE_FILE")
    if saved:
        raw = open(saved, encoding="utf-8", errors="replace").read()
        return ios_elements(raw) if raw.lstrip()[:1] in "[{" else android_elements(raw)
    if is_ios(target):
        code, out, err = run(["axe", "describe-ui", "--udid", target])
        if code != 0 or not out.strip():
            raise RuntimeError("axe describe-ui failed: " + (err or out).strip()[:200])
        return ios_elements(out)
    run(["adb", "-s", target, "shell", "uiautomator", "dump", "/sdcard/device-py.xml"])
    code, out, err = run(["adb", "-s", target, "exec-out", "cat", "/sdcard/device-py.xml"])
    if code != 0 or "<hierarchy" not in out:
        raise RuntimeError("uiautomator dump failed: " + (err or out).strip()[:200])
    return android_elements(out)


def line(e):
    label = EMAIL.sub("<email>", e["label"]).replace("\n", " ")[:80]
    value = EMAIL.sub("<email>", e["value"]).replace("\n", " ")[:50]
    extra = " ".join(x for x in (e["flags"], e["id"][:30]) if x)
    return f"{e['kind'][:16]:16} | {label} | {value} | @{e['x']},{e['y']}" + (f" | {extra}" if extra else "")


def show(els, pattern=None):
    rows = [line(e) for e in els]
    if pattern:
        rx = re.compile(pattern, re.I)
        rows = [r for r in rows if rx.search(r)]
    for r in rows[:MAX_LINES]:
        print(r)
    if len(rows) > MAX_LINES:
        print(f"… {len(rows) - MAX_LINES} more lines; narrow it with: tree <regex>")


def signature(els):
    return tuple((e["kind"], e["label"], e["value"], e["x"], e["y"]) for e in els)


# Amounts carry a true minus sign, narrow spaces and direction marks the person never types: match without them.
_FOLD = str.maketrans({"\u2212": "-", "\u00a0": " ", "\u202f": " ", "\u2009": " ",
                       "\u200e": None, "\u200f": None, "\u2066": None, "\u2067": None, "\u2068": None, "\u2069": None})


def fold(text):
    return text.translate(_FOLD)


def shown(els, pattern):
    rx = re.compile(fold(pattern), re.I)
    return [e for e in els if rx.search(fold(e["label"])) or rx.search(fold(e["value"]))]


def find(els, label):
    want = fold(label).strip().lower()
    placed = [e for e in els if e["x"] or e["y"]]
    by_id = [e for e in placed if e["id"] and e["id"].strip().lower() == want]
    exact = by_id or [e for e in placed if fold(e["label"]).strip().lower() == want or fold(e["value"]).strip().lower() == want]
    part = exact or [e for e in placed if want in fold(e["label"]).lower() or want in fold(e["value"]).lower()]
    if not part:
        return None, 0
    # Several elements often carry one label (a window, a heading, the button itself): take the one made to be tapped.
    tappable = [e for e in part if "C" in e["flags"] or TAPPABLE.search(e["kind"])]
    return (tappable or part)[0], len(part)


# ── acting ──────────────────────────────────────────────────────────────────────────────────────

def tap_point(target, x, y):
    if is_ios(target):
        code, _, _ = run(["axe", "touch", "-x", str(x), "-y", str(y), "--down", "--up", "--delay", "0.08", "--udid", target])
        if code != 0:
            code, _, err = run(["axe", "tap", "-x", str(x), "-y", str(y), "--tap-style", "physical",
                                "--post-delay", "1.5", "--udid", target])
            if code != 0:
                raise RuntimeError("tap failed: " + err.strip()[:200])
    else:
        code, _, err = run(["adb", "-s", target, "shell", "input", "tap", str(x), str(y)])
        if code != 0:
            raise RuntimeError("tap failed: " + err.strip()[:200])
    time.sleep(TAP_SETTLE)


def tap(target, what):
    point = re.fullmatch(r"@(\d+),(\d+)", what)
    if point:
        tap_point(target, int(point.group(1)), int(point.group(2)))
        return None
    els = elements(target)
    e, count = find(els, what)
    if not e:
        print(f"not on screen: {what!r}")
        show(els)
        sys.exit(1)
    if count > 1:
        print(f"note: {count} elements match {what!r}; tapped the one made to be tapped, at @{e['x']},{e['y']}")
    tap_point(target, e["x"], e["y"])
    return e


def wait(target, pattern, seconds, want_shown=True):
    deadline = time.time() + seconds
    els = []
    while True:
        try:
            els = elements(target)
        except RuntimeError:
            els = []
        hit = shown(els, pattern)
        if bool(hit) == want_shown:
            return True, els, hit
        if time.time() >= deadline:
            return False, els, hit
        time.sleep(POLL)


def swap_note():
    _, out, _ = run(["sysctl", "-n", "vm.swapusage"])
    used = re.search(r"used = ([\d.]+)M", out)
    if used and float(used.group(1)) > 20000:
        print(f"warn the Mac holds {float(used.group(1)) / 1024:.0f} GB in swap: devices and builds run slow. "
              "Keep at most two simulators and one emulator booted.")


def settled(target, seconds=3.0):
    """The screen once it has stopped changing: two equal reads in a row, or the last read after `seconds`."""
    deadline = time.time() + seconds
    last, els = None, []
    while True:
        try:
            els = elements(target)
        except RuntimeError:
            els = []
        sig = signature(els)
        if sig == last or time.time() >= deadline:
            return els
        last = sig
        time.sleep(0.4)


def ready(target):
    problems = 0
    swap_note()
    if is_ios(target):
        _, out, _ = run(["xcrun", "simctl", "list", "devices"])
        mine = [l for l in out.splitlines() if target in l]
        booted = [l for l in out.splitlines() if "(Booted)" in l]
        if not mine:
            print("FAIL no simulator with this UDID"); sys.exit(1)
        if "(Booted)" not in mine[0]:
            print("FAIL the simulator is not booted: xcrun simctl boot " + target); problems += 1
        else:
            print("ok   booted: " + mine[0].strip().split(" (")[0])
        if len(booted) > 2:
            print(f"warn {len(booted)} simulators are booted; under load taps do not land and results mislead. "
                  "Shut down the ones this run started and no longer needs.")
        sys.exit(1 if problems else 0)
    code, out, _ = run(["adb", "-s", target, "get-state"])
    if code != 0 or "device" not in out:
        print("FAIL the emulator is not connected: " + target); sys.exit(1)
    _, boot, _ = run(["adb", "-s", target, "shell", "getprop", "sys.boot_completed"])
    if boot.strip() != "1":
        print("FAIL the emulator has not finished booting"); sys.exit(1)
    # A system_server restart under load keeps sys.boot_completed but shows the boot animation and the keyguard again.
    _, anim, _ = run(["adb", "-s", target, "shell", "getprop", "init.svc.bootanim"])
    if anim.strip() == "running":
        print("FAIL the emulator is restarting its system (boot animation): wait, then run ready again"); sys.exit(1)
    _, svc, _ = run(["adb", "-s", target, "shell", "service", "check", "input"])
    if "not found" in svc:
        print("FAIL the input service is gone (host load): adb -s %s reboot" % target); sys.exit(1)
    run(["adb", "-s", target, "shell", "input", "keyevent", "KEYCODE_WAKEUP"])
    _, win, _ = run(["adb", "-s", target, "shell", "dumpsys", "window"])
    locked = re.search(r"mDreamingLockscreen=true|isStatusBarKeyguard=true|mShowingLockscreen=true|"
                       r"KeyguardShowing=true|isKeyguardShowing=true|mKeyguardShowing=true", win) is not None
    if locked:
        print("LOCKED the lock screen is up. Swipe it away (adb shell input swipe 600 2000 600 600); "
              "if it asks for a PIN or pattern, a person must unlock it.")
        sys.exit(3)
    print("ok   connected, booted, awake, unlocked")
    sys.exit(0)


def keep(target, minutes):
    """Two sessions on one device end each other's app: the first one keeps it."""
    if HEAVY.exists() and not os.environ.get("DEVICE_TREE_FILE"):
        p = subprocess.run([str(HEAVY), "--hold", target, str(minutes)], capture_output=True, text=True)
        if p.returncode == 4:
            print("BUSY " + p.stderr.strip().replace("heavy: ", ""))
            sys.exit(4)


def play(target, path, folder, only=""):
    cases = []
    for raw in open(path, encoding="utf-8"):
        if raw.startswith("#"):
            cases.append((raw.lstrip("# ").strip(), []))
        elif raw.strip() and cases:
            cases[-1][1].append(raw.strip())
        elif raw.strip():
            print("the list starts with a case: # 1 what it proves")
            sys.exit(2)
    os.makedirs(folder, exist_ok=True)
    wanted, failed, ran = {n for n in only.split(",") if n}, 0, 0
    for number, (name, steps) in enumerate(cases, 1):
        if wanted and str(number) not in wanted:
            continue
        keep(target, 10)
        began, ran, step, said = time.time(), ran + 1, "no steps", io.StringIO("the case has no steps")
        for step in steps:
            said = io.StringIO()
            try:
                words = shlex.split(step)
                if words[0] == "shot" and len(words) == 2:
                    words[1] = os.path.join(folder, words[1])
                with contextlib.redirect_stdout(said):
                    code = act(target, words[0], words[1:])
            except SystemExit as stop:
                code = stop.code
            except Exception as error:  # a cut-off screen, a tool that hangs: this case failed, the others go on
                said.write(f"{type(error).__name__}: {error}")
                code = 1
            if code:
                break
        if steps and not code:
            print(f"PASS {number:>2} {name}  ({time.time() - began:.0f} s)", flush=True)
            continue
        failed += 1
        note = os.path.join(folder, f"fail-{number}")
        with open(note + ".txt", "w", encoding="utf-8") as f:
            f.write(f"{name}\nstep: {step}\n\n{said.getvalue()}\n")
        with contextlib.redirect_stdout(io.StringIO()), contextlib.suppress(Exception, SystemExit):
            act(target, "shot", [note + ".png"])
        print(f"FAIL {number:>2} {name}  at: {step}  ({said.getvalue().strip().splitlines()[0][:120] if said.getvalue().strip() else 'no answer'})  {note}.txt", flush=True)
    print(f"{ran - failed} of {ran} cases passed" + ("" if ran else ": the list has no such case"))
    return 1 if failed or not ran else 0


def main():
    if len(sys.argv) < 3 or sys.argv[1] in ("-h", "--help"):
        print(__doc__)
        sys.exit(2)
    target, cmd, args = sys.argv[1], sys.argv[2], sys.argv[3:]
    keep(target, 5)
    if cmd == "play" and len(args) in (2, 3):
        sys.exit(play(target, *args))
    sys.exit(act(target, cmd, args))


def act(target, cmd, args):
    try:
        if cmd == "ready":
            ready(target)
        elif cmd == "tree":
            show(elements(target), args[0] if args else None)
        elif cmd == "tap" and args:
            e = tap(target, args[0])
            print("tapped " + (line(e) if e else args[0]))
            if not os.environ.get("DEVICE_TREE_FILE"):
                show(settled(target))   # the new screen, so no separate `tree` step is needed
        elif cmd in ("wait", "gone") and args:
            seconds = float(args[1]) if len(args) > 1 else 10
            ok, els, hit = wait(target, args[0], seconds, want_shown=(cmd == "wait"))
            if ok:
                print(("shown: " + line(hit[0])) if cmd == "wait" else f"gone: {args[0]}")
            else:
                print(f"TIMEOUT after {seconds:g} s: {args[0]!r} " + ("is not on screen" if cmd == "wait" else "is still on screen"))
                show(els)
                sys.exit(1)
        elif cmd == "go" and len(args) >= 2:
            seconds = float(args[2]) if len(args) > 2 else 10
            before = signature(elements(target))
            tap(target, args[0])
            ok, els, hit = wait(target, args[1], seconds)
            # A tap that landed changes something. Only a screen that is exactly as it was is tapped again,
            # so a Save, Buy or Delete that did land is never sent twice.
            if not ok and signature(els) == before:
                print("retried: the screen did not change, the first tap did not land")
                tap(target, args[0])
                ok, els, hit = wait(target, args[1], seconds)
            if not ok:
                print(f"TIMEOUT after {seconds:g} s: tapped {args[0]!r}, {args[1]!r} did not show")
                show(els)
                sys.exit(1)
            print("shown: " + line(hit[0]))
            show(els)
        elif cmd == "type" and args:
            if is_ios(target):
                code, _, err = run(["axe", "type", args[0], "--udid", target])
            else:
                # adb joins its arguments into one line for the device's shell: quote it, or an apostrophe ends the command.
                code, _, err = run(["adb", "-s", target, "shell", "input", "text", shlex.quote(args[0].replace(" ", "%s"))])
            if code != 0:
                raise RuntimeError("type failed: " + err.strip()[:200])
            print("typed")
        elif cmd == "shot" and args:
            path = os.path.abspath(args[0])
            os.makedirs(os.path.dirname(path), exist_ok=True)
            if is_ios(target):
                code, _, err = run(["xcrun", "simctl", "io", target, "screenshot", path])
            else:
                with open(path, "wb") as f:
                    p = subprocess.run(["adb", "-s", target, "exec-out", "screencap", "-p"], stdout=f, timeout=40)
                code, err = p.returncode, ""
            if code != 0 or not os.path.getsize(path):
                raise RuntimeError("screenshot failed: " + err.strip()[:200])
            print("saved " + path)
        elif cmd == "launch" and args:
            if is_ios(target):
                code, out, err = run(["xcrun", "simctl", "launch", target, args[0]])
            else:
                # A debug build can carry a second launcher (LeakCanary's); monkey may open that one.
                # Under host load the query can come back empty: ask twice before falling back to monkey.
                comps = []
                for _ in range(2):
                    _, found, _ = run(["adb", "-s", target, "shell", "cmd", "package", "query-activities", "--brief",
                                       "-a", "android.intent.action.MAIN", "-c", "android.intent.category.LAUNCHER", args[0]])
                    comps = [c for c in re.findall(r"^\s*(" + re.escape(args[0]) + r"/[\w.$]+)\s*$", found, re.M)
                             if "leakcanary" not in c.lower()]
                    if comps:
                        break
                    time.sleep(2)
                if comps:
                    code, out, err = run(["adb", "-s", target, "shell", "am", "start", "-n", comps[0]])
                else:
                    code, out, err = run(["adb", "-s", target, "shell", "monkey", "-p", args[0], "--pct-syskeys", "0", "-c",
                                          "android.intent.category.LAUNCHER", "1"])
            print("launched" if code == 0 else "launch failed: " + (err or out).strip()[:200])
            return 0 if code == 0 else 1
        elif cmd == "open" and args:
            if is_ios(target):
                code, out, err = run(["xcrun", "simctl", "openurl", target, args[0]])
            else:
                code, out, err = run(["adb", "-s", target, "shell", "am", "start", "-W", "-a", "android.intent.action.VIEW", "-d", shlex.quote(args[0])])
                code = code or int(re.search(r"(?m)^Error", out + err) is not None)
            print("opened" if code == 0 else "open failed: " + (err or out).strip()[:200])
            return 0 if code == 0 else 1
        elif cmd == "stop" and args:
            if is_ios(target):
                run(["xcrun", "simctl", "terminate", target, args[0]])
            else:
                run(["adb", "-s", target, "shell", "am", "force-stop", args[0]])
            print("stopped")
        else:
            print(__doc__)
            sys.exit(2)
    except RuntimeError as error:
        print("ERROR " + str(error))
        return 1
    return 0


if __name__ == "__main__":
    main()
