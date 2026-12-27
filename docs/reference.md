# What is in the plugin

[Back to the front page](../README.md)

Four agents, seven workflow skills, eight guards and hooks that run by themselves, six small commands, one page of working rules and a set of tuned settings. They come from one developer's daily work on mobile apps, a website and two back ends, with everything specific to those products taken out.

Skills and agents carry the plugin's name. `/kit:graph` and plain `/graph` start the same skill, unless your project or your own `~/.claude/skills` has one called `graph`; then the plain name is yours.

## Skills

| Skill | When you have | What happens |
|---|---|---|
| `/kit:ship-ticket` | A ticket, in Jira, Linear, GitHub Issues, GitLab, another tracker or a `TICKETS.md` file | [The whole flow](flow.md), with a log and a gate for every phase. Comes with a device helper, a run timer and the lessons of earlier runs. |
| `/kit:ship-design` | A design, in Figma, Pencil, a page made in Claude, an HTML prototype or an export | Reads every value through the design's own reader, never off a screenshot. Plans all platforms together, builds, and compares the result on a device. |
| `/kit:graph` | A large task with separable parts | [A run with several builders](flow.md#inside-a-graph-run). Only you can start it. |
| `kit:design-gate` | Anything a person sees | Six gates: drawn, read, built, checked by somebody else, corrected, shown. The other skills and agents point to it. |
| `/kit:release-notes` | A release | Keeps what a person would notice or the business depends on, and writes every language folder that exists. |
| `/kit:handoff` | A conversation that has become too long | Writes what a fresh session needs: the state, everything you asked for, the mistakes with their rules, and the prompt to paste. [When it is due](projects-and-teams.md#when-a-conversation-is-too-long) is measured. |
| `/kit:architecture` | A new project, or one you do not know yet | Chooses an architecture with you, or writes down the one the code already follows, as one contract file with checks. Only you can start it. |

## Agents

| Agent | What it does | What it never does |
|---|---|---|
| `kit:builder` | Builds one part with its tests, inside a closed list of files | Commits, leaves its list, or judges its own screens |
| `kit:tester` | Works through a hand-test list on a device and returns a table with pictures | Changes code |
| `kit:reviewer` | Reads a finished part against its contract, or a plan once before a big module | Edits |
| `kit:scout` | Answers one question about a codebase and writes one fact file | Edits |

Each one names its own model and has a turn limit. Claude Code asks for the full name, so a rule or a brief says `kit:builder`, not `builder`.

## Commands

They are on the PATH in every Claude Code session. They also have fixed addresses, `~/.claude/bin/<command>`, for your terminal, your scripts and your Makefile. A file of your own at one of those addresses is left alone.

| Command | What it does |
|---|---|
| `dev` | Builds, tests, checks and runs any project through its own commands: Makefile, package.json, Xcode, Gradle, Flutter, .NET, Cargo, Go and Python. It runs one test or all of them, keeps the long output in a file, skips full tests that already passed on exactly the same files, and never deploys, releases or cleans. `dev size` reads the present change and names [the path it needs](flow.md#a-small-change): words, quick, careful or full. Where it guesses wrong, `dev init` writes `.claude/dev.json` for you to correct. |
| `heavy <command>` | Shares the machine between the builds, suites and renders of every session. Two always run, a third while memory is not short, and up to six while the processor is idle. A job that was short before has its own place, a job that hangs gives its place away, and two test runs on one simulator wait for each other while the rest goes past them. The next place goes to the session with the fewest running jobs. None starts below 10 GB of free disk. `heavy --hold <device>` keeps a simulator or an emulator for one session. [What it gains](why.md#what-was-measured-and-what-was-not) was measured. |
| `agents` | [How many agents](projects-and-teams.md#how-many-agents) may work at once in this session: `agents 3`, `agents all`. With nothing set there is no limit. |
| `device` | The simulators and emulators that every session reuses, and the ones made for one task. `device done <task>` removes those. |
| `clean` | Sizes by kind, and deletes only the kinds you approved. Nothing is approved at the start. |
| `release-main` | Moves `main` to `develop` in a project that [allows it](projects-and-teams.md#a-release-that-only-moves-main), after its checks passed. Without `go` it only shows what `main` would get. |
| `sync-setup` | Keeps files the same in several folders when they must be copied, keeps local parts local, and stops a private name or a key on its way to a public copy. Most people never need it. |

## Guards and hooks

| Hook | When it runs | What it does |
|---|---|---|
| `guard_shell.py` | Before a shell command | Refuses a force push, a push to `main` where work goes through `develop`, thrown-away work, a skipped git hook, a pull request that goes round the project's own gate, a heavy job outside the queue, and a new device when one exists. It reads the command as the shell does, so a quoted word in a commit message is not a command. |
| `merge_rule.py` | Before a merge | In a project that [waits for a teammate's review](projects-and-teams.md#who-merges), refuses a merge without the approval, an automatic merge and an approval given by Claude. In every other project it does nothing. |
| `review_rule.py` | Before a pull request opens or merges, by a command or an MCP tool | Refuses one with code in it when no `/code-review` of that work ran, in any project. Drafts, releases and texts need none, and `{"review": false}` in `.claude/kit.json` switches it off for a project. |
| `agent_limit.py` | Before an agent starts, and when it ends | Counts the agents of the session and refuses one above the limit you set. Without a limit it only counts. |
| `guard_files.py` | Before an edit | Refuses edits to generated files and names what to edit instead. |
| `session_start.py` | When a session starts | Says that the setup holds here and names the order of a task, whether the conversation has become so long that a handoff is due, then where the work stands: the branch, the files not committed, the page that names the next step, a limit on agents when one is set, the parts `dev` can build, jobs in the queue and a disk that is nearly full. |
| `builder_stop.py` | When a builder finishes | Tidies its scratch folder and hands it the next brief from its queue. |
| `setup_stop.py` | When a turn ends | Does nothing unless you use `sync-setup`; then a turn that changed a shared file does not end while the copies differ. |

## Rules and settings

- `kit/global-CLAUDE.md` is one page: writing, design first, the order of one task, reviews, tests, subagents, the second look, the machine, tokens, artifacts, recommendations and changes to the setup.
- `templates/settings/README.md` gives the reason for each setting: a compact window of 400,000 tokens, effort `high`, an approval before any workflow, and key files that no session may open.
- `kit:Concise` is an output style for short answers that keep every caveat and every piece of bad news.

## What is in the folder

| Path | What it is |
|---|---|
| `kit/` | The plugin: `agents/`, `skills/`, `hooks/`, `bin/`, `output-styles/`, and the rules in `global-CLAUDE.md`. |
| `.claude-plugin/marketplace.json` | Makes the kit's folder a marketplace, so Claude Code can install the plugin from it. |
| `install.sh`, `scripts/install.py` | The installer. |
| `SETUP-PROMPT.md` | The prompt that has Claude measure, clean up and fit your setup. |
| `RULES.md` | The working rules of one product, each with its reason. |
| `templates/` | A model CLAUDE.md for a project, outlines for its rules, and the settings with their reasons. |
| `docs/original-setup.md` | Every plugin, MCP server, skill and tool the original setup uses beside the kit, with use counts, and what its rebuild changed. |
| `scripts/` | Four more scripts: which skills, agents and MCP servers you really use (`usage-count.py`), what a session cost (`session-cost.py`), the size and drift of a memory folder (`memory-check.py`), and an MCP server started with its key from the macOS Keychain (`start-from-keychain.sh`). They read files on your machine and send nothing anywhere. |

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
