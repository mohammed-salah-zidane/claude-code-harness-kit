# Claude Code harness kit

A Claude Code plugin that takes a ticket or a design to a reviewed, tested pull request, and lets several sessions share one machine.

[![Version](https://img.shields.io/github/v/release/mohammed-salah-zidane/claude-code-harness-kit?label=version&style=flat-square&labelColor=14211b&color=2f7257)](https://github.com/mohammed-salah-zidane/claude-code-harness-kit/releases/latest) [![License: MIT](https://img.shields.io/badge/license-MIT-2f7257?style=flat-square&labelColor=14211b)](LICENSE)

<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/images/card-phone-dark.svg">
  <source media="(max-width: 600px)" srcset="docs/images/card-phone-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/card-dark.svg">
  <img width="100%" src="docs/images/card-light.svg" alt="A job card for ticket ABC-123, started with /kit:ship-ticket. Ticket: the problem is checked before the code. Design: every value is read from its source. Build: all of it, with its tests. Review: the whole change, once. Tests: once, on the code that will merge. Hand test: on a device, by someone who did not build it. Pull request: opened ready, with its evidence, then merged.">
</picture>

## Install

Type these two lines in Claude Code:

```text
/plugin marketplace add mohammed-salah-zidane/claude-code-harness-kit
/plugin install kit@harness-kit
```

Restart Claude Code, open a project and type `/kit:ship-ticket` with a ticket. The first run asks how the project works and saves your answers. You need Python 3, and macOS or Linux.

The working rules and the tuned settings are a second step: see [the full setup](docs/install.md). It shows its plan first and backs up what it changes.

## The whole flow

<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/images/flow-phone-dark.svg">
  <source media="(max-width: 600px)" srcset="docs/images/flow-phone-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/flow-dark.svg">
  <img width="100%" src="docs/images/flow-light.svg" alt="The whole flow. Before the code: a ticket, a bug or an idea is checked. If it is not real, the work stops with the reason on the ticket. If a person can see the change, its design comes next; when there is none, it is made first and you approve it. Then the plan. The code: one change is built whole, with its tests. Several parts run as /graph: one second look at the plan, builders with contracts, and the lead checks every part. The checks, each once: one review of the whole change, all fixes in one batch with one quick review, the latest base branch and then the full tests, one hand test per platform, and a pull request that opens ready with its evidence. Then the merge: by itself for one person, after a teammate approved it in a team.">
</picture>

[Every step in words](docs/flow.md), and what happens inside a `/graph` run. [A small fix](docs/flow.md#a-small-change) takes a lighter path: `dev size` reads the change and names it.

## Two sessions, one machine

<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/images/demo-phone-dark.svg">
  <source media="(max-width: 600px)" srcset="docs/images/demo-phone-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/demo-dark.svg">
  <img width="100%" src="docs/images/demo-light.svg" alt="A recording. Two Claude Code sessions run their tests at the same time. The first holds both places in the queue, the second gets the next free one, and a guard refuses a forced push.">
</picture>

Builds and tests of every session are shared out by one manager, [by what the machine can carry](docs/reference.md#commands). Session 1 holds both places here, and session 2 still gets the next free one, before session 1's third job. Then a guard refuses a forced push. These are the kit's real commands in two small demo projects, with long lines shortened.

## What you type

- **`/kit:ship-ticket ABC-123`** checks that the problem is real, builds every part, and takes it through one review, one full test run and one hand test to the pull request. It works with Jira, Linear, GitHub Issues, GitLab or a `TICKETS.md` file.
- **`/kit:ship-design <link>`** reads every value from Figma, Pencil or an HTML prototype, never off a screenshot. Then it builds the design and compares the result on a device.
- **`/kit:graph`** gives each part of a large task to a builder with a written contract. Somebody else checks each part.
- **`/kit:release-notes`** keeps what a person would notice, and writes every language the project has.
- **`/kit:handoff`** moves a conversation that has become too long to a fresh one: the state, everything you asked for, the mistakes with their rules, and the prompt. A script measures when it is due.
- **`/kit:architecture`** chooses an architecture with you, or writes down the one the code already follows.
- **`dev test`** finds the project's own test commands, waits for a free place, and prints only the result and the lines that failed. `dev build` and `dev check` do the same, and `dev size` says how much checking a change needs.

## What it refuses

A sentence in a prompt is forgotten. A script that refuses is not. The guards stop these before they run, in every session:

- a forced push, or work thrown away
- a skipped git hook
- an edit to a generated file, with the name of the file to edit instead
- a heavy build outside the queue
- a pull request with code that nobody ran `/code-review` on
- in a team: a merge before a teammate approved the pull request

Working alone, a finished pull request merges by itself. In a team it waits for its review. [One line in the project](docs/projects-and-teams.md#who-merges) decides.

Every part of the work that can run on its own gets its own agent, as many as it needs. Say "use 3 agents", or run `agents 3`, at the start or while they work, and a guard [holds that number](docs/projects-and-teams.md#how-many-agents).

## What is not proven yet

`ship-ticket`, `ship-design` and `release-notes` are general versions of three skills that ran 107, 9 and 7 times in one month on one app. The general versions have not run from start to end yet. The time this flow saves is not measured, and Windows is not tried. [Everything that was measured](docs/why.md#what-was-measured-and-what-was-not) has its date and its source.

## Read more

- [Installing](docs/install.md): the full setup, updates, and what the installer never does
- [The whole flow](docs/flow.md): every step from the design to the merge, and a `/graph` run from the inside
- [What is in the plugin](docs/reference.md): seven skills, four agents, six commands, eight hooks, and the words used here
- [Your project and your team](docs/projects-and-teams.md): the files that stay in the project, and one fixed version for a team
- [Why it works this way](docs/why.md): twelve reasons, the measurements and the sources
- [Everything the original setup runs](docs/original-setup.md): plugins, MCP servers and skills beside the kit, with use counts
- [Changing the kit](CONTRIBUTING.md): the tests to run, and what feedback helps

## Licence

Made by Mohamed Salah ([mohammed-salah-zidane](https://github.com/mohammed-salah-zidane) on GitHub). MIT licence.
