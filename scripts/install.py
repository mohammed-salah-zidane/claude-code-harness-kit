#!/usr/bin/env python3
"""Installs the Claude Code harness kit: the plugin, read from this folder, one line in your CLAUDE.md, and the settings
you have not set yourself.

  ./install.sh --dry-run          show the plan, change nothing
  ./install.sh                    show the plan, ask, then install
  ./install.sh --model opus --plugins core

  --target DIR      use DIR instead of ~/.claude (a scratch folder, to try it)
  --dry-run         print the plan and stop
  --yes             do not ask before applying the plan
  --model NAME      set "model" in settings.json when it is not set yet
  --plugins SET     other people's plugins: none (default), core, all, or a list such as swift-lsp,atlassian
  --no-settings     leave settings.json alone
  --no-claude-md    leave CLAUDE.md alone

What it never does: overwrite or remove a file of yours, change a setting you already set, write a secret, or start an
MCP server. Files that an earlier version of this kit copied into ~/.claude move to the backup, because the plugin
brings them now. Before any write it backs up what it changes into <target>/backups/harness-kit-<time>/.
"""
import argparse
import json
import os
import shlex
import shutil
import subprocess
import sys
import time
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
HOOKS = ("guard_shell.py", "guard_common.py", "guard_files.py", "session_start.py", "builder_stop.py", "setup_stop.py", "test_setup.py")
OWN = "kit@harness-kit"
START, END = "<!-- claude-code-harness-kit:start -->", "<!-- claude-code-harness-kit:end -->"
OFFICIAL = "claude-plugins-official"
CORE = [f"{p}@{OFFICIAL}" for p in ("claude-md-management", "frontend-design", "playwright")]
ALL = CORE + [f"{p}@{OFFICIAL}" for p in ("swift-lsp", "atlassian", "cloudflare", "amplitude")] + ["firebase@firebase"]
MARKETS = {OFFICIAL: f"anthropics/{OFFICIAL}", "firebase": "firebase/firebase-tools"}

def out(*args, env=None):
    try:
        r = subprocess.run(args, capture_output=True, text=True, env=env)
        return r.stdout if r.returncode == 0 else ""
    except OSError:
        return ""

def data(path):
    """A settings file as a dictionary; stops when it cannot be read, before anything is changed."""
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text())
    except ValueError as e:
        sys.exit(f"{path} is not valid JSON ({e}); fix it first, nothing was changed")

def import_line():
    home = Path.home()
    path = f"~/{KIT.relative_to(home)}" if KIT.is_relative_to(home) else str(KIT)
    return f"@{path}/kit/global-CLAUDE.md".replace(" ", "\\ ")

def wanted(names):
    if names in ("none", "core", "all"):
        return {"none": [], "core": CORE, "all": ALL}[names]
    return [n if "@" in n else "firebase@firebase" if n == "firebase" else f"{n}@{OFFICIAL}" for n in names.split(",") if n]

def listed(*args, env):
    """What `claude plugin … list` knows, as entries; none when it cannot say, and then a command is run once too often."""
    try:
        return json.loads(out("claude", "plugin", *args, "list", "--json", env=env))
    except ValueError:
        return []

def plugins(others, env):
    """The `claude` commands to run, and a line for each plugin that is there already."""
    markets = {m.get("name"): m for m in listed("marketplace", env=env)}
    installed = listed(env=env)
    run, lines = [], []
    if "harness-kit" not in markets:
        run.append(["claude", "plugin", "marketplace", "add", str(KIT)])
    elif Path(markets["harness-kit"].get("path") or "/").resolve() != KIT:
        known = markets["harness-kit"]
        lines.append(f"WARN     the plugin is read from {known.get('path') or known.get('repo') or known.get('url') or 'another place'}, not from this folder, so a "
                     "`git pull` here updates only the rules; to change that, run `claude plugin marketplace remove harness-kit` and install again")
    # Only a kit that is on for every project may take the place of the guards an earlier version copied.
    kit = next((p for p in installed if p.get("id") == OWN and p.get("scope") == "user"), None)
    if kit and kit.get("enabled"):
        lines.append(f"same     plugin {OWN}")
    else:
        run.append(["claude", "plugin", "enable" if kit else "install", OWN, "--scope", "user"])
    for name in others:
        market = name.split("@")[1]
        if any(p.get("id") == name for p in installed):
            lines.append(f"same     plugin {name}")
            continue
        add = ["claude", "plugin", "marketplace", "add", MARKETS.get(market, "")]
        if market in MARKETS and market not in markets and add not in run:
            run.append(add)
        run.append(["claude", "plugin", "install", name])
    return run, lines

def old_copies(target):
    """(files and folders an earlier version of the kit copied, the ones the person changed since)"""
    history = {line.split()[0] for line in out("git", "-C", str(KIT), "rev-list", "--objects", "--all", "--", "kit", "templates").splitlines()}
    def ours(path):
        files = [path] if path.is_file() else [p for p in path.rglob("*") if p.is_file() and "__pycache__" not in p.parts and p.name != ".DS_Store"]
        return bool(files) and all(out("git", "hash-object", "--no-filters", str(p)).strip() in history for p in files)
    names = [f"agents/{p.name}" for p in (KIT / "kit" / "agents").glob("*.md")]
    names += [f"bin/{p.name}" for p in (KIT / "kit" / "bin").iterdir() if p.is_file()]
    names += [f"skills/{p.name}" for p in (KIT / "kit" / "skills").iterdir() if p.is_dir()]
    names += [f"output-styles/{p.name}" for p in (KIT / "kit" / "output-styles").glob("*.md")]
    names += [f"hooks/{name}" for name in HOOKS]
    found = [target / n for n in sorted(names) if (target / n).exists() and not (target / n).is_symlink()]
    moved = [p for p in found if ours(p)]
    changed = [p for p in found if p not in moved]
    if target / "hooks" / "guard_shell.py" in changed:  # it reads this file
        moved = [p for p in moved if p.name != "guard_common.py"]
    return moved, changed

def called(command):
    """The files a hook's command names."""
    try:
        return {Path(os.path.expandvars(os.path.expanduser(word))).resolve() for word in shlex.split(command) if "/" in word}
    except ValueError:
        return set()

def rules(text):
    """(the new CLAUDE.md, what happens to it); None when nothing changes."""
    block = f"{START}\n{import_line()}\n{END}"
    if START in text and END in text:
        new = text[:text.index(START)] + block + text[text.index(END) + len(END):]
        return (new, "update   CLAUDE.md: the kit's block reads the rules from this folder now") if new != text else (None, "same     CLAUDE.md")
    if "/kit/global-CLAUDE.md" in text:
        return None, "same     CLAUDE.md"
    own = {line for line in text.splitlines() if line.startswith("## ")}
    clash = [line for line in (KIT / "kit" / "global-CLAUDE.md").read_text().splitlines() if line in own]
    if clash:
        return None, f"KEEP     CLAUDE.md: it already has {', '.join(clash)}; put `{import_line()}` in it by hand, in place of the same sections"
    return (text.rstrip() + "\n\n" if text.strip() else "") + block + "\n", "add      CLAUDE.md: one line that reads the kit's rules"

def settings(cur, model, skills, target, gone):
    """(whether anything changed, what is said about each key). Adds only what is missing, and takes out the entries of the
    hooks an earlier version registered here."""
    lines, before = [], json.dumps(cur)
    for key, value in json.loads((KIT / "templates" / "settings" / "global-settings.json").read_text()).items():
        if key == "model":
            if model and key not in cur:
                cur[key] = model
                lines.append(f"add      settings model = {model!r}")
            elif key not in cur:
                lines.append("note     settings model is not set: pass --model to set it")
            elif model and cur[key] != model:
                lines.append(f"kept     settings model = {cur[key]!r} (you asked for {model!r}; change it yourself if you mean it)")
        elif key == "env":
            for k, v in value.items():
                if k not in cur.setdefault("env", {}):
                    cur["env"][k] = v
                    lines.append(f"add      settings env.{k} = {v!r}")
                elif cur["env"][k] != v:
                    lines.append(f"kept     settings env.{k} = {cur['env'][k]!r} (kit: {v!r})")
        elif key == "permissions":
            for k, items in value.items():
                have = cur.setdefault("permissions", {}).setdefault(k, [])
                for item in [i for i in items if i not in have]:
                    have.append(item)
                    lines.append(f"add      settings permissions.{k} += {item!r}")
        elif key == "skillListingBudgetFraction" and key not in cur and skills <= 40:
            lines.append(f"skip     settings {key}: {skills} personal skills, under about 40, so the default is enough")
        elif key not in cur:
            cur[key] = value
            lines.append(f"add      settings {key} = {value!r}")
        elif cur[key] != value:
            lines.append(f"kept     settings {key} = {cur[key]!r} (kit: {value!r})")
    if cur.get("outputStyle") == "Concise" and "output-styles/Concise.md" in gone:
        cur["outputStyle"] = "kit:Concise"
        lines.append("update   settings outputStyle = 'kit:Concise', the same style from the plugin")
    for event, groups in list(cur.get("hooks", {}).items()):
        for group in groups:
            mine = [h for h in group.get("hooks", []) if called(h.get("command", "")) & {(target / g).resolve() for g in gone if g.startswith("hooks/")}]
            for h in mine:
                group["hooks"].remove(h)
                lines.append(f"remove   settings hooks.{event}: {h['command']}, which the plugin registers")
        cur["hooks"][event] = [g for g in groups if g.get("hooks")]
        if not cur["hooks"][event]:
            del cur["hooks"][event]
    if "hooks" in cur and not cur["hooks"]:
        del cur["hooks"]
    if cur.get("env", {}).get("ENABLE_TOOL_SEARCH") == "auto":
        lines.append("WARN     env.ENABLE_TOOL_SEARCH=auto loads every MCP tool definition up front when few servers are connected; remove it")
    if "advisorModel" in cur:
        lines.append(f"WARN     settings advisorModel = {cur['advisorModel']!r}: the kit's rules never consult the advisor, because each call re-reads the whole conversation; remove it if you agree")
    if "CLAUDE_CODE_SUBAGENT_MODEL" in cur.get("env", {}):
        lines.append("WARN     env.CLAUDE_CODE_SUBAGENT_MODEL also lowers the model of /code-review's reviewers")
    top = cur.get("autoCompactWindow")
    for name, saved in (cur.get("modelSettings") or {}).items():
        window = saved.get("autoCompactWindow") if isinstance(saved, dict) else None
        if window == "auto" or (isinstance(window, int) and isinstance(top, int) and window > top):
            lines.append(f"WARN     modelSettings.{name}.autoCompactWindow = {window!r} wins over the top-level {top!r} for that model; set it to {top!r} or remove it")
    return json.dumps(cur) != before, lines or ["same     settings.json"]

def write(path, text):
    path = path.resolve()  # a link into somebody's own folder stays a link
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + ".harness-kit.tmp")
    temp.write_text(text)
    os.replace(temp, path)

def main():
    p = argparse.ArgumentParser(usage=__doc__, add_help=False)
    p.add_argument("--target", type=Path, default=Path.home() / ".claude")
    p.add_argument("--model", default="")
    p.add_argument("--plugins", default="none")
    for flag in ("--dry-run", "--yes", "--no-settings", "--no-claude-md"):
        p.add_argument(flag, action="store_true")
    if {"-h", "--help"} & set(sys.argv[1:]):
        print(__doc__)
        return 0
    a = p.parse_args()
    if not shutil.which("claude"):
        sys.exit("The claude command is not on PATH: install Claude Code first.")
    target = a.target.expanduser().resolve()
    own = target == (Path.home() / ".claude").resolve()
    env = dict(os.environ) if own else {**os.environ, "CLAUDE_CONFIG_DIR": str(target)}

    run, plan = plugins(wanted(a.plugins), env)
    moved, changed = old_copies(target)
    file = target / "settings.json"
    conf, new_settings = data(file), False
    if a.no_settings and conf.get("outputStyle") == "Concise" and any(m.name == "Concise.md" for m in moved):
        moved = [m for m in moved if m.name != "Concise.md"]
        plan.append("KEEP     output-styles/Concise.md: settings.json names it, and --no-settings leaves that alone; the plugin's is called kit:Concise")
    if a.no_settings and any(m.parent.name == "hooks" for m in moved):
        moved = [m for m in moved if m.parent.name != "hooks"]
        plan.append("KEEP     hooks/: settings.json calls them, and --no-settings leaves it alone; until you take those entries out, each guard runs twice")
    gone = {str(m.relative_to(target)) for m in moved}
    plan += [f"move     {m.relative_to(target)} to the backup: an earlier version of the kit copied it, the plugin brings it now" for m in moved]
    plan += [f"KEEP     {c.relative_to(target)}: it differs from every version of the kit's, so it stays beside the plugin's own" for c in changed]
    page, new_page = target / "CLAUDE.md", None
    if not a.no_claude_md:
        new_page, line = rules(page.read_text() if page.exists() else "")
        plan.append(line)
    if not a.no_settings:
        skills = len([s for s in target.glob("skills/*/SKILL.md") if f"skills/{s.parent.name}" not in gone])
        new_settings, lines = settings(conf, a.model, skills, target, gone)
        plan += lines
    print(f"Claude Code harness kit, {KIT} -> {target}\n")
    print("\n".join(plan + [f"run      {' '.join(c)}" for c in run]) + "\n")
    if not (run or moved or new_page or new_settings):
        print("Nothing to add or update.")
        return 0
    if a.dry_run:
        print("Dry run: nothing changed.")
        return 0
    if not a.yes:
        if not sys.stdin.isatty():
            sys.exit("Not a terminal: run again with --yes to apply, or --dry-run to look only.")
        if input("Apply this plan? [y/N] ").strip().lower() not in ("y", "yes"):
            print("Nothing changed.")
            return 0

    stamp = target / "backups" / f"harness-kit-{time.strftime('%Y%m%d-%H%M%S')}"
    backup = next(p for p in (stamp, *(stamp.with_name(f"{stamp.name}-{n}") for n in range(2, 99))) if not p.exists())
    backup.mkdir(parents=True)
    for f in (file, page):
        if f.exists():
            shutil.copy2(f, backup / f.name)
    (backup / "RESTORE.md").write_text(
        "# Undo this install\n\n"
        "- settings.json and CLAUDE.md as they were are in this folder, when they existed: copy them back.\n"
        "- A folder here (agents, bin, hooks, skills, output-styles) holds what moved out of the same folder above: move it back.\n"
        "- The plugin: `claude plugin uninstall kit@harness-kit`, then `claude plugin marketplace remove harness-kit`.\n"
        "- `kit`, and the links in `bin`, only point at the plugin: remove them.\n")
    # The plugin comes first and must have worked: nothing old leaves before the new guards are there.
    for command in run:
        print(f"> {' '.join(command)}", flush=True)
        if subprocess.run(command, env=env).returncode:
            if str(KIT) in command or OWN in command:
                sys.exit("The plugin did not install, so nothing else was changed.")
            print("  failed: run it yourself, or open /plugin in Claude Code")
    if new_page:
        write(page, new_page)
    for m in moved:
        to = backup / m.relative_to(target)
        to.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(m, to)
    if new_settings:
        # `claude plugin install` wrote its own keys into the file since it was read
        latest = data(file)
        settings(latest, a.model, skills, target, gone)
        write(file, json.dumps(latest, indent=2, ensure_ascii=False) + "\n")
    if own:
        subprocess.run([sys.executable, KIT / "kit" / "hooks" / "session_start.py", "--links"])
    print(f"\nDone. Backup and undo steps: {backup}\nNext:\n"
          "  1. Restart every open Claude Code session: one that was open keeps no guards and no agents of the kit until then.\n"
          "  2. Run /context to see what loads at start-up.\n"
          "  3. MCP servers and third-party skills are not installed by this script: docs/original-setup.md lists each, with the command to add it.\n"
          "  4. In each project, the first /ship-ticket, /ship-design or /release-notes run writes that project's profile with you.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
