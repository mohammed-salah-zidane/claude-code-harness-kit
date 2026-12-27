# Your project and your team

[Back to the front page](../README.md)

## Your project

The plugin is the same in every project. What belongs to one project stays in that project:

| File in the project | What it holds | Who writes it |
|---|---|---|
| `CLAUDE.md` | Its commands, hard rules, decisions and traps. Where it differs from the general rules, it wins. `templates/project-CLAUDE.md` is a model. | You |
| `.claude/rules/*.md` | Rules that load only when matching files are touched: architecture, design system, languages, platform parity. `templates/rules/` has outlines. | You, or `/architecture` |
| `.claude/dev.json` | What `dev` should run, when its own reading is not right | `dev init`, then you |
| `.claude/kit.json` | [Who merges a pull request](#who-merges), [how many agents work at once](#how-many-agents), [when a conversation is too long](#when-a-conversation-is-too-long), [which folders are risky](flow.md#a-small-change), and [whether a release only moves `main`](#a-release-that-only-moves-main) | `/ship-ticket`, with you, on its first run |
| `.claude/ship-ticket/profile.md` | Tracker, branches, platforms, commands, devices, languages | `/ship-ticket`, with you, on its first run |
| `.claude/ship-design/profile.md` | Where the design is and how it is read, tokens, platforms, languages | `/ship-design`, the same way |
| `.claude/release-notes/profile.md` | Where the notes live, languages, the voice | `/release-notes`, the same way |
| `.claude/design-sources.md` | Where the designs are, and which script reads each one, when CLAUDE.md should not hold it | You |
| `.claude/settings.json` | Commands that no session may run there. `templates/settings/project-settings.json` is a start. | You |

`RULES.md` holds the working rules that one product runs on, each with its reason. Take the ones you agree with.

## Who merges

One line in `.claude/kit.json` decides. Commit the file, so it holds for everyone who works in the repository:

```json
{ "merge": "review", "approvals": 1, "reviewers": ["mona", "sam"] }
```

| `merge` | What happens to a finished pull request |
|---|---|
| `auto` | It merges by itself when the review, the tests and the hand test passed. For one person; also what happens without the file. |
| `owner` | It waits for your word. |
| `review` | It waits for a teammate. Claude asks for the review, moves the ticket to "In review" and stops. |

With `review`, `approvals` says how many teammates (one, when it is left out) and `reviewers` says whom to ask. Without names, GitHub asks the code owners.

This is not only advice to the model. With `review`, a guard refuses these commands in every session:

- a merge before the approvals are there, while somebody asks for changes, or while a comment is open;
- a merge after code was pushed on top of the approval, because nobody has read that code yet;
- an automatic merge, and a merge with administrator rights;
- an approval given by Claude, and a push straight to the main branch.

Only people with write access count. The author and bots do not. The rule on the main branch counts too, so a branch cannot switch it off for itself. When GitHub cannot be asked, or the project is on GitLab, a teammate merges on the website.

A guard holds Claude, not people. To hold everyone, also switch on "Require a pull request before merging" for the branch on GitHub.

## A release that only moves `main`

Where work goes through `develop`, a guard refuses a push to `main`: an app's release command moves it. A website often has no such command, because its release is `main` at the same commit as `develop`. Such a project allows it, with the checks that must pass first:

```json
{ "release": ["npm run check", "npm test"] }
```

`release-main` shows what `main` would get. After your yes, `release-main go <commit>` runs the checks and moves `main` forward to the commit you saw. It never forces. It refuses when the line is missing on `develop`, when `develop` or the folder changed since, when a check changes a file, when `main` has commits that `develop` lacks, and in a project with `"merge": "review"`.

## How many agents

With nothing set there is no limit: every part of the work that can run on its own may have its agent at the same time. The only ceiling is Claude Code's own, 64 at the time of writing. You set a limit where you want one:

| Where | How |
|---|---|
| The session you are in, also while agents work | Say "use 3 agents" or "use all agents", or run `agents 3` or `agents all`. `agents` alone shows the limit and how many work now. |
| A new session | `KIT_AGENTS=3 claude` |
| Everybody in a project | `{ "agents": 3 }` in `.claude/kit.json` |

The first one that is set counts, from the top. A guard refuses an agent above the limit, and Claude waits or does that part itself. Agents that already work when you lower the limit finish their job.

More agents finish sooner and use more tokens. Builds and tests still wait in the shared queue, so many agents do not mean many builds at once. The limit does not count the agents of a workflow; `CLAUDE_CODE_WORKFLOW_MAX_CONCURRENT_AGENTS` does that.

## When a conversation is too long

A conversation is compacted when it is full. After dozens of times it reads files again at every turn and forgets decisions. After each compaction a script reads the session's own log. It asks for a handoff when one of these is true:

- the conversation was compacted 40 times;
- from 20 times on, a third of the time since the last 15 went into compacting and finding the way back.

On 207 conversations of three weeks this named 14, after 2 to 22 hours of work. Nothing is stopped. Claude goes on with the piece in hand, writes the pages while builds run, and gives you the prompt for a fresh session at the end of that piece. `/kit:handoff` does the same whenever you want it. The pages lie in `.handoff/`, which git ignores.

`{ "handoff": 25 }` in `.claude/kit.json` sets another number, and `{ "handoff": false }` switches it off.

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
