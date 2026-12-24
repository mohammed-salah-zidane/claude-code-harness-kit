# Installing the kit

[Back to the front page](../README.md)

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

The installer does three things. It adds the kit's folder as a plugin marketplace and installs the plugin `kit` from it. It adds one line to your `~/.claude/CLAUDE.md`, which reads the working rules from that folder. And it adds the settings you have not set yourself. Claude Code reads the plugin straight from the folder, so `git pull` is the whole update.

## Other ways to install

**The two lines on the front page, and the working rules.** Add this line to `~/.claude/CLAUDE.md`:

```text
@~/.claude/plugins/marketplaces/harness-kit/kit/global-CLAUDE.md
```

To update a plugin that was installed this way, run these two commands and restart Claude Code:

```bash
claude plugin marketplace update harness-kit
claude plugin update kit@harness-kit
```

**Have Claude audit your setup first.** Take this way if your `~/.claude` has grown over time and you want it cleaned up, not only added to. Open Claude Code in a project you work on often and say: `Read <path to the kit>/SETUP-PROMPT.md and follow it.` Claude measures your setup, shows you one plan of what to remove, keep and add, and waits for your go. It moves files to a backup and does not delete them.

**Coming from an older version of this kit.** Until 23 December 2026 the installer copied files into `~/.claude`. Run `./install.sh` again. It moves those copies to a backup folder, takes their hooks out of `settings.json`, and leaves any file you had changed.

## What the installer does and does not do

- It prints its plan first. `--dry-run` stops there. Without `--yes`, it asks before it applies.
- It installs the plugin first. When that fails, it changes nothing else.
- It adds the settings you have not set and never changes one you did. It warns about four that cost tokens: `ENABLE_TOOL_SEARCH=auto`, `CLAUDE_CODE_SUBAGENT_MODEL`, `advisorModel`, and a compact window per model that wins over the general one.
- When your CLAUDE.md already has a section with the same heading as the kit's rules, it leaves the file alone and tells you the line to add.
- It copies `settings.json` and `CLAUDE.md` into `~/.claude/backups/harness-kit-<time>/` first, with a `RESTORE.md`.
- A second run prints "Nothing to add or update".
- It never writes a secret, starts an MCP server or removes a file of yours. `--target <folder>` tries all of it in a scratch folder.
- `--plugins core` also installs three plugins by other people that help in any project. [Everything the original setup runs](original-setup.md) lists them, with the MCP servers and skills that are used beside the kit.
