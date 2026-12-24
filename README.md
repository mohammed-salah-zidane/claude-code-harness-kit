# Claude Code harness kit

**One plugin that sets up Claude Code to take a ticket or a design to a reviewed, tested pull request, and lets several sessions share one machine.**

[![Version](https://img.shields.io/github/v/release/mohammed-salah-zidane/claude-code-harness-kit?label=version)](https://github.com/mohammed-salah-zidane/claude-code-harness-kit/releases/latest) [![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/demo.png">
  <img src="docs/demo.gif" alt="Two Claude Code sessions run their tests at the same time. The first holds both places in the queue, the second gets the next free one, and a guard refuses a forced push.">
</picture>

*The kit's real commands in two small demo projects, with long lines shortened. Session 1 holds both places in the queue, and session 2 gets the next free one, before session 1's third job. Then a guard refuses a forced push.*

## Install

Type these two lines in Claude Code:

```text
/plugin marketplace add mohammed-salah-zidane/claude-code-harness-kit
/plugin install kit@harness-kit
```

Restart Claude Code, open a project and type `/kit:ship-ticket` with a ticket. You need Python 3, and macOS or Linux.

This brings the agents, the skills, the guards and the commands. [The full setup](#the-full-setup) adds the working rules and the settings.

[What you get](#what-you-get) · [The full setup](#the-full-setup) · [The whole flow](#the-whole-flow) · [What is in the plugin](#what-is-in-the-plugin) · [Your project](#your-project) · [A team](#a-team) · [Why it works this way](#why-it-works-this-way) · [What was measured](#what-was-measured-and-what-was-not)

## What you get

Four agents, six workflow skills, five guards that run by themselves, five small commands, one page of working rules and a set of tuned settings. They come from one developer's daily work on mobile apps, a website and two back ends, with everything specific to those products taken out.

- **Design first.** A new feature, or a change a person can see, starts from its design. The `design-gate` skill says where the values come from, who may say that a screen matches, and what counts as progress.
- **One command per ticket.** `/ship-ticket ABC-123` checks that the problem is real, builds every part, and takes the result through one review, one full test run and one hand test to the pull request. A log in the project lets a new session continue where the last one stopped.
- **One command for every build and test.** `dev build`, `dev test ios` and `dev check` find the project's own commands, wait for a free place on the machine, and print only the result and the lines that failed.
- **Several sessions on one machine.** Builds, test suites and renders of every session share one queue, and each session gets its turn. One busy project does not block the others.
- **Every check runs once.** All of it is built, then reviewed once, then fixed in one batch, then tested once on the latest base branch.
- **Large tasks with several builders.** `/graph` gives each part to a builder with a written contract. The builder finds its next brief by itself, and somebody else checks its work.
- **Rules a script enforces.** Guards refuse a force push, thrown-away work, edits to generated files and a heavy build outside the queue. Settings refuse to open key files.
- **Less context on every turn.** Helpers answer in 15 lines or fewer, long output stays in files, and the conversation is compacted at 400,000 tokens.
- **An install you can undo.** It shows its plan first, backs up what it changes, and never overwrites a file of yours.

## The full setup

The plugin, the working rules and the settings, from a clone:

```bash
git clone https://github.com/mohammed-salah-zidane/claude-code-harness-kit
cd claude-code-harness-kit
./install.sh --dry-run                       # print the plan; nothing changes
./install.sh --model opus                    # print the plan, ask, then install
```

Use a model that your plan includes. The option sets a value only when you have none yet. Then:

1. Restart every open Claude Code session, and run `/context` to see what loads at the start.
2. Open a project and type `/ship-ticket <ticket>`. The first run asks how the project works (tracker, branches, build and test commands, platforms) and saves your answers in `.claude/ship-ticket/profile.md`. Later runs read that file.
3. Run `~/.claude/bin/dev` in the project. It lists the parts it found and the command behind each word.

The installer does three things. It adds this folder as a plugin marketplace and installs the plugin `kit` from it. It adds one line to your `~/.claude/CLAUDE.md`, which reads the working rules from this folder. And it adds the settings you have not set yourself. Claude Code reads the plugin straight from the folder, so `git pull` is the whole update.

### Other ways to install

**The two lines at the top, and the working rules.** Add this line to `~/.claude/CLAUDE.md`:

```text
@~/.claude/plugins/marketplaces/harness-kit/kit/global-CLAUDE.md
```

To update a plugin that was installed this way, run these two commands and restart Claude Code:

```bash
claude plugin marketplace update harness-kit
claude plugin update kit@harness-kit
```

**Have Claude audit your setup first.** Take this way if your `~/.claude` has grown over time and you want it cleaned up, not only added to. Open Claude Code in a project you work on often and say: `Read <path to this folder>/SETUP-PROMPT.md and follow it.` Claude measures your setup, shows you one plan of what to remove, keep and add, and waits for your go. It moves files to a backup and does not delete them.

**Coming from an older version of this kit.** Until 23 December 2026 the installer copied files into `~/.claude`. Run `./install.sh` again. It moves those copies to a backup folder, takes their hooks out of `settings.json`, and leaves any file you had changed.

## The whole flow

```mermaid
flowchart TD
  I[An idea, a ticket or a bug] --> V{Can a person see the change?}
  V -- yes --> D[Its design; made first and approved when there is none]
  V -- no --> P
  D --> P[Check that the problem is real, and write the plan]
  P --> S{How big is it?}
  S -- one change --> B[Build all of it, with its tests]
  S -- separable parts --> G["/graph: a second look at the plan, then builders with contracts"]
  G --> B2[Each group of screens is checked in the running app by somebody else]
  B2 --> R
  B --> R[One code review of the whole change]
  R --> F[All fixes in one batch, and one quick review of the batch]
  F --> M[Bring in the latest base branch]
  M --> T[The full tests, once]
  T --> H[One hand test per platform, at the same time]
  H --> PR[Pull request, opened ready with its evidence]
  PR --> E[Merge]
```

1. **It starts from the design.** For anything a person sees, the design is the source of the places, sizes, words, taps and motion. When there is no design, it is made first and you approve it. A spec adds only what a design cannot show: money rules, data, permissions and limits.
2. **The problem is checked before the code.** `/ship-ticket` reads the ticket and its comments, finds the path a real person takes, and rejects a ticket that has none. The plan goes into a log in the project, not into a separate document.
3. **The size decides who builds.** One change is built in the main session. One helper is fine for a second platform, a wide search or a device test. A task with several separable parts runs as `/graph`, and only you start one.
4. **All of it is built, with its tests, before anything is checked.** The case list for the hand test is written here too, while the change is fresh.
5. **One review.** `/code-review high` reads the whole change once, as a senior reviewer would: bugs, business rules, the product's key paths, the project's architecture, maintainability and scale.
6. **The fixes are one batch.** Everything the review found is fixed together, with its tests, and one quick review reads the batch. A batch of words, colors or spacing gets none. A second quick review runs only when the fixes touched money, sync, saved data or security. Minor findings never start another round.
7. **The tests run once, on the code that will be merged.** The latest base branch is merged in first. A suite that ran before the fixes would have to run again.
8. **One hand test per platform, side by side.** A `tester` agent works through the written cases on a simulator, an emulator or a browser and saves pictures. It never changes code. Only the cases that failed run again.
9. **The pull request opens ready, with its evidence:** what and why, the changes, the hand test, the open gaps and the local runs. Nothing waits on a cloud run or a review bot. It merges on your word, or by itself when the project's profile says so.
10. **The state lives in files:** the log, the evidence folder and the run file. Compacting or clearing the conversation loses nothing.

### Inside a `/graph` run

- **The lead plans, the builders build.** The lead writes one run file with the groups of work in the order a person meets them. One fresh `reviewer` on the strongest model reads only the plan and the list of designs, once, and answers in ten lines: what is missing, what is in the wrong order, what will be built twice.
- **Every builder gets a contract:** the goal, what to read, which files it may change, the checks that prove it is done, and how long its answer may be. Four builders at most work at once.
- **Nobody waits for the lead.** The lead writes the next briefs ahead into each builder's queue folder. When a builder finishes, a hook tidies what it left behind and hands it the next brief.
- **Nobody signs off their own work.** A builder compiles and moves on. The lead, or a `tester` that did not build it, compares the running app with the design and sends one list of exact fixes per group.
- **Every step that compiles is committed** on the feature branch, so a run that stops loses nothing.
- **The expensive checks come once, at the end,** in the same order as above.

## What is in the plugin

Skills and agents carry the plugin's name. `/kit:graph` and plain `/graph` start the same skill, unless your project or your own `~/.claude/skills` has one called `graph`; then the plain name is yours.

### Skills

| Skill | When you have | What happens |
|---|---|---|
| `/kit:ship-ticket` | A ticket, in Jira, Linear, GitHub Issues, GitLab, another tracker or a `TICKETS.md` file | The whole flow above, with a log and a gate for every phase. Comes with a device helper, a run timer and the lessons of earlier runs. |
| `/kit:ship-design` | A design, in Figma, Pencil, a page made in Claude, an HTML prototype or an export | Reads every value through the design's own reader, never off a screenshot. Plans all platforms together, builds, and compares the result on a device. |
| `/kit:graph` | A large task with separable parts | The run described above. Only you can start it. |
| `kit:design-gate` | Anything a person sees | Six gates: drawn, read, built, checked by somebody else, corrected, shown. The other skills and agents point to it. |
| `/kit:release-notes` | A release | Keeps what a person would notice or the business depends on, and writes every language folder that exists. |
| `/kit:architecture` | A new project, or one you do not know yet | Chooses an architecture with you, or writes down the one the code already follows, as one contract file with checks. Only you can start it. |

### Agents

| Agent | What it does | What it never does |
|---|---|---|
| `kit:builder` | Builds one part with its tests, inside a closed list of files | Commits, leaves its list, or judges its own screens |
| `kit:tester` | Works through a hand-test list on a device and returns a table with pictures | Changes code |
| `kit:reviewer` | Reads a finished part against its contract, or a plan once before a big module | Edits |
| `kit:scout` | Answers one question about a codebase and writes one fact file | Edits |

Each one names its own model and has a turn limit. Claude Code asks for the full name, so a rule or a brief says `kit:builder`, not `builder`.

### Commands

They are on the PATH in every Claude Code session. They also have fixed addresses, `~/.claude/bin/<command>`, for your terminal, your scripts and your Makefile. A file of your own at one of those addresses is left alone.

| Command | What it does |
|---|---|
| `dev` | Builds, tests, checks and runs any project through its own commands: Makefile, package.json, Xcode, Gradle, Flutter, .NET, Cargo, Go and Python. It runs one test or all of them, keeps the long output in a file, skips full tests that already passed on exactly the same files, and never deploys, releases or cleans. Where it guesses wrong, `dev init` writes `.claude/dev.json` for you to correct. |
| `heavy <command>` | One queue for builds, suites and renders of every session on the machine. Two run at a time, and a third while memory is not short. The next place goes to the session with the fewest running jobs, so one busy session never blocks the others. None starts below 10 GB of free disk. |
| `device` | The simulators and emulators that every session reuses, and the ones made for one task. `device done <task>` removes those. |
| `clean` | Sizes by kind, and deletes only the kinds you approved. Nothing is approved at the start. |
| `sync-setup` | Keeps files the same in several folders when they must be copied, keeps local parts local, and stops a private name or a key on its way to a public copy. Most people never need it. |

### Guards and hooks

| Hook | When it runs | What it does |
|---|---|---|
| `guard_shell.py` | Before a shell command | Refuses a force push, a push to `main` where work goes through `develop`, thrown-away work, a skipped git hook, a pull request that goes round the project's own gate, a heavy job outside the queue, and a new device when one exists. It reads the command as the shell does, so a quoted word in a commit message is not a command. |
| `guard_files.py` | Before an edit | Refuses edits to generated files and names what to edit instead. |
| `session_start.py` | When a session starts | Says where the work stands: the branch, the files not committed, the page that names the next step, the parts `dev` can build, jobs in the queue and a disk that is nearly full. |
| `builder_stop.py` | When a builder finishes | Tidies its scratch folder and hands it the next brief from its queue. |
| `setup_stop.py` | When a turn ends | Does nothing unless you use `sync-setup`; then a turn that changed a shared file does not end while the copies differ. |

### Rules and settings

- `kit/global-CLAUDE.md` is one page: writing, design first, the order of one task, reviews, tests, subagents, the second look, the machine, tokens, artifacts, recommendations and changes to the setup.
- `templates/settings/README.md` gives the reason for each setting: a compact window of 400,000 tokens, effort `high`, three subagents at once, an approval before any workflow, and key files that no session may open.
- `kit:Concise` is an output style for short answers that keep every caveat and every piece of bad news.

## Your project

The plugin is the same in every project. What belongs to one project stays in that project:

| File in the project | What it holds | Who writes it |
|---|---|---|
| `CLAUDE.md` | Its commands, hard rules, decisions and traps. Where it differs from the general rules, it wins. `templates/project-CLAUDE.md` is a model. | You |
| `.claude/rules/*.md` | Rules that load only when matching files are touched: architecture, design system, languages, platform parity. `templates/rules/` has outlines. | You, or `/architecture` |
| `.claude/dev.json` | What `dev` should run, when its own reading is not right | `dev init`, then you |
| `.claude/ship-ticket/profile.md` | Tracker, branches, platforms, commands, devices, languages, and who merges | `/ship-ticket`, with you, on its first run |
| `.claude/ship-design/profile.md` | Where the design is and how it is read, tokens, platforms, languages | `/ship-design`, the same way |
| `.claude/release-notes/profile.md` | Where the notes live, languages, the voice | `/release-notes`, the same way |
| `.claude/design-sources.md` | Where the designs are, and which script reads each one, when CLAUDE.md should not hold it | You |
| `.claude/settings.json` | Commands that no session may run there. `templates/settings/project-settings.json` is a start. | You |

`RULES.md` holds the working rules that one product runs on, each with its reason. Take the ones you agree with.

## A team

A rule that is copied into many repositories drifts, and nobody knows which copy is right. So a team's repository names this plugin and one exact version of it, and holds no copy.

1. In the repository, `.claude-plugin/marketplace.json` names the version:

```json
{
  "name": "your-team",
  "owner": { "name": "Your team" },
  "plugins": [
    {
      "name": "kit",
      "description": "The harness kit, at the version this team tested",
      "source": {
        "source": "git-subdir",
        "url": "https://github.com/mohammed-salah-zidane/claude-code-harness-kit.git",
        "path": "kit",
        "sha": "<the full 40 characters of the commit>"
      }
    }
  ]
}
```

2. The repository's `.claude/settings.json` switches it on:

```json
{
  "extraKnownMarketplaces": { "your-team": { "source": { "source": "directory", "path": "." } } },
  "enabledPlugins": { "kit@your-team": true }
}
```

3. Each person runs these two commands once, in the repository's folder:

```bash
claude plugin marketplace add "$PWD" --scope local
```

```bash
claude plugin install kit@your-team --scope project
```

4. A new version is a pull request that changes the `sha`, so the team sees it, tests it and can go back. After it is merged, each person runs `claude plugin update kit@your-team --scope project`. A line in the repository's own session start hook can say when the installed commit is not the one the file names.

A person who does not want the plugin switches it off with `claude plugin disable kit@your-team --scope local`. Someone who already has the kit for all their projects keeps their own copy there: when both are on, only one loads, and in our test it was the personal one. `claude plugin disable kit@harness-kit --scope local` makes the team's version load instead.

A plugin cannot bring a CLAUDE.md. Copy `kit/global-CLAUDE.md` into the repository if the team wants the general rules, name it in the repository's CLAUDE.md, and let `sync-setup` keep the two the same.

## What the installer does and does not do

- It prints its plan first. `--dry-run` stops there. Without `--yes`, it asks before it applies.
- It installs the plugin first. When that fails, it changes nothing else.
- It adds the settings you have not set and never changes one you did. It warns about four that cost tokens: `ENABLE_TOOL_SEARCH=auto`, `CLAUDE_CODE_SUBAGENT_MODEL`, `advisorModel`, and a compact window per model that wins over the general one.
- When your CLAUDE.md already has a section with the same heading as the kit's rules, it leaves the file alone and tells you the line to add.
- It copies `settings.json` and `CLAUDE.md` into `~/.claude/backups/harness-kit-<time>/` first, with a `RESTORE.md`.
- A second run prints "Nothing to add or update".
- It never writes a secret, starts an MCP server or removes a file of yours. `--target <folder>` tries all of it in a scratch folder.
- `--plugins core` also installs three plugins by other people that help in any project. [Everything the original setup runs](docs/original-setup.md) lists them, with the MCP servers and skills that are used beside the kit.

## Why it works this way

**1. On a long run, the cost is the context of each turn times the number of turns.** One large task, run as seven sessions, read about 7.0 billion cached tokens, because each session carried close to 500,000 tokens on every turn. So the compact window is smaller, unrelated tasks start in a clear conversation, and the state of long work is in files.

**2. What loads in every session is a budget.** CLAUDE.md holds what the code cannot say. Rules for one area load with the files they are about. Procedures are skills, which load when they are used. `/context` shows the result.

**3. Every step reads the whole conversation again.** Independent reads go together in one step. A build prints thousands of lines, so `dev` keeps them in a file and prints the result.

**4. Two builds at once finish sooner than four.** Several sessions on one machine slow each other down only through their heavy jobs. So the sessions all work at the same time, and the heavy jobs take turns in one queue, each session its own turn.

**5. Each check runs once, at the moment its result can no longer change.** Tests that run before the review's fixes run again after them. A review after every fix finds small things and starts new rounds. One batch, one quick review and one full run cover the same code.

**6. A script that refuses is worth more than a sentence.** A sentence is forgotten after a compaction. What must never happen is a guard or a deny rule. What needs judgment is one plain line, without capitals.

**7. The one who built it does not judge it.** A builder sees what it meant to build. So a screen counts as finished when somebody else compared it with its design in the running app.

**8. A helper is for parallel work, for a small main context, or for an independent look.** It does not give a better answer than the main session. It gets a short contract, and its result is checked before anything is built on it.

**9. One second look, before a big module.** Until December 2026 this was Claude Code's built-in advisor, called at three points. Each call reads the whole conversation again. Now one fresh reviewer reads only the plan, once.

**10. Nobody waits while other work remains.** Devices are made ready while the tests run. A question is written down, everything that does not depend on it is finished, and the questions go out once, each with a recommended answer. On one task of the size of a release, 464 minutes went to waiting for answers.

**11. A recommendation starts from the market.** It says how leading comparable products handle the same choice, with sources, and where the recommendation is behind one of them. What is not documented stays unknown.

**12. One source, read in place.** Until 24 December 2026 this setup was copied into three places, and a script kept 28 files the same. Now the plugin is read where it lives, and a team fixes the version it tested.

## What was measured and what was not

| Claim | Status |
|---|---|
| What the kit adds to the start of a session: under 4,000 tokens (its rules, four agents and four listed skills) | Measured with `/context` in an empty project on 24 December 2026, Claude Code 2.1.354. The same session holds about 27,000 tokens of Claude Code's own. |
| A helper starts at 9,700 to 12,500 tokens | Measured on 23 December 2026, one start of each agent. |
| The plugin works in an empty project | Tested on 24 December 2026 in fresh sessions: `/graph` and `design-gate` by their plain names, all four agents, a builder that took its second brief from the queue, a build outside the queue refused, the first lines of a session, and the rules. |
| `dev` on real projects | Run on 23 and 24 December 2026: an iOS app and an Android app (builds), a Flutter app (2,855 tests in 6 minutes), a website (602 tests), a proxy worker (177 tests) and a .NET API (build). |
| The installer | Seven tests with a stand-in for the `claude` command, and one real install into a scratch folder on 24 December 2026. |
| The guards, hooks and commands | Tested by `kit/hooks/test_setup.py`, in throwaway folders. |
| About 7.0 billion cached tokens for one large task | Measured from that task's transcripts, before the rebuild of November 2026. |
| One ticket on two platforms: 647 calls by the lead at about 177,000 cached tokens each, 260 of them a single read | Measured from its transcript on 3 December 2026. On the next seven tickets the share of single reads was 20% to 36%. The lead's model changed on the same day, so the rule is not the only difference. |
| One task of the size of a release: 912 minutes of tester time, 464 minutes of waiting for answers | Measured the same way. |
| The time this flow saves | Not measured. There is no pair of tickets that could be compared. |
| Two heavy jobs at a time, a third while memory is not short | Starting numbers, not a measured best. |
| Turns by session in the queue | On 24 December 2026 one session had sent 119 of the 135 jobs of the last 24 hours. The builds of another session waited over 5 minutes behind renders that ran 12 seconds. The wait with turns is not measured yet. |
| `/kit:ship-ticket`, `/kit:ship-design`, `/kit:release-notes` | The versions of one app ran 107, 9 and 7 times in a month. These general versions have not run from start to end yet. |
| `/kit:architecture` and the setup prompt | Written and checked, not run from start to end yet. |
| Windows | Not tried. |

## What is in the folder

| Path | What it is |
|---|---|
| `kit/` | The plugin: `agents/`, `skills/`, `hooks/`, `bin/`, `output-styles/`, and the rules in `global-CLAUDE.md`. |
| `.claude-plugin/marketplace.json` | Makes this folder a marketplace, so Claude Code can install the plugin from it. |
| `install.sh`, `scripts/install.py` | The installer. |
| `SETUP-PROMPT.md` | The prompt that has Claude measure, clean up and fit your setup. |
| `RULES.md` | The working rules of one product, each with its reason. |
| `templates/` | A model CLAUDE.md for a project, outlines for its rules, and the settings with their reasons. |
| `docs/original-setup.md` | Every plugin, MCP server, skill and tool the original setup uses beside the kit, with use counts, and what its rebuild changed. |
| `scripts/` | Four more scripts: which skills, agents and MCP servers you really use (`usage-count.py`), what a session cost (`session-cost.py`), the size and drift of a memory folder (`memory-check.py`), and an MCP server started with its key from the macOS Keychain (`start-from-keychain.sh`). They read files on your machine and send nothing anywhere. |

## Changing the kit

Change it here and nowhere else. A change works in the next session, or after `/reload-plugins`. Before a push, run both test files; each takes under a minute:

```bash
python3 kit/hooks/test_setup.py
```

```bash
python3 scripts/test_install.py
```

`claude plugin validate .` checks the plugin's own files. After each new Claude model, read the kit again and take out what the model no longer needs.

## Words used here

| Word | Meaning |
|---|---|
| Plugin, marketplace | A folder of skills, agents, hooks and commands that Claude Code loads together, and the list it is installed from. |
| Subagent, helper | A second Claude that Claude Code starts inside your session, with its own fresh context. It does one job and returns a short answer. |
| Contract, brief | What a helper gets in writing: its goal, what to read, which files it may change, the checks that prove it is done, and how long its answer may be. |
| Lead | The main session of a `/graph` run. It plans, checks and commits. |
| Hook, guard | A script that Claude Code runs by itself at a fixed moment. A guard is a hook that can refuse. |
| Compact window | The size at which Claude Code shortens the conversation to make room. |
| Profile | A small file that tells a skill how one project works. |
| Hand test | A test of a change as a person would do it, on a simulator, an emulator or a browser, with pictures as evidence. |

## Sources and credit

- Claude Code documentation: [plugins](https://code.claude.com/docs/en/plugins/overview.md), [best practices](https://code.claude.com/docs/en/best-practices.md), [costs](https://code.claude.com/docs/en/costs.md), [subagents](https://code.claude.com/docs/en/sub-agents.md), [skills](https://code.claude.com/docs/en/skills.md), [hooks](https://code.claude.com/docs/en/hooks.md), [model configuration](https://code.claude.com/docs/en/model-config.md).
- The graph pattern is Anthropic's orchestrator-workers pattern under a newer name. Two readable write-ups: [Graph Engineering with Claude Code](https://www.aibuilderclub.com/blog/graph-engineering-with-claude-code) and [five composable patterns](https://www.qawolf.com/blog/how-to-implement-graph-engineering-5-composable-patterns).
- Plugins, skills and MCP servers by other authors that this repository names belong to their authors, keep their own licences, and are not included.

## Feedback and contributions

If you run it, open an issue with your start-up numbers before and after, and anything the installer or the setup prompt got wrong on your machine. Pull requests that fix a wrong claim, a setting that has changed or a step that failed are welcome. Please name the Claude Code version you used.

## Licence

Made by Mohamed Salah ([mohammed-salah-zidane](https://github.com/mohammed-salah-zidane) on GitHub). MIT licence.
