# Claude Code harness kit

**A Claude Code setup that takes a ticket from your tracker to a reviewed, tested pull request. One script installs it.**

It holds four agents, six workflow skills, guards and small commands, short global rules and tuned settings. They come from one developer's daily setup for an iOS and Android app, with everything specific to that app taken out. The installer adds only what you are missing and never overwrites a file you already have.

[Quick start](#quick-start) · [How the workflow runs](#how-the-workflow-runs) · [What gets installed](#what-gets-installed) · [Fit it to your project](#fit-it-to-your-project) · [Why it works this way](#why-it-works-this-way) · [Evidence](#what-has-been-measured-and-what-has-not) · [Everything the original setup runs](#everything-the-original-setup-runs)

Made by Mohamed Salah ([mohammed-salah-zidane](https://github.com/mohammed-salah-zidane) on GitHub). MIT licence.

## What you get

- **One command per ticket.** `/ship-ticket ABC-123` checks that the ticket describes a real problem, builds every part, runs one code review, fixes what it finds in one batch, runs the tests once, hand tests on a simulator or emulator, and opens the pull request. A log in the repository lets a new session continue where the last one stopped.
- **Your tracker.** Jira, Linear, GitHub Issues, GitLab, another tracker, or a plain `TICKETS.md` file in the repository.
- **Your design tool.** `/ship-design` reads values from Figma, Pencil, a design made in Claude, an HTML prototype or an export. It does not measure values off a screenshot.
- **Large tasks split with control.** `/graph` gives each separable part to a builder agent with a written contract and a closed list of files, then runs the checks once at the end.
- **Design first.** A new feature or a visible change starts from its design. The `design-gate` skill says where values come from, who may say a screen matches, and what counts as progress.
- **Nobody waits for the lead.** A builder that finishes gets its next brief from a queue folder at once, and its scratch folder is tidied by a script.
- **One command for every project.** `dev build`, `dev test`, `dev run`, `dev check`: it finds the project's own commands, keeps the long output in a file and prints only the result, so Claude reads ten lines instead of ten thousand.
- **One queue for heavy jobs.** Builds, suites and renders of every session wait their turn (`heavy`), so four sessions do not slow each other down.
- **Rules a script enforces.** Hooks refuse a force push, a push to `main`, thrown-away work, edits to generated files, and reading key files.
- **Less context carried per turn.** A 400k compact window, helpers that reply in 15 lines or fewer, `high` effort, and one second look at the plan of a big module by a stronger model.
- **An install you can undo.** A dry run first, a backup before every write, and a list of what was added.

## Quick start

You need Claude Code, Python 3, and macOS or Linux.

```bash
git clone https://github.com/mohammed-salah-zidane/claude-code-harness-kit
cd claude-code-harness-kit
./install.sh --dry-run                       # print the plan; nothing changes
./install.sh --model opus                    # print the plan, ask, then install
```

Use a model your plan includes. The flag sets a value only when you have not set one yet.

Then:

1. Restart Claude Code and run `/context` to see what now loads at start-up.
2. Open a project and type `/ship-ticket <ticket key>`. The first run asks how the project works (tracker, branches, build and test commands, platforms) and saves your answers in `.claude/ship-ticket/profile.md`. Later runs read that file.
3. Add the plugins and MCP servers your work needs. `./install.sh --plugins core` adds three that help in any project. [Everything the original setup runs](#everything-the-original-setup-runs) lists the rest, each with what it is for and how to add it.

### Other ways to install

**Have Claude audit your setup first.** Use this route if your `~/.claude` has grown over time and you want it cleaned up, not only added to. Open Claude Code in a project you work on often and say:

```text
Read <path to this folder>/SETUP-PROMPT.md and follow it.
```

Claude measures your current setup, so you get before and after numbers. It reads `~/.claude` (settings, CLAUDE.md, agents, commands, skills, hooks, plugins), the MCP server entries in `~/.claude.json`, and the `CLAUDE.md`, `.claude` folder, `.mcp.json` and memory folder of each project you choose. Then it shows you one plan of what to remove, keep and add, and stops.

- You can strike or change items in the plan, and your go covers only what is left. Three later steps ask again: code changes after the architecture read, which working rules to add, and the fixes the CLAUDE.md skills propose.
- Before it changes anything, it backs up what it will touch into `~/.claude/backups/setup-<date>/`, with a `RESTORE.md`. Removed skills, agents and commands are moved there, not deleted. Plugins are uninstalled with Claude Code's own command and listed there so that each can be reinstalled.
- It does not commit or stage anything, and it never prints a secret. If one reaches the log, it tells you so that you can rotate it.

**Copy the files yourself.** `-n` leaves any file you already have untouched; compare those by hand. Leave out a skill that one of your projects already has under the same name: a personal skill takes priority over a project skill, so the copy would hide the project's own.

```bash
cd claude-code-harness-kit
mkdir -p ~/.claude/agents ~/.claude/skills ~/.claude/output-styles ~/.claude/bin ~/.claude/hooks
cp -n kit/agents/*.md ~/.claude/agents/
cp -Rn kit/skills/* ~/.claude/skills/
cp -n kit/output-styles/Concise.md ~/.claude/output-styles/
cp -n kit/bin/* ~/.claude/bin/
cp -n kit/hooks/*.py ~/.claude/hooks/
cp -n templates/settings/clean-kinds.json ~/.claude/
```

Then add the sections of `kit/global-CLAUDE.md` to `~/.claude/CLAUDE.md`, merge the keys of `templates/settings/global-settings.json` into `~/.claude/settings.json` (`templates/settings/README.md` explains each key), and add the deny rules of `templates/settings/project-settings.json` to each project's `.claude/settings.json`. Run `claude -p "/context"` before and after to see what changed.

## How the workflow runs

```mermaid
flowchart LR
  A[Ticket] --> B[Check the premise] --> C[Plan] --> D[Build every part]
  D --> F[One code review] --> G[All fixes in one batch] --> B2[Latest base branch in]
  B2 --> E[Full tests, once] --> H[Hand test, each platform at once] --> I[Pull request, opened ready] --> K[Merge]
```

1. **Every task starts as a ticket.** `/ship-ticket` reads it with its comments, confirms the problem is real before changing any code, and writes the plan into a ship log in the repository. There is no separate plan document.
2. **The whole ticket is built before anything is checked.** Then one `/code-review` at `high` reads the whole change, and everything it finds is fixed in one batch, with the tests.
3. **Fixes are checked in one batch, by risk.** One quick review reads the whole batch. A batch of words, colors or spacing gets none, minor findings never start another round, and a second quick review runs only when the fixes touched money, sync, saved data or security. Then the latest base branch is merged in and the full tests run once, on the code that will be merged.
4. **One hand test per platform, run at the same time.** A `tester` agent works through a written case list on a simulator or emulator and saves screenshots. It never fixes code.
5. **The pull request opens ready, with its evidence**: what and why, the changes, the hand test, the open gaps, the local runs. Nothing waits on a cloud run or a review bot; a project that wants a bot gets one round. It merges on your word, or by itself when the project's profile says so. The tests run a second time only when other work reached the base branch first.
6. **State lives in files**: the ship log, the evidence folder, the run file. Compacting or clearing the conversation loses nothing.

The other skills follow the same shape.

| When you have | Run | What happens |
|---|---|---|
| A design | `/ship-design` | Reads the existing code, takes every value from the design source, plans all platforms together, builds, then compares the result on a device with an export from the source at the same size. |
| A large task with separable parts | `/graph` | The lead writes a run file, and one fresh reviewer on the strongest model reads the plan once. Each `builder` gets a contract and a closed list of files and finds its next brief in a queue, and the lead checks each part at a light gate: its file list, its compile result, its shared values. One `reviewer` pass, the tests, the review and the hand test run once at the end. Only you can start it. |
| A release | `/release-notes` | Keeps what a person would notice or the business depends on, and writes every locale folder that exists. |
| A new or unfamiliar codebase | `/architecture` | Picks an architecture with you, or writes down the one the code already follows, as one contract file plus checks that print nothing while the code conforms. Only you can start it. |
| A change to review | `/code-review high` | One pass in a fresh context, read as a senior reviewer would: bugs, business logic, the project's rules, maintainability and scale. Each finding is reported once, with `file:line` and how it fails. |

A correction becomes a memory note with its reason. A rule repeated often moves into CLAUDE.md, and a rule that must never bend becomes a hook or a permission deny rule.

## What gets installed

| Installed into `~/.claude/` | What it is | When it runs |
|---|---|---|
| `agents/builder.md`, `tester.md`, `scout.md`, `reviewer.md` | Four subagents: build one part from a contract, run a device hand test, find facts, check a part against its contract. Each names its own model and replies in at most 15 lines. | When a skill or the main session hands them work |
| `skills/ship-ticket/` | Ticket to pull request. Comes with a device helper (`device.py`), a run timer (`ship-metrics.py`), a review-bot wait (`review-bot-wait.sh`), a guide per tracker, and lessons from earlier runs in `references/`. | `/ship-ticket` |
| `skills/ship-design/` | Design to shipped code, with a guide per design source | `/ship-design` |
| `skills/release-notes/` | Release notes per locale | `/release-notes` |
| `skills/graph/` | A large task as a graph of subagents | Only when you type `/graph` |
| `skills/design-gate/` | The rule for everything a person sees: where values come from, who may say a screen matches, what counts as progress | Before any screen is built, changed or checked |
| `hooks/` | Two guards (`guard_shell.py`, `guard_files.py`), a session start page, the builder's queue and clean-up, a check that copies of this setup are the same, and their tests (`test_setup.py`) | By themselves, through `settings.json` |
| `bin/dev` | Builds, tests, runs and checks any project through its own commands (Makefile, package.json, Xcode, Gradle, Flutter, .NET, Cargo, Go, Python), or through `.claude/dev.json`; prints the result and the lines that failed; skips full tests that already passed on the same files; never deploys or cleans | `dev`, `dev test ios` |
| `bin/heavy` | One queue for heavy jobs on the whole machine: two at a time, none below 10 GB of free disk | `heavy <command>` |
| `bin/device` | The main simulators and emulators, and the ones made for one task | `device list`, `device new … --for <task>`, `device done <task>` |
| `bin/clean`, `clean-kinds.json` | Sizes by kind, and deleting only the kinds you approved | `clean list`, `clean now` |
| `bin/sync-setup` | Keeps several copies of the setup the same (your `~/.claude`, this kit, a team repository), keeps local parts local, and stops a private name on its way to a public copy | `sync-setup`, `sync-setup check` |
| `skills/architecture/` | Choose or learn an architecture | Only when you type `/architecture` |
| `output-styles/Concise.md` | Short replies that still keep every caveat and every piece of bad news | Every reply |
| `CLAUDE.md` | Short global rules on writing, design first, the order of one task, reviews, tests, subagents, the second look, the machine, speed and artifacts, in a marked block | Every session |
| `settings.json` | Only the keys you have not set: effort, compact window, workflow size, output style, a smaller skill listing budget once you have more than about 40 personal skills, a limit of three subagents at once, an approval prompt before any workflow, deny rules for key files, the hooks, and the model you pass. A hook you already have stays | Every session |

The installer adds plugins only when you pass `--plugins`. It never adds MCP servers or skills by other authors.

## Fit it to your project

The skills are installed once and serve every project. Each project keeps its own facts in a small profile, which the skill writes with you on its first run there.

| Skill | Profile | What it holds |
|---|---|---|
| `/ship-ticket` | `.claude/ship-ticket/profile.md` | The tracker and how to reach it, state names, ticket key format, base branch, platforms, build and test commands, evidence folder, languages, usage data, review bot, and which model handles each ticket size |
| `/ship-design` | `.claude/ship-design/profile.md` | The design source and how this session reads it, token and component locations, platforms, languages, build and test commands, evidence folder |
| `/release-notes` | `.claude/release-notes/profile.md` | Where release notes live (store metadata or a changelog), in-app notes, languages, how to find the last release tag, the voice guide |

- **Trackers:** `kit/skills/ship-ticket/references/trackers.md` says how to read, find, move, assign, comment on and label tickets in Jira, Linear, GitHub Issues and GitLab, how to cover any other tracker, and how to work from a `TICKETS.md` file with no tracker at all.
- **Design sources:** `kit/skills/ship-design/references/design-sources.md` covers Figma, Pencil, a design made in Claude, HTML prototypes and live pages, Sketch, Penpot, Adobe XD and Framer, and the case where all you have is a picture. It ends with the unit conversions that are easy to get wrong.
- **Same-named project skills:** if a project already has its own `ship-ticket` (or another skill of the same name), the installer skips the personal copy and says which project it protects.
- **Rules:** `RULES.md` holds the working rules one product runs on, each with its reason, and the practices that kept a 536-note memory usable. Take the ones you agree with into your CLAUDE.md or `.claude/rules/`. `templates/rules/` has rule files that load only when matching files are touched, and `templates/project-CLAUDE.md` is a model for a project's CLAUDE.md.

## What the installer will and will not do

- It prints its plan first. `--dry-run` stops there. Without `--yes`, it asks before applying.
- It adds files you are missing. A file that differs from the kit's is left alone and marked KEEP, with the `diff` command to compare them.
- It adds settings keys you have not set and never changes one you did. The skill listing budget is added only when you have more than about 40 personal skills. It warns about four settings that cost tokens: `ENABLE_TOOL_SEARCH=auto`, `CLAUDE_CODE_SUBAGENT_MODEL`, `advisorModel`, and a per-model `autoCompactWindow` that overrides the top-level one.
- It puts the global rules in a marked block at the end of your CLAUDE.md. If your file already has a section with the same heading, it leaves the file alone and asks you to merge by hand.
- Before any write, it copies `settings.json` and `CLAUDE.md` into `~/.claude/backups/harness-kit-<time>/`, with `ADDED.txt` (every file it added) and `RESTORE.md` (how to undo).
- Run it a second time and it prints "Nothing to add or update".
- It never removes anything, writes a secret, or starts an MCP server. To try it without touching your setup, pass `--target` with an empty folder. Plugins always install into your real setup, so `--plugins` with `--target` is refused unless you add `--dry-run`.

`./install.sh --help` lists every option.

## Requirements

- Claude Code. The kit was built on version 2.1.325 and checked against 2.1.335. Settings keys change between versions, so check the documentation before relying on one.
- macOS or Linux. On Windows, `install.sh` needs WSL or Git Bash; that path has not been tried.
- Python 3, for the installer's settings merge and the scripts.
- The `gh` command-line tool, for pull requests and `review-bot-wait.sh`.
- `scripts/start-from-keychain.sh` uses the macOS Keychain. On Linux, use your own secret store or an environment variable set outside the repository.

**Privacy.** `scripts/usage-count.py`, `scripts/session-cost.py` and `scripts/memory-check.py` read files under `~/.claude` on your machine and print counts in your terminal. They send nothing anywhere.

## Where it comes from

Since I started coding with AI, I have kept changing my setup, looking for the one that gives me the quality I want. Plain chat first. Then agents that edit the code. Then Spec Kit to write specs before code. Then Superpowers for planning, with UI skills on top for design. Now a graph of agents, with scripts for the rules that must hold. Each step fixed something the one before could not.

Newer models do much of what those layers did, and every layer costs tokens. So this kit keeps only what still earns its place on my own projects: a ticket instead of a plan file, a few agents with written briefs, one second look at the plan of a big module, and one review per change. I plan my work as tickets, the way I worked every day before AI, and the ship-ticket skill takes each one through the same flow.

The kit comes from one rebuild in November 2026 and has been kept in step with that setup since. The numbers behind each choice are summarised below; the logs themselves stay private.

## Why it works this way

### Cost

**1. On a long run, cost is context size per turn times the number of turns.** One large task, run as seven full sessions, read about 7.0 billion cached tokens. Each session carried close to 500k tokens on every turn for thousands of turns, because auto-compact only starts near 967k on a 1M-context model. The cost came from how much each session carried, more than from how many sessions there were. So: set a smaller compact window, clear the conversation between unrelated tasks, and keep the state of long work in files.

**2. What loads in every session is a budget.** Keep CLAUDE.md to what cannot be read from the code: commands, decisions, gotchas, what you corrected twice. Put area rules in path-scoped files. Put procedures in skills, which load only when used. Trim the memory index. Check the result with `/context`.

**3. Keep the tools you use.** Let the logs decide: a plugin, skill or agent with no use goes. That machine's transcripts went back seven weeks; in them, 86 of 120 personal skills had never run, and nothing that did run needed them. A plugin that injects text into every session through hooks changes every reply, whether you wanted it that turn or not. Connect an MCP server only in the project that needs it, and prefer a command-line tool where one exists, because it adds nothing to the start-up prompt.

**4. Match the model and the effort to the job.** The strongest model at the highest effort on every turn was one of the measured costs. The setup now runs a strong main model at `high` effort and uses the strongest one once per big module.

**5. Every step re-reads the whole conversation, so send reads together.** On one ticket, 260 of the lead's 647 steps held a single read command, each at about 177k cached tokens. Several files and searches in one step cost one step. On the next seven tickets the share was 20% to 36%; the lead model changed the same day, so the rule is not the only difference.

**6. Measure before and after.** Two commands tell you most of it: `claude -p "/context"` for what loads at start-up, and `/usage` for where the tokens went.

### Quality

**7. One review per diff.** One `/code-review` at `high`, in a fresh context, read as a senior reviewer would: bugs, business logic, the product's key paths, the project's architecture and rules, maintainability and scale. Each finding is reported once. A diff that has not changed is not reviewed again. Its fixes are made in one batch, and one quick review reads that batch. An earlier version of this kit wrapped three passes in a `/review` command; the setup it comes from dropped the wrapper on 26 November 2026 and kept the one pass.

**8. Claim only what you ran.** A bug is confirmed from the code: the path a person takes to it, with `file:line`. Its test is written to fail on today's code and runs once, with the rest. A change a person can see is hand tested on a device, with screenshots kept. Anything not run is written "not run", with the reason.

**9. Write judgment calls in prose, and put rules that must never bend in hooks or deny rules.** Capitals, "don't be lazy" and "think hard" no longer help: current models follow a plainly worded line, and tend to over-apply an emphasized one. If a rule keeps being missed, the file is too long or the rule belongs in a hook.

**10. The architecture is chosen or learned, then written down and checked.** This kit ships no architecture. `/architecture` picks one with you for a new project, from the platform's current guidance and your product's needs. For an existing project it reads the code, writes down the architecture that is already there, and lists where the code leaves it. Either way the result is one contract file, plus checks that print nothing when the code conforms: the build where it can enforce a boundary, audit searches, the review, and a hook for the few patterns worth blocking.

**11. No secret sits in a project file.** Keys go in the system keychain or in an environment variable set outside the repository.

### Flow

**12. Use a subagent for parallel work, to keep the main context small, or for a check by someone who did not write the code.** It will not give a better answer than the main session would. A single helper gets a short contract (goal, files to read, files it may change, exit checks, a reply of at most 15 lines), its own model and turn limit, and its result is checked before anything is built on it. Several helpers on one task run as `/graph`, where each node gets a fuller eight-line contract. Hand tests on two platforms go to two testers at the same time; they never share a device.

**13. One second look, before a big module.** A fresh reviewer on the strongest model reads only the plan and the list of designs and answers in ten lines: what is missing, what is in the wrong order, what will be built twice. The lead writes down what it found, so that after three modules you can see whether it earns its place. Until December 2026 this was the built-in advisor, called at three points; each call re-reads the whole conversation, and it was dropped on 23 December.

**14. A procedure you repeat becomes a skill with phases, gates and a log.** Each phase names the proof it needs. The log is ticked after each phase, so a new session, or the same one after a compaction, continues without repeating work. Lessons from earlier runs live in a reference file with one heading per lesson, and only the matching ones are read. After a compaction a skill keeps only its first 5,000 tokens, so the rules go at the top. A skill that outgrows that keeps its flow, rules and stop conditions in the main file and moves each group of phases to a file of its own, read when that phase starts.

**15. Use the waits, and let nobody wait for the lead.** A build, a test suite and a helper each leave the lead idle: the devices are made ready while the tests run, and each platform's hand test runs at the same time. In a graph run the lead keeps two briefs ahead in each builder's queue folder, and a hook hands over the next one. The tests run after the review's fixes, not beside the review: a suite that ran before the fixes has to run again.

**16. Never wait for a person while other work remains.** A question is written down, everything that does not depend on it is finished, and the questions go out once, each with a recommended answer. On one release-size task, 464 minutes went to waiting for answers. This does not pass an approval the owner keeps: it means the rest is done when the answer comes.

**17. After a fix, run again only what the fix touches.** The failed cases and the cases that exercise the changed code, in one batch per platform, sent back to the tester that already knows the screens. A scenario that passed on code that did not change proves nothing a second time.

**18. Recommendations start from the market.** Before recommending an answer, or asking a question with a recommended answer, look at how the leading competitors and comparable products handle the same choice, with sources. Recommend what competes with them or beats them, and say where the recommendation trails one and why. Undocumented behaviour stays unknown. Measured data still decides what ships.

## What has been measured and what has not

| Claim | Status |
|---|---|
| Start-up prompt, headless: 65.8k down to 60.0k tokens, about 9% | Measured with headless cold prompts before and after. |
| Plugins, skills and permission rules removed (table below) | Counted. |
| About 7.0 billion cached tokens for one large task | Measured from that task's transcripts, before the rebuild. |
| One two-platform ticket, 4.4 hours in and not yet finished: the lead made 647 calls at about 177k cached tokens each, 260 of those steps held a single read command, 13 compactions took 37 minutes, and the hand test was the longest phase | Measured from that run's transcript on 3 December 2026, with `ship-metrics.py`. |
| One release-size task: 11 hand-test runs took 912 minutes of tester time, and 464 minutes went to waiting for the owner's answers | Measured the same way. |
| First call of a session, same project and day: 54.0k tokens for a headless `claude -p` run, 76.7k for an editor-panel session | One comparison, read from the two transcripts. The model differed as well, so the cause is not isolated. |
| The 3 December flow on the next seven tickets: steps holding a single read were 20% to 36% of the lead's calls, against 52% on the release-size task and 40% (the 260 of 647 above) on the ticket measured before the change | Measured on 5 December with `ship-metrics.py`. Not a clean comparison: the lead model changed the same day, and several tickets shared sessions and hours, so the lead's figures overlap. |
| Same seven tickets: context per call rose from about 190k to about 230k cached tokens, and compactions fell from 1.0 to 1.2 per 100 lead calls to 0.6 to 0.8 | Measured. Sessions started from that day compacted near 366k; one started the day before kept 265k with the same models. The per-model compact window was `"auto"`, which wins over the top-level 300k; it was set back to 300k per model on 5 December, and `/context` confirms the window. Why sessions before that day kept 265k is not established. |
| Same seven tickets: a hand test still took at least 2 to 11 tester runs (26 to 218 minutes; only runs whose brief names the ticket are counted), and waiting for the owner took 189 to 1,037 minutes a ticket, most of the wall time | Measured. Recorded causes: case lists written against controls the build did not have, answers that arrived after the pull request, review-bot fixes sent to the devices after each round. The skill now carries a rule for each. |
| The device helper in 48 tester runs: 3,100 shell steps, of which 535 still tapped with raw tools and 660 still held a fixed sleep; a plain tap was used twice as often as tap-and-wait, each followed by its own screen read | Measured, not split by platform. A plain tap now prints the new screen itself; that change has run on an iOS simulator only. |
| `install.sh` | Run on 7 December 2026 against scratch folders, never a live `~/.claude`: an empty folder; a second run ("Nothing to add or update", no backup); a changed agent file (KEEP, left alone); a changed rules block in CLAUDE.md (replaced, old file backed up); a folder with its own settings and a CLAUDE.md whose heading clashes (keys added, file left alone); a CLAUDE.md with no clash (appended); a project with its own `ship-ticket` (skipped); a settings file with the three costly settings (three warnings); `--plugins` with `--target` (refused); and over 40 skills (listing budget added). Three bugs found that way were fixed. The plugin install commands were planned, not run. |
| Use counts in [Everything the original setup runs](#everything-the-original-setup-runs) | Counted with `usage-count.py` over 7 November to 7 December 2026. |
| `memory-check.py` | Run on the original setup's memory folder: 536 notes, a 160-line index with 30 lines over 150 characters, 12 notes no index listed, no dead links. |
| Wall-clock saving of the new flow | Not measured: there is no like-for-like pair of tickets. |
| The changes of 23 December 2026: the queue for heavy jobs, the builder's queue folder, the guards, cleaning by script, review before the tests, fixes in one batch | Each script has tests that pass (`kit/hooks/test_setup.py`). The time they save is not measured yet. Two heavy jobs at a time is a starting number. |
| Lower cost on long runs from the compact window, short helper replies and `high` effort | Not measured yet. It is expected from where the cost was; the next large task will show it. |
| The four agents and the four scripts | Installed on that machine. The agents pass `claude plugin validate`, and the scripts run there. |
| `/ship-ticket`, `/ship-design` and `/release-notes` | The private versions ran 107, 9 and 7 times in that month. These versions, rewritten to read a project profile and to work with any tracker and any design source, have not yet run end to end. The device helper is the live one. |
| `/graph`, `/architecture` and the setup prompt | Written and checked, not yet run end to end. A fresh Claude session reviewed the setup prompt, and its findings were fixed. |

## What the original rebuild changed

| | Before | After |
|---|---|---|
| Plugins | 26 | 8 |
| Personal skills | 120 | 34 kept, plus three written for this kit |
| Permission allow rules | 678 | 176 |
| Auto-compact window | about 967k | 300k for the main session, 200k for agents |
| Effort | `xhigh` on every model | `high` |
| Start-up prompt, headless | 65.8k tokens | 60.0k, with the subagent tools now loaded |
| Largest procedure skill | 91KB in one file | 58KB, with its lessons in a reference file |

Three traps it found on the way:

- `ENABLE_TOOL_SEARCH=auto` stops deferring tools once few MCP servers are connected, and loads every tool definition up front: 118k tokens in one run. Leave it unset.
- A per-model compact window wins over the top-level one. With every model's entry under `modelSettings` set to `"auto"`, the 300k window was ignored and sessions compacted near 366k for two days; each call carried about a quarter more context. Set the per-model value, and check with `/context`, which shows the window in use.
- The skill listing is capped at 1% of the context window. Removing skills does not shrink it until the total is under the cap, although the remaining skills do get their full descriptions back. `skillListingBudgetFraction` lowers the cap.

## Everything the original setup runs

This is the whole setup the kit comes from, global and per project, with the one thing worth knowing about each. It is a record of what one developer runs for a mobile app on iOS and Android, with its website, store listings and videos. It is not a list to install: run `scripts/usage-count.py` on your own logs and let your numbers decide.

"Runs" are counted with `scripts/usage-count.py` from the transcripts on disk, 7 November to 7 December 2026: the times the model invoked a skill plus the times it was typed as a command, old and new names summed. The rebuild was on 23 November, so the first 16 days include tools removed since. For an MCP server, the number is tool calls. A dash means the tool leaves no countable trace, or was not counted.

### The kit

| Item | What it does | The one thing to know | Runs |
|---|---|---|---|
| `/ship-ticket` | One ticket in, one proven pull request out | Installed once for every project; each project keeps a profile it writes with you on the first run. Works with Jira, Linear, GitHub Issues, GitLab, another tracker or a ticket file (`references/trackers.md`). | 107 |
| `/ship-design` | A design becomes shipped code on every platform | Reads values through the design source's own reader (Figma, Pencil, a design artifact made in Claude, a prototype, an export), never from a screenshot (`references/design-sources.md`). | 9 |
| `/release-notes` | Release notes for every locale | Keeps only what a person would notice or the business depends on, and writes every locale folder that exists. | 7, the private version |
| `/graph` | A large task as a graph of subagents | Only you start it. Each node gets a light gate; the reviewer, the review, tests and hand test run once at the end. | 2 |
| `design-gate` | The rule for everything a person sees | Added on 23 December 2026. A screen counts as done when somebody who did not build it passed it in the running app. | – |
| Hooks, `dev`, `heavy`, `device`, `clean`, `sync-setup` | Guards, one command for builds and tests, the queue for heavy jobs, devices, cleaning, copies of the setup kept the same | Added on 23 December 2026. | – |
| `/architecture` | Chooses or learns a project's architecture | Writes one contract file and checks that print nothing while the code conforms. | 0 |
| `builder`, `tester`, `scout`, `reviewer` | The four subagents | Each names its own model and replies in at most 15 lines; the tester never fixes code. | 243, 201, 75, 28 |
| `Concise` output style | Short replies | Fewer words, never fewer caveats: bad news and what was not verified stay. | – |
| Scripts | Usage count, session cost, memory check and a Keychain launcher in `scripts/`; a device helper, a run timer and a review-bot wait inside `ship-ticket` | The four in `scripts/` run from the kit folder and are not installed; the other three install with the skill. Each file's first lines say how to run it. | – |

### Plugins

All from the official marketplace (`anthropics/claude-plugins-official`) except Firebase (`firebase/firebase-tools`). `install.sh --plugins core` installs the first three, `--plugins all` all eight.

| Plugin | Scope | The one thing to know | Runs |
|---|---|---|---|
| `claude-md-management` | Every project | Audits CLAUDE.md files against the code and proposes fixes; `revise-claude-md` saves a session's lessons into them. | 5 |
| `frontend-design` | Every project | Design direction for new interfaces. The original also keeps a personal copy of the skill; both are counted. | 36 |
| `playwright` | Every project | A headless browser for checking pages and reading computed styles, with no login. | 868 calls |
| `swift-lsp` | Every project | Definitions, references and diagnostics through `sourcekit-lsp` from Xcode, which saves file reads. | – |
| `atlassian` | Every project | Jira and Confluence after a sign-in. The account's own Atlassian connector is switched off in that project, so the tools load once. | 1,319 calls |
| `firebase` | Every project | Firestore, Auth, Crashlytics, Remote Config and deploys through the Firebase CLI's login. With several Firebase projects, name the project in every call. | 215 calls |
| `cloudflare` | Every project | Workers and the developer platform. Its MCP server needs a sign-in in `/mcp` before it answers; it was not signed in during the window. | 0 calls |
| `amplitude` | One project: enabled in that project's `.claude/settings.local.json`, off globally | Its skills ran 0 times; the analytics work went through the project's Amplitude MCP server below. | 0 |

### MCP servers

| Server | Where it is set, and how to add it | The one thing to know | Calls |
|---|---|---|---|
| XcodeBuildMCP | Project `.mcp.json`. `npm install -g xcodebuildmcp`, then `claude mcp add --scope project XcodeBuildMCP -- xcodebuildmcp mcp` | Check its session defaults before the first build. Only the simulator tools are on by default. | 464 |
| App Store Connect | Project `.mcp.json`. The `@ryaker/appstore-connect-mcp` server, started through `scripts/start-from-keychain.sh` | Its API key is read from the Keychain at start, so the committed `.mcp.json` holds no secret. | 78 |
| Amplitude | Project `.mcp.json`. `claude mcp add --scope project --transport http Amplitude https://mcp.amplitude.com/mcp` | Signs in with OAuth. Look up the real event names before filtering, and filter out test devices. | 665 |
| GitHub | User scope. `claude mcp add --scope user --transport http github https://api.githubcopilot.com/mcp/`, then set a `headersHelper` that prints `{"Authorization":"Bearer <token>"}` from `gh auth token` | The token is read from `gh` at start, never stored in the config. Most GitHub work goes through `gh`, which adds nothing to the start-up prompt. The server is kept for review threads and bot reviews. | 218 |
| Pencil | User scope. Ships with the Pencil desktop app; point the command at the binary inside the app | `.pen` files are encrypted, so only this server reads them. Some plans meter its use. | 385 |
| Remotion documentation | User scope. `claude mcp add --scope user remotion-documentation -- npx -y @remotion/mcp@latest` | Documentation lookup for video work only. | 0 |
| Atlassian, Firebase, Playwright, Cloudflare | Come with their plugins | See the plugin table. | above |
| Claude in Chrome | The browser extension | Drives your own Chrome, with your sign-ins. Load its tools in one batch. | 1,895 |
| The Claude desktop app's tools | The desktop app: simulator control, its own browser, session tools | Exist only when Claude Code runs inside the desktop app. | 5,841 simulator, 3,380 browser |
| Claude artifacts | The claude.ai account | Publishes pages and reads design artifacts; it is `/ship-design`'s reader for designs made in Claude. | 388 |
| Account connectors | The claude.ai account | Figma, Gmail, Google Drive and a second Atlassian are switched off per project in `~/.claude.json` (`disabledMcpServers`), so their tools never load there. Google Calendar is connected and needs a sign-in. The Cloudflare connector took the window's 3 Cloudflare calls. | 3 Cloudflare |

### Skills by other authors

Not included in this kit; install them from their source. A source marked "not recorded" was not written down when the skill was installed; search for the name. Where a skill names its family in its own text, that is given.

| Skill | The one thing to know | Source | Runs |
|---|---|---|---|
| `ui-ux-pro-max` | Take its UX, accessibility and chart rules; never its generated palettes or fonts, which make every product look the same. | not recorded | 68 |
| `apple-design` | Reviews a design against Apple's guidelines. | `emilkowalski/skills` | 23 |
| `rocketsim` | Drives the iOS simulator by element id, with a screen hash that refuses a tap on a screen that changed. The skill ships inside the RocketSim app. | RocketSim app | 19 |
| `ponytail-review` | Looks only for code to delete or simplify. Out of the review flow since 26 November 2026; kept for a clean-up pass. | ponytail plugin by Dietrich Gebert (MIT), one file | 98 |
| `copywriting`, `copy-editing`, `content-strategy` | Marketing copy. App copy follows the sibling-strings rule in `RULES.md` instead. | `coreyhaines31/marketingskills` | 26, 5, 5 |
| `market-research` | Research with sources and a decision at the end. | not recorded | 16 |
| `apple-hig-designer` | Native components that follow Apple's guidelines. | `jamesrochabrun/skills` | 5 |
| `app-store-optimization` | Store listing research and tracking. | not recorded | 5 |
| `naming` | Names from a metaphor, checked for availability. | `glacierphonk/naming` | 4 |
| `hyperframes` | Video compositions in HTML. | `heygen-com/hyperframes` | 4 |
| `stop-slop` | Removes machine-sounding patterns from prose. | `hardikpandya/stop-slop` (MIT) | 3 |
| `impeccable`, `audit` | Design quality passes; `audit` scores findings P0 to P3. | `pbakaus/impeccable` | 2, 1 |
| `adapt`, `arrange`, `onboard`, `teach-impeccable` | The same family: layouts across sizes, spacing and rhythm, onboarding and empty states, and a one-time design-context setup. | impeccable family, by their own text | 0, 1, 2, 1 |
| `emil-design-eng` | Polish and motion decisions. | `emilkowalski/skills` | 2 |
| `make-interfaces-feel-better` | The small details that make an interface feel finished. | not recorded | 2 |
| `perfetto-trace-analysis`, `r8-analyzer` | Root cause from a Perfetto trace; redundant R8 keep rules. | `android/skills` | 2, 1 |
| `android-cli`, `adaptive` | Google's `android` command-line tool; layouts that adapt to window size. | `android/skills` | 1, 0 |
| `styles` | The Jetpack Compose Styles API. | not recorded | 1 |
| `remotion-best-practices`, `remotion-to-hyperframes` | Video in React, and porting it to HyperFrames. | `remotion-dev/skills`, `heygen-com/hyperframes` | 2, 2 |
| `ai-video-generation`, `ai-avatar-video` | Generated video through the inference.sh command-line tool, which needs its own account. | `101-skills/superpowers` | 2, 0 |
| `ios-architect` | A broad iOS architecture reference: ask it for a decision, not a template. | not recorded | 1 |
| `ios-dead-code-cleanup`, `android-dead-code-cleanup` | Gated dead-code removal (Periphery on iOS, every R8 flavour on Android), run through the `/ios-dead-code` and `/android-dead-code` commands. | not recorded | 1, 1 |
| `archify` | Validated architecture and flow diagrams. | `tt-a1i/archify` | 1 |
| `ads-apple` | A read-only audit of Apple Ads and attribution. | `agricidaniel/claude-ads` | 1 |
| `localization` | Store-listing localization; other skills call it. | `appeeky/aso-skills` | 0 |
| `material-3`, `mobile-android-design` | Material 3 and Compose patterns. | `hamen/material-3-skill`, `wshobson/agents` | 0, 0 |
| `hyperframes-cli`, `hyperframes-media`, `hyperframes-registry`, `product-launch-video` | The rest of the HyperFrames family. | `heygen-com/hyperframes`; not recorded for `hyperframes-media` | 0 each |
| `analytics-tracking`, `competitor-alternatives` | Tracking plans; comparison pages. | not recorded | 0, 0 |

Twelve of these had no run in the window (the rows with 0). They stay installed because they cost almost nothing until used: the skill listing is capped (`skillListingBudgetFraction`).

### Skills that come with Claude Code or the claude.ai account

| Skill | The one thing to know | Runs |
|---|---|---|
| `/code-review` | The one review per diff, at `high`. | 157 |
| `workflow-authoring` | Loaded before writing a workflow script; a workflow still runs only when you ask for one. | 39 |
| `deep-research` | Long research with sources. | 8 |
| `dataviz` | Read before drawing any chart. | 3 |
| `skill-creator` | Writing and testing a new skill. | 2 |
| `update-config` | Settings, permissions and hooks in `settings.json`. | 2 |
| `chrome-browser`, `docs` | The Chrome browser; living documents. | 2, 1 |
| `/simplify`, `/security-review`, `/init`, `/loop`, `/schedule`, `/fewer-permission-prompts`, `/ship`, `/steward`, `claude-api`, `run`, `docx`, `pdf`, `pptx`, `xlsx` | Available when needed. `/ship` and `/steward` start only when you type them. | 0 each |

### Commands and hooks

| Item | Scope | The one thing to know |
|---|---|---|
| 25 release commands (`/full-release`, `/beta`, `/submit-review`, `/finish-release`, `/whats-new` and their Android twins) | One project | Thin wrappers over Fastlane lanes; the lanes hold the logic and the safety checks. Not included, because each wraps one project's Fastfile. Runs: `/full-release` 10, `/finish-release` 8, `/android-finish-release` 6, `/android-full-release` 5, `/cancel-resubmit` 3, `/android-cancel-resubmit` 2. |
| `/ios-dead-code`, `/android-dead-code` | Every project | Start the dead-code skills with the right verification gates. |
| One `PreToolUse` hook on Edit and Write | One project, by a path check inside it | Blocks a few Swift patterns that the project's rules forbid. Not included: `/architecture` sets up the hook your own rules need. |

### Command-line tools the flow relies on

| Tool | The one thing to know |
|---|---|
| `gh` | Pull requests, reviews and issues with no MCP cost. |
| `cgc` (CodeGraphContext) and `ast-grep` | Search before writing: who calls what, and every place a pattern occurs. The "no duplicates" rule depends on them. |
| `rocketsim`, `axe` | Drive the iOS simulator: read the screen, tap, type. |
| `adb` and Google's `android` tool | The same on Android emulators. |
| `xcodegen` | The Xcode project is generated from YAML and never edited by hand. |
| `fastlane` | Releases. On Apple silicon, run it from a native Ruby, not under Rosetta. |
| `firebase` | Rules, indexes and config, deployed to each Firebase project by name. |
| `jq`, `python3` | The kit's scripts and the settings merge. |

### Removed in the rebuild, and why

- **Three plugins that acted through hooks on every session:** superpowers (a skill check before every reply), caveman (a compressed talking style on every prompt) and ponytail's standing mode (a minimal-code persona in every session and subagent). All three do what they promise, and many people like them. In this setup their always-on text cost more than it gave, so they went; ponytail's review skill was kept as a single file.
- **Plugins that duplicated a built-in command or another plugin:** a review toolkit, a review plugin, a simplifier, a second copy of a cloud plugin, and copies of skills that also arrive through the account.
- **86 personal skills with no run in the logs:** twenty skills for delegating to other coding tools, skills for platforms not in use, an SEO set, most of a design family.
- **Old agents with "use proactively" descriptions.** The four kit agents replaced them.
- **MCP servers that failed to connect in every session,** and four that were global but used in one project or none.
- **A test tool no longer in use,** with its flows, scripts and shell profile lines.
- **About 500 one-off or risky permission rules.**

## What is in the folder

| Path | What it is |
|---|---|
| `install.sh` | The installer: plan, ask, back up, add what is missing. |
| `SETUP-PROMPT.md` | The prompt that has Claude measure your setup, propose one plan, clean up, install the kit, fit each project, verify and report. |
| `kit/` | What goes into `~/.claude`: four agents, five skills, the global rules (`global-CLAUDE.md`) and the Concise output style. |
| `RULES.md` | The working rules one product runs on, each with its reason, with the stack and the architecture taken out, and the practices that keep a large memory useful. |
| `templates/project-CLAUDE.md` | A model for a project's CLAUDE.md. |
| `templates/rules/` | Rule files that load only when matching files are touched: an architecture outline for Claude to fill, and templates for a design system, localization and platform parity. |
| `templates/settings/` | The settings values, with the reason for each. |
| `scripts/` | Four scripts: count which skills, agents and MCP servers you really use (`usage-count.py`); measure what a session cost (`session-cost.py`); check a memory folder for size and drift (`memory-check.py`); start an MCP server with its key read from the macOS Keychain (`start-from-keychain.sh`). |

## Words used here

| Word | Meaning |
|---|---|
| Subagent, helper | A second Claude that Claude Code starts inside your session, with its own fresh context. It does one job and returns a short reply. |
| Contract | The written brief a subagent gets: its goal, what to read, which files it may change, the checks that prove it is done, and how long its reply may be. |
| Graph run (`/graph`) | One large task split into subagents, called nodes, each with a contract. The lead session checks each node's result at a gate before building on it. |
| Advisor | A stronger model that Claude Code can consult during a session, set with `advisorModel`. This kit does not use it. |
| Second look | One reading of a big module's plan by a fresh reviewer on the strongest model, before the first builder starts. |
| Hook | A script Claude Code runs by itself at a fixed moment, such as before a command. It can refuse the command. |
| Compact window | The context size at which Claude Code summarises the conversation to make room. |
| Profile | A small file in a project that tells an installed skill how that project works: its tracker, branches, commands and platforms. |
| Hand test | A person-style test of a change on a simulator, emulator or browser, with screenshots kept as evidence. |

## Sources and credit

- Claude Code documentation: [best practices](https://code.claude.com/docs/en/best-practices.md), [costs](https://code.claude.com/docs/en/costs.md), [subagents](https://code.claude.com/docs/en/sub-agents.md), [skills](https://code.claude.com/docs/en/skills.md), [advisor](https://code.claude.com/docs/en/advisor.md), [workflows](https://code.claude.com/docs/en/workflows.md), [model configuration](https://code.claude.com/docs/en/model-config.md).
- The graph pattern is Anthropic's orchestrator-workers pattern under a newer name. Two readable write-ups: [Graph Engineering with Claude Code](https://www.aibuilderclub.com/blog/graph-engineering-with-claude-code) and [five composable patterns](https://www.qawolf.com/blog/how-to-implement-graph-engineering-5-composable-patterns).
- Skills, plugins and MCP servers by other authors, named in this README, belong to their authors and are not included here.

## Feedback and contributions

If you run it, open an issue with the "Share your results" template: your start-up numbers before and after, and anything the installer or the prompt got wrong on your machine. Real numbers from other setups are what this kit needs most.

Pull requests that fix a wrong claim, a settings key that has changed, or a step that failed on your machine are welcome. Please name the Claude Code version you used.

## Licence

MIT, see `LICENSE`. Skills, plugins and MCP servers named in this README belong to their authors and keep their own licences.
