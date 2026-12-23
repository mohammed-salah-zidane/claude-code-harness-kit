# Everything the original setup runs

This is the whole setup the kit comes from, global and per project, with the one thing worth knowing about each. It is a record of what one developer runs for a mobile app on iOS and Android, with its website, store listings and videos. It is not a list to install: run `scripts/usage-count.py` on your own logs and let your numbers decide.

"Runs" are counted with `scripts/usage-count.py` from the transcripts on disk, 7 November to 7 December 2026: the times the model invoked a skill plus the times it was typed as a command, old and new names summed. The rebuild was on 23 November, so the first 16 days include tools removed since. For an MCP server, the number is tool calls. A dash means the tool leaves no countable trace, or was not counted.

## The kit

| Item | Runs, 7 November to 7 December 2026 |
|---|---|
| `/ship-ticket`, the version of that one app | 107 |
| `/ship-design`, the version of that one app | 9 |
| `/release-notes`, the version of that one app | 7 |
| `/graph` | 2 |
| `/architecture` | 0 |
| `builder`, `tester`, `scout`, `reviewer` | 243, 201, 75, 28 |

The `design-gate` skill, the guards and the commands (`dev`, `heavy`, `device`, `clean`, `sync-setup`) came on 23 December, after this count.

## Plugins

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

## MCP servers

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

## Skills by other authors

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

## Skills that come with Claude Code or the claude.ai account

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

## Commands and hooks

| Item | Scope | The one thing to know |
|---|---|---|
| 25 release commands (`/full-release`, `/beta`, `/submit-review`, `/finish-release`, `/whats-new` and their Android twins) | One project | Thin wrappers over Fastlane lanes; the lanes hold the logic and the safety checks. Not included, because each wraps one project's Fastfile. Runs: `/full-release` 10, `/finish-release` 8, `/android-finish-release` 6, `/android-full-release` 5, `/cancel-resubmit` 3, `/android-cancel-resubmit` 2. |
| `/ios-dead-code`, `/android-dead-code` | Every project | Start the dead-code skills with the right verification gates. |
| One more `PreToolUse` hook on Edit and Write | One project, by a path check inside it | Blocks a few Swift patterns that the project's rules forbid. Not included: `/architecture` sets up the hook your own rules need. |

## Command-line tools the flow relies on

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

## Removed in the rebuild, and why

- **Three plugins that acted through hooks on every session:** superpowers (a skill check before every reply), caveman (a compressed talking style on every prompt) and ponytail's standing mode (a minimal-code persona in every session and subagent). All three do what they promise, and many people like them. In this setup their always-on text cost more than it gave, so they went; ponytail's review skill was kept as a single file.
- **Plugins that duplicated a built-in command or another plugin:** a review toolkit, a review plugin, a simplifier, a second copy of a cloud plugin, and copies of skills that also arrive through the account.
- **86 personal skills with no run in the logs:** twenty skills for delegating to other coding tools, skills for platforms not in use, an SEO set, most of a design family.
- **Old agents with "use proactively" descriptions.** The four kit agents replaced them.
- **MCP servers that failed to connect in every session,** and four that were global but used in one project or none.
- **A test tool no longer in use,** with its flows, scripts and shell profile lines.
- **About 500 one-off or risky permission rules.**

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
