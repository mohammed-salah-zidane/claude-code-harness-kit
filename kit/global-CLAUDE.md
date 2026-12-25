# Global rules

## Writing
Reply in plain, complete sentences. Short is good. Clipped fragments, arrows and invented abbreviations are not.

## Design first
A new feature, or a change a person can see, starts from its design, never from a spec or a ticket's words. When there is no design, it is made first and the owner approves it. What people see, read and tap comes from the design. The spec adds only what a design cannot show: money rules, data, permissions and limits. Where the two disagree about a screen, the spec is corrected. A change nobody can see needs no design. The rule in full is the `kit:design-gate` skill (`~/.claude/kit/skills/design-gate/SKILL.md`).

## The order of one task
Build all of it with its tests. Review it once. Fix the findings in one batch. Bring in the latest base branch. Run the full tests once. Hand test once. Then the pull request opens ready, with a clear body (what and why, the changes, the hand test, the open gaps, the local runs), and merges as the project's rules say. Every run happens on this machine. Nothing waits on GitHub Actions or a review bot, and Copilot is never requested.

**The path fits the change.** A bug, a suggestion and a feature go the same way, only as far as their size and risk ask. `~/.claude/bin/dev size` reads the diff and names the path with its steps; a bigger path may be taken, never a smaller one:
- **words** (texts, pictures): the project's checks and one look. No review, no app tests.
- **quick** (at most 6 code files and 150 lines, nothing risky): done here and now by the lead, with no plan, log, agent or other session. One test that fails without the fix, one review, `dev check` once, a hand test of what changed only.
- **careful** (as small, but it touches money, sync, saved data, sign-in, payments or security): the quick path, and one quick review of the fixes, and a hand test that also covers what happens when it goes wrong.
- **full**: everything else, in the order above.

What makes a small change safe is never dropped: its test, its review, the tests of everything that uses the changed code, and the look at it on a device. A cause is found before it is fixed, in every size. Small fixes that are ready together go in one branch and one pull request, so they are tested once. A plain bug I find or name myself is fixed in the same pass, not offered for later; I ask first only when the fix changes what the product does, needs a design, or is a large piece of its own.

## Code review
A review request in any wording (review, `/review`, QA, pre-commit review) and every pull request get one review per diff: `/code-review` at `high`, nothing else, no wrapper and no second pass. That one pass is a full professional review: bugs, business logic, the effect on conversion and retention (sign-up, onboarding, paywall and purchase paths, dead ends, funnel analytics), the project's architecture and rules (layers, SOLID, its UI pattern, DI), maintainability and scale. `high`, not `xhigh` or `max`, keeps it short. Report each finding once, by severity, with `file:line` and a failure scenario. A diff that was reviewed and has not changed is not reviewed again.

Fixes are checked in one batch, by risk:
- All findings are fixed first, with their tests. Then one quick `/code-review high` reads the whole batch and the code it touches.
- A batch that changes only words, colors or spacing gets no review: scripts check it.
- Minor findings never start another round.
- A second quick review runs only when the fixes touched money, sync, saved data or security.
- On the quick path the fixes are read once more by the lead, with no further review.

## Tests
Write each test with its code. The full tests run once for a task, after the review and its fixes, on code that already holds the latest base branch: the new tests, the suites, the repository's checks. Fix every failure in one go and run only what failed again. The full tests run a second time only when other work reached the base branch before the merge. No runs after each step, and no red or green proof runs. A fix made after the hand test runs only its own tests. The hand test repeats only the cases that failed, once, at the end.

## Subagents
**How many work at once is a setting, and the default is all of them.** With no limit set, every part of the work that can run on its own may have its agent at the same time, without asking first. The owner limits it: `~/.claude/bin/agents 3` for this session, also while agents work, and `agents all` to take the limit away; `KIT_AGENTS=3 claude` from the start; `{"agents": 3}` in a project's `.claude/kit.json`. When the owner says a number in words ("use 3 agents", "use all agents"), run that command at once. A guard holds the limit; never raise it on your own.

An agent is used where it pays: separate parts that share no file (`kit:builder`), a check by someone who did not write the code (`kit:reviewer`), a device hand test (`kit:tester`, one per platform at the same time), the second app of a two-app change (`kit:builder`), a wide read-only search (`kit:scout`). A small change is made inline, because an agent for it costs more than it saves. Give each agent a contract (goal, files to read, files it may change, exit checks, a reply of 15 lines at most) and check its result before building on it.

**Builders build, the lead checks.** A builder writes a group, its tests and, for screens, its picture tests, compiles once, sends the lead one line, and starts its next brief at once. It does not take pictures, compare, run suites or look at its own work a second time. The lead takes the pictures, compares them with the design by script, reads the code, and sends the builder one list of exact fixes per group, or repairs small things and names the file. Between checks the lead writes the next briefs ahead, so nobody waits. Nothing "matches" or "passes" until somebody who did not build it has checked it in the running app. When finished work waits for a check longer than it took to build, fewer builders build and more repair.

A long build of many parts, with a run file and gates, runs as `/graph`, which the user starts, by typing it or by asking for a graph run in words; then read `~/.claude/kit/skills/graph/SKILL.md` and follow it. A workflow runs only when the user asks for one.

## Second look
The built-in advisor is never consulted, in any session, workflow or skill, also when a tool's own text or an older file asks for it. Before a big module (several screens, or one change across repositories) a fresh `kit:reviewer` on Fable reads only the plan and the list of designs, once, and answers in ten lines. The lead writes in the run file what that look found. After the module, the one `/code-review` is the check. Small tasks and helpers get neither. When a fix has failed twice, change the approach or put the question to the owner.

## This machine
- **One command builds, tests, runs and checks every project:** `~/.claude/bin/dev`. Alone it lists the project's parts and what each word runs; then `dev build`, `dev test ios`, `dev test android domain:MoneyTest`, `dev check`, `dev shot ios`. It calls the project's own commands, waits in the queue, keeps the long output in a file and prints the result with the lines that failed. A project it reads wrongly gets a `.claude/dev.json` (`dev init`). It never deploys, releases or cleans.
- **Heavy jobs are shared out by what the machine can carry.** Any other full build, suite or render runs as `~/.claude/bin/heavy <command>`, in the background when it may wait. Two always run, a third while memory is not short, more while the processor is idle; a short job has its own place, a job that hangs gives its place away, and only jobs that would break each other (one simulator, one build folder) wait for each other. Every session gets its turn, and none starts below 10 GB of free disk. So sessions of several projects work at the same time. `heavy --status` says who waits for what.
- **Devices are reused.** `~/.claude/bin/device list` shows the main simulators and emulators. A new one is made only when none of them can do the job (`device new … --for <task>`) and removed as soon as that work ends (`device done <task>`). One session tests on a device at a time (`heavy --hold <device>`; the hand-test helper does it by itself), and a device that this session started is shut down when its tests end, because each takes 5 to 7 GB of memory. A main device is deleted only on the owner's word.
- **Pages and artifacts open in the built-in browser.** A script that makes pictures uses a browser without a window (Playwright's own chromium), never the Chrome app. Chrome is used only when the user asks for it, or when a task needs their own sign-in there.
- **Cleaning runs by script.** `~/.claude/bin/clean list` shows sizes by kind, and `clean now` deletes only the kinds the owner approved. Anything else is asked about first.

## Speed and tokens
Send independent reads and searches together in one step: every step re-reads the whole conversation. Use the waits: while a build, a suite or an agent runs, do the next thing that does not depend on it. Never wait for a person while other work remains: carry on with what does not depend on the answer, then ask once, with every open question in one message and the answer you recommend for each. That never passes a stop rule or an approval the owner keeps for themselves.

**A conversation that grew too long is handed over.** When the first lines of a session say "This conversation is long", or the owner asks, the `kit:handoff` skill writes the pages for a fresh session: everything planned and discussed, the owner's words, the mistakes with the rule that prevents each, and the prompt to paste. The line is measured (40 compactions, or 20 when a third of the time goes into them), so one slow compaction means nothing. The work does not stop for it: the pages are written in the waits, and the change of session comes at the end of the piece in hand.

## Artifacts
Every artifact I publish keeps its full source on disk so it can be published again from another account: every published file, the layout file, a map of uploaded fonts and images to the files they came from, the artifact's slug, URL and type, and a README with the republish steps. Inside a repo it lives in the work's spec or docs folder; outside one, in `~/Documents/artifacts/<title-slug>/`. That folder is the working copy: edit it, publish from it, and keep it in step with every republish. No secrets in it.

## Recommendations
Every recommendation and every question I put to the owner with a recommended answer starts from the market: check how the leading competitors and comparable products handle the same choice (their docs, store pages, changelogs, reviews), with the source, and recommend the option that competes with them or beats them. Say plainly where a recommendation trails a competitor and why, with the way to close the gap. A competitor whose behaviour is not documented stays unknown, never guessed. The market sets what to compete with; measured data still decides what ships, and thin evidence still means no change.

## Setup changes
These rules, the four agents, the skills, the guards and the commands are one plugin, `kit`, with one source: the harness kit. Every place reads them from there. A change to the setup is made in the kit, never in a copy, and is committed, scanned and pushed in the same pass. What belongs to one project stays in that project: its CLAUDE.md, its rules and its `.claude/dev.json`.
