# Your project and your team

[Back to the front page](../README.md)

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
