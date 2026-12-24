# Settings

Merge these into your own files. Do not replace a file with them.

## `global-settings.json` goes into `~/.claude/settings.json`

| Key | Value | Why |
|---|---|---|
| `model` | Your choice | A strong main model at `high` effort. The strongest model is used once, for the second look at the plan of a big module, not as `advisorModel`: each advisor call re-reads the whole conversation. |
| `effortLevel` | `high` | `xhigh` on every model was one of the measured costs. The models' own default is `medium`. A level saved per model under `modelSettings` wins over this key, so set those too. |
| `autoCompactWindow` | `400000` | Without it a 1M-context model compacts near 967k, and every turn of a long session re-reads up to that much. The minimum is 100000. A per-model value under `modelSettings` (what `/autocompact` saves, or `"auto"`) wins over this one for that model: check `modelSettings` too, and confirm with `/context`, which shows the window in use. |
| `workflowSizeGuideline` | `small` | A workflow aims for fewer than 5 agents unless you ask for more. |
| `skillListingBudgetFraction` | `0.005` | Halves the skill listing. Set it only if you still have many skills; the least-used lose their descriptions first. |
| `outputStyle` | `kit:Concise` | Optional. The style comes with the plugin. |
| `permissions.ask` | `Workflow` | Claude Code asks you before any workflow starts. |
| `permissions.deny` | Key and signing files | Claude cannot read an `.env` file, a certificate, a keystore or a service account file, in any project. |

The plugin registers its own hooks, so nothing about them goes into `settings.json`:

| Hook | When | What it does |
|---|---|---|
| `guard_shell.py` | Before a shell command | Refuses a force push, a push to `main`, thrown-away work, a skipped git hook, the Chrome app started for a picture, the Mac's own language settings, and a heavy build outside the queue. It reads the command the way the shell does, so a quoted word in a commit message is not a command. |
| `agent_limit.py` | Before an agent starts, and when it ends | Counts the agents and refuses one above the limit you set with `agents 3`. Without a limit it only counts. |
| `guard_files.py` | Before an edit | Refuses edits to generated files and names what to edit instead. |
| `session_start.py` | When a session starts | Prints the branch, the files not committed, and the page that says where the work stands. |
| `builder_stop.py` | When a `kit:builder` finishes | Tidies its scratch folder and hands it the next brief from its queue folder. |
| `setup_stop.py` | When a turn ends | Does nothing unless you keep several copies of this setup in step with `sync-setup`; then a turn does not end while they differ. |

`python3 ~/.claude/kit/hooks/test_setup.py` checks them all.

The kinds of files that `clean now` may delete are in `kit/clean-kinds.json`. Every kind starts as not approved. `clean approve <kind>` writes your own list, `~/.claude/clean-kinds.json`, and you add your own kinds there.

Leave these out:

- `advisorModel`. The rules never consult the advisor.

- `ENABLE_TOOL_SEARCH`. Set to `auto`, it stops deferring tools once few MCP servers are connected, and loads every tool definition up front.
- `CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS`, unless you want one ceiling for every session. The kit's `agents` command sets a limit per session or project and changes it while you work.
- `CLAUDE_CODE_SUBAGENT_MODEL`. It would also lower the model of `/code-review`'s reviewers. The kit's agents name their own model.

## `project-settings.json` goes into a project's `.claude/settings.json`

Deny rules for git commands that destroy uncommitted work. Add any command your project must never run. A deny rule is enforced by Claude Code itself, so use it for the few rules that can never bend. Note that a rule written as `Bash(git reset --hard:*)` does not match `git -C <path> reset --hard`; `guard_shell.py` does.
