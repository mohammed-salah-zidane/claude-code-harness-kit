#!/usr/bin/env bash
# Install the Claude Code harness kit into ~/.claude, or into another folder with --target.
#
#   ./install.sh --dry-run                 show the plan, change nothing
#   ./install.sh                           show the plan, ask, then install
#   ./install.sh --model opus --plugins core
#
# Options
#   --target DIR       install into DIR instead of ~/.claude (use a scratch folder to try it)
#   --dry-run          print the plan and stop
#   --yes              do not ask before applying the plan
#   --model NAME       set "model" in settings.json when it is not set yet
#   --plugins SET      none (default), core, all, or a comma list such as swift-lsp,atlassian
#   --no-settings      leave settings.json alone
#   --no-claude-md     leave CLAUDE.md alone
#   --claude-json FILE where Claude Code lists your projects (default ~/.claude.json)
#   -h, --help         this text
#
# What it never does: overwrite a file that differs from the kit's, remove anything, change a
# setting you already set, write a secret, or run an MCP server command. Before any write it backs up
# what it changes into <target>/backups/harness-kit-<time>/, with a list of what it added.
set -euo pipefail

KIT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TARGET="$HOME/.claude"
CLAUDE_JSON="$HOME/.claude.json"
DRY=0 YES=0 MODEL="" PLUGINS="none" DO_SETTINGS=1 DO_CLAUDEMD=1

usage() { sed -n '2,21p' "$0" | sed 's/^# \{0,1\}//'; }

while [ $# -gt 0 ]; do
  case "$1" in
    --target) TARGET="${2:?--target needs a folder}"; shift 2 ;;
    --dry-run) DRY=1; shift ;;
    --yes) YES=1; shift ;;
    --model) MODEL="${2:?--model needs a name}"; shift 2 ;;
    --plugins) PLUGINS="${2:?--plugins needs none, core, all or a list}"; shift 2 ;;
    --no-settings) DO_SETTINGS=0; shift ;;
    --no-claude-md) DO_CLAUDEMD=0; shift ;;
    --claude-json) CLAUDE_JSON="${2:?--claude-json needs a file}"; shift 2 ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Unknown option: $1" >&2; usage >&2; exit 2 ;;
  esac
done

command -v python3 >/dev/null || { echo "python3 is required (settings merge and the skills' scripts)." >&2; exit 1; }

# Plugins: name@marketplace. "core" is useful in any project; the rest depend on your stack and services.
CORE_PLUGINS="claude-md-management@claude-plugins-official frontend-design@claude-plugins-official playwright@claude-plugins-official"
ALL_PLUGINS="$CORE_PLUGINS swift-lsp@claude-plugins-official atlassian@claude-plugins-official cloudflare@claude-plugins-official amplitude@claude-plugins-official firebase@firebase"
case "$PLUGINS" in
  none) PLUGIN_LIST="" ;;
  core) PLUGIN_LIST="$CORE_PLUGINS" ;;
  all) PLUGIN_LIST="$ALL_PLUGINS" ;;
  *) PLUGIN_LIST=""
     for p in ${PLUGINS//,/ }; do
       case "$p" in *@*) PLUGIN_LIST="$PLUGIN_LIST $p" ;; firebase) PLUGIN_LIST="$PLUGIN_LIST firebase@firebase" ;; *) PLUGIN_LIST="$PLUGIN_LIST $p@claude-plugins-official" ;; esac
     done ;;
esac

STAMP="$(date +%Y%m%d-%H%M%S)"
BACKUP="$TARGET/backups/harness-kit-$STAMP"
MARK_START="<!-- claude-code-harness-kit:start -->"
MARK_END="<!-- claude-code-harness-kit:end -->"

# ---------- plan ----------
COPY_SRC=() COPY_DST=() PLAN=()
same() { diff -rq -x __pycache__ -x .DS_Store "$1" "$2" >/dev/null 2>&1; }

plan_item() { # src dst label
  local src="$1" dst="$2" label="$3"
  if [ ! -e "$dst" ]; then
    COPY_SRC+=("$src"); COPY_DST+=("$dst"); PLAN+=("add      $label")
  elif same "$src" "$dst"; then
    PLAN+=("same     $label")
  else
    PLAN+=("KEEP     $label: yours differs from the kit's, left as it is (compare: diff -r \"$src\" \"$dst\")")
  fi
}

# Skills a project already has under the same name: a personal skill would shadow them in that project.
project_collisions() { # skill name -> project paths, one per line
  [ -f "$CLAUDE_JSON" ] || return 0
  python3 - "$CLAUDE_JSON" "$1" <<'EOF' 2>/dev/null || true
import json, os, sys
try:
    projects = json.load(open(sys.argv[1])).get("projects", {})
except Exception:
    sys.exit(0)
for path in projects:
    if os.path.isfile(os.path.join(path, ".claude", "skills", sys.argv[2], "SKILL.md")):
        print(path)
EOF
}

for f in "$KIT"/kit/agents/*.md; do
  plan_item "$f" "$TARGET/agents/$(basename "$f")" "agents/$(basename "$f")"
done
for f in "$KIT"/kit/bin/* "$KIT"/kit/hooks/*.py; do
  label="$(basename "$(dirname "$f")")/$(basename "$f")"
  plan_item "$f" "$TARGET/$label" "$label"
done
plan_item "$KIT/templates/settings/clean-kinds.json" "$TARGET/clean-kinds.json" "clean-kinds.json (what clean may delete; nothing is approved yet)"
plan_item "$KIT/kit/output-styles/Concise.md" "$TARGET/output-styles/Concise.md" "output-styles/Concise.md"
for d in "$KIT"/kit/skills/*/; do
  name="$(basename "$d")"
  hits="$(project_collisions "$name")"
  if [ -n "$hits" ] && [ ! -e "$TARGET/skills/$name" ]; then
    PLAN+=("SKIP     skills/$name: these projects have their own, which a personal copy would shadow: $(echo $hits)")
    continue
  fi
  plan_item "${d%/}" "$TARGET/skills/$name" "skills/$name/"
done

# CLAUDE.md: the kit's sections go in one marked block, so a second run changes nothing.
CLAUDEMD="$TARGET/CLAUDE.md"
CLAUDEMD_ACTION="none"
if [ "$DO_CLAUDEMD" = 1 ]; then
  if [ ! -f "$CLAUDEMD" ]; then
    CLAUDEMD_ACTION="create"; PLAN+=("add      CLAUDE.md (the kit's global rules)")
  elif grep -qF "$MARK_START" "$CLAUDEMD"; then
    current="$(python3 - "$CLAUDEMD" "$MARK_START" "$MARK_END" <<'EOF'
import sys
s = open(sys.argv[1]).read()
a = s.index(sys.argv[2]) + len(sys.argv[2]); b = s.index(sys.argv[3])
print(s[a:b].strip())
EOF
)"
    if [ "$current" = "$(sed -n '/^## /,$p' "$KIT/kit/global-CLAUDE.md")" ]; then
      PLAN+=("same     CLAUDE.md block")
    else
      CLAUDEMD_ACTION="update"; PLAN+=("update   CLAUDE.md: the kit's marked block is replaced with this version (backed up first)")
    fi
  else
    clash="$(grep -E '^## ' "$KIT/kit/global-CLAUDE.md" | while read -r h; do grep -qxF "$h" "$CLAUDEMD" && echo "$h"; done | paste -sd ',' - || true)"
    if [ -n "$clash" ]; then
      PLAN+=("KEEP     CLAUDE.md: it already has $clash; merge kit/global-CLAUDE.md by hand")
    else
      CLAUDEMD_ACTION="append"; PLAN+=("append   CLAUDE.md: the kit's sections, in a marked block at the end")
    fi
  fi
fi

# settings.json: add missing keys only.
SETTINGS="$TARGET/settings.json"
merge_settings() { # mode: plan | apply
  python3 - "$KIT/templates/settings/global-settings.json" "$SETTINGS" "$MODEL" "$TARGET" "$1" "$SKILL_COUNT" <<'EOF'
import json, os, sys
tpl_path, dst, model, target, mode, skill_count = sys.argv[1:7]
text = open(tpl_path).read()
if os.path.abspath(target) != os.path.expanduser("~/.claude"):
    text = text.replace("~/.claude/hooks/", os.path.abspath(target) + "/hooks/")
tpl = json.loads(text)
if os.path.exists(dst):
    try:
        cur = json.load(open(dst))
    except Exception as e:
        print(f"STOP     settings.json is not valid JSON ({e}); fix it first, nothing was changed"); sys.exit(3)
else:
    cur = {}
lines, changed = [], False
def note(s): lines.append(s)
for key, value in tpl.items():
    if key == "model":
        if key in cur:
            if model and cur[key] != model:
                note(f"kept     settings model = {cur[key]!r} (you asked for {model!r}; change it yourself if you mean it)")
        elif model:
            cur[key] = model; changed = True; note(f"add      settings model = {model!r}")
        else:
            note("note     settings model is not set: pass --model to set it")
    elif key == "hooks":
        hooks = cur.setdefault("hooks", {})
        for event, groups in value.items():
            have = hooks.setdefault(event, [])
            known = {h.get("command") for g in have for h in g.get("hooks", [])}
            for group in groups:
                for h in group["hooks"]:
                    if h["command"] not in known:
                        have.append({**({"matcher": group["matcher"]} if "matcher" in group else {}), "hooks": [h]})
                        changed = True; note(f"add      settings hooks.{event}: {os.path.basename(h['command'])}")
    elif key == "env":
        env = cur.setdefault("env", {})
        for k, v in value.items():
            if k not in env:
                env[k] = v; changed = True; note(f"add      settings env.{k} = {v!r}")
            elif env[k] != v:
                note(f"kept     settings env.{k} = {env[k]!r} (kit: {v!r})")
    elif key == "permissions":
        perms = cur.setdefault("permissions", {})
        for k, items in value.items():
            have = perms.setdefault(k, [])
            for item in items:
                if item not in have:
                    have.append(item); changed = True; note(f"add      settings permissions.{k} += {item!r}")
    elif key == "skillListingBudgetFraction" and key not in cur and int(skill_count) <= 40:
        note(f"skip     settings {key}: {skill_count} personal skills, under about 40, so the default cap is enough")
    elif key not in cur:
        cur[key] = value; changed = True; note(f"add      settings {key} = {value!r}")
    elif cur[key] != value:
        note(f"kept     settings {key} = {cur[key]!r} (kit: {value!r})")
if cur.get("env", {}).get("ENABLE_TOOL_SEARCH") == "auto":
    note("WARN     env.ENABLE_TOOL_SEARCH=auto loads every MCP tool definition up front when few servers are connected; remove it")
if "advisorModel" in cur:
    note(f"WARN     settings advisorModel = {cur['advisorModel']!r}: the kit's rules never consult the advisor (each call re-reads the whole conversation); remove it if you agree")
if "CLAUDE_CODE_SUBAGENT_MODEL" in cur.get("env", {}):
    note("WARN     env.CLAUDE_CODE_SUBAGENT_MODEL also lowers the model of /code-review's reviewers")
top = cur.get("autoCompactWindow")
for m, s in (cur.get("modelSettings") or {}).items():
    w = s.get("autoCompactWindow") if isinstance(s, dict) else None
    if w == "auto" or (isinstance(w, int) and isinstance(top, int) and w > top):
        note(f"WARN     modelSettings.{m}.autoCompactWindow = {w!r} wins over the top-level {top!r} for that model; set it to {top!r} or remove it")
if not lines:
    note("same     settings.json")
print("\n".join(lines))
if mode == "apply" and changed:
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    tmp = dst + ".harness-kit.tmp"
    with open(tmp, "w") as f:
        json.dump(cur, f, indent=2); f.write("\n")
    json.load(open(tmp))
    os.replace(tmp, dst)
EOF
}
SKILL_COUNT=0
if [ -d "$TARGET/skills" ]; then SKILL_COUNT=$(find "$TARGET/skills" -mindepth 2 -maxdepth 2 -name SKILL.md | wc -l | tr -d ' '); fi
for d in ${COPY_DST[@]+"${COPY_DST[@]}"}; do case "$d" in "$TARGET/skills/"*) SKILL_COUNT=$((SKILL_COUNT + 1)) ;; esac; done
SETTINGS_PLAN=""
if [ "$DO_SETTINGS" = 1 ]; then
  set +e; SETTINGS_PLAN="$(merge_settings plan)"; rc=$?; set -e
  if [ $rc -ne 0 ]; then echo "$SETTINGS_PLAN"; exit $rc; fi
fi

PLUGIN_CMDS=()
if [ -n "${PLUGIN_LIST// /}" ] && [ "$DRY" != 1 ] && [ "$TARGET" != "$HOME/.claude" ]; then
  echo "--plugins installs into your own Claude Code setup whatever --target says: run it without --target, or add --dry-run." >&2; exit 2
fi
if [ -n "${PLUGIN_LIST// /}" ]; then
  command -v claude >/dev/null || { echo "--plugins needs the claude command on PATH." >&2; exit 1; }
  markets="$(claude plugin marketplace list 2>/dev/null || true)"
  installed="$(claude plugin list 2>/dev/null || true)"
  echo "$markets" | grep -q "claude-plugins-official" || PLUGIN_CMDS+=("claude plugin marketplace add anthropics/claude-plugins-official")
  case "$PLUGIN_LIST" in *@firebase*) echo "$markets" | grep -qw "firebase" || PLUGIN_CMDS+=("claude plugin marketplace add firebase/firebase-tools") ;; esac
  for p in $PLUGIN_LIST; do
    if echo "$installed" | grep -qF "${p%@*}@"; then PLAN+=("same     plugin $p (installed)"); else PLUGIN_CMDS+=("claude plugin install $p"); fi
  done
fi

echo "Claude Code harness kit -> $TARGET"
echo
printf '%s\n' "${PLAN[@]}"
[ -n "$SETTINGS_PLAN" ] && echo "$SETTINGS_PLAN"
for c in ${PLUGIN_CMDS[@]+"${PLUGIN_CMDS[@]}"}; do echo "run      $c"; done
echo

changes=$(( ${#COPY_SRC[@]} + ${#PLUGIN_CMDS[@]} ))
[ "$CLAUDEMD_ACTION" != none ] && changes=$((changes + 1))
echo "$SETTINGS_PLAN" | grep -q '^add ' && changes=$((changes + 1))
if [ "$changes" -eq 0 ]; then echo "Nothing to add or update."; exit 0; fi

if [ "$DRY" = 1 ]; then echo "Dry run: nothing changed."; exit 0; fi

if [ "$YES" != 1 ]; then
  if [ -t 0 ]; then
    printf 'Apply this plan? [y/N] '; read -r answer
    case "$answer" in y|Y|yes) ;; *) echo "Nothing changed."; exit 0 ;; esac
  else
    echo "Not a terminal: run again with --yes to apply, or --dry-run to look only." >&2; exit 1
  fi
fi

# ---------- apply ----------
mkdir -p "$BACKUP"
: > "$BACKUP/ADDED.txt"
[ -f "$SETTINGS" ] && cp "$SETTINGS" "$BACKUP/settings.json"
[ -f "$CLAUDEMD" ] && cp "$CLAUDEMD" "$BACKUP/CLAUDE.md"

for i in "${!COPY_SRC[@]}"; do
  mkdir -p "$(dirname "${COPY_DST[$i]}")"
  cp -R "${COPY_SRC[$i]}" "${COPY_DST[$i]}"
  echo "${COPY_DST[$i]}" >> "$BACKUP/ADDED.txt"
done
chmod +x "$TARGET"/bin/* "$TARGET"/hooks/*.py 2>/dev/null || true
find "$TARGET/skills" -path '*/scripts/*' \( -name '*.py' -o -name '*.sh' \) -exec chmod +x {} + 2>/dev/null || true

case "$CLAUDEMD_ACTION" in
  create) { sed -n '1,/^## /p' "$KIT/kit/global-CLAUDE.md" | sed '$d'; echo "$MARK_START"; sed -n '/^## /,$p' "$KIT/kit/global-CLAUDE.md"; echo "$MARK_END"; } > "$CLAUDEMD" ;;
  append) { echo; echo "$MARK_START"; sed -n '/^## /,$p' "$KIT/kit/global-CLAUDE.md"; echo "$MARK_END"; } >> "$CLAUDEMD" ;;
  update) python3 - "$CLAUDEMD" "$MARK_START" "$MARK_END" "$KIT/kit/global-CLAUDE.md" <<'EOF'
import sys
p, start, end, src = sys.argv[1:5]
s = open(p).read()
body = open(src).read()
body = body[body.index("\n## ") + 1:] if "\n## " in body else body
a = s.index(start) + len(start); b = s.index(end)
open(p, "w").write(s[:a] + "\n" + body.rstrip("\n") + "\n" + s[b:])
EOF
  ;;
esac

[ "$DO_SETTINGS" = 1 ] && merge_settings apply >/dev/null

for c in ${PLUGIN_CMDS[@]+"${PLUGIN_CMDS[@]}"}; do
  echo "> $c"
  if ! $c; then echo "  failed: run it yourself, or open /plugin in Claude Code"; fi
done

cat > "$BACKUP/RESTORE.md" <<EOF
# Undo this install

- Files and folders the kit added are listed in ADDED.txt: remove each one.
- settings.json and CLAUDE.md as they were before are in this folder, when they existed: copy them back.
- A plugin it installed: claude plugin uninstall <name>@<marketplace>
EOF

echo
echo "Done. Backup and undo steps: $BACKUP"
echo "Next:"
echo "  1. Restart Claude Code, then run /context to see what loads at start-up."
echo "  2. MCP servers and third-party skills are not installed by this script: README.md lists each, with the command to add it."
echo "  3. In each project, the first /ship-ticket, /ship-design or /release-notes run writes that project's profile with you."
