# Why it works this way

[Back to the front page](../README.md)

**1. On a long run, the cost is the context of each turn times the number of turns.** One large task, run as seven sessions, read about 7.0 billion cached tokens, because each session carried close to 500,000 tokens on every turn. So the compact window is smaller, unrelated tasks start in a clear conversation, and the state of long work is in files.

**2. What loads in every session is a budget.** CLAUDE.md holds what the code cannot say. Rules for one area load with the files they are about. Procedures are skills, which load when they are used. `/context` shows the result.

**3. Every step reads the whole conversation again.** Independent reads go together in one step. A build prints thousands of lines, so `dev` keeps them in a file and prints the result.

**4. Two builds at once finish sooner than four, but a fixed number wastes a free machine.** Several sessions on one machine slow each other down only through their heavy jobs. So one manager starts as many as memory and processor carry. It knows from earlier runs which jobs are short, and keeps two test runs off one simulator.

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
| `heavy` as a manager instead of a queue with three places | Replayed on 25 December 2026 with 2,494 recorded jobs of one Mac: 60% less waiting in all (49 to 20 hours), short jobs done in half the time, long ones not later. The replay assumes how much processor and memory each kind of job needs; the version whose old waiting time comes closest to the real one is quoted. In two live runs of twelve small jobs each, short jobs behind a hanging one took about 2 s in the middle instead of 11 to 16 s, and everything was done at the same time as before. |
| When a conversation is too long | Read from 207 conversations of three weeks, 25 December 2026. Half of them were compacted three times or less, the longest 308 times. |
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

## Sources and credit

- Claude Code documentation: [plugins](https://code.claude.com/docs/en/plugins/overview.md), [best practices](https://code.claude.com/docs/en/best-practices.md), [costs](https://code.claude.com/docs/en/costs.md), [subagents](https://code.claude.com/docs/en/sub-agents.md), [skills](https://code.claude.com/docs/en/skills.md), [hooks](https://code.claude.com/docs/en/hooks.md), [model configuration](https://code.claude.com/docs/en/model-config.md).
- The graph pattern is Anthropic's orchestrator-workers pattern under a newer name. Two readable write-ups: [Graph Engineering with Claude Code](https://www.aibuilderclub.com/blog/graph-engineering-with-claude-code) and [five composable patterns](https://www.qawolf.com/blog/how-to-implement-graph-engineering-5-composable-patterns).
- Plugins, skills and MCP servers by other authors that this repository names belong to their authors, keep their own licences, and are not included.
