# The whole flow

[Back to the front page](../README.md)

The [chart on the front page](../README.md#the-whole-flow) shows the same steps with their decisions.

1. **The problem is checked before the code.** `/ship-ticket` reads the ticket and its comments, finds the path a real person takes, and rejects a ticket that has none. The plan goes into a log in the project, not into a separate document.
2. **Then the design, before the plan.** For anything a person sees, the design is the source of the places, sizes, words, taps and motion. When there is no design, it is made first and you approve it. A spec adds only what a design cannot show: money rules, data, permissions and limits.
3. **The size decides who builds.** One change is built in the main session. One helper is fine for a second platform, a wide search or a device test. A task with several separable parts runs as `/graph`, and only you start one.
4. **All of it is built, with its tests, before anything is checked.** The case list for the hand test is written here too, while the change is fresh.
5. **One review.** `/code-review high` reads the whole change once, as a senior reviewer would: bugs, business rules, the product's key paths, the project's architecture, maintainability and scale.
6. **The fixes are one batch.** Everything the review found is fixed together, with its tests, and one quick review reads the batch. A batch of words, colors or spacing gets none. A second quick review runs only when the fixes touched money, sync, saved data or security. Minor findings never start another round.
7. **The tests run once, on the code that will be merged.** The latest base branch is merged in first. A suite that ran before the fixes would have to run again.
8. **One hand test per platform, side by side.** A `tester` agent works through the written cases on a simulator, an emulator or a browser and saves pictures. The list is a file that plays in one step, so the agent spends its time on the pictures and the failures. It never changes code. Only the cases that failed run again.
9. **The pull request opens ready, with its evidence:** what and why, the changes, the hand test, the open gaps and the local runs. Nothing waits on a cloud run or a review bot. When you work alone it then merges by itself, or on your word. In a team it waits: a teammate reviews it, and nothing merges before the approval. [One line in the project](projects-and-teams.md#who-merges) decides.
10. **The state lives in files:** the log, the evidence folder and the run file. Compacting or clearing the conversation loses nothing. When a conversation has become [too long](projects-and-teams.md#when-a-conversation-is-too-long), `/kit:handoff` moves the work to a fresh one at the end of a piece.

## A small change

The steps above are for a feature. A small fix keeps what makes it safe and drops what only a big one needs. `dev size` reads the diff and names the path, so nobody has to judge it by feeling:

| Path | When | What it keeps |
|---|---|---|
| words | only texts or pictures | the project's checks, one look |
| quick | at most 6 code files and 150 lines, nothing risky | a test that fails without the fix, one review, the tests once, a hand test of what changed |
| careful | as small, but it touches money, saved data, sign-in or security | the quick path, a second look at the review's fixes, and what happens when it goes wrong |
| full | everything else | all of the steps above |

Whoever builds may take a bigger path, never a smaller one. A project names its own risky folders in `.claude/kit.json`: `{ "careful": ["^api/ledger/"] }`. Small fixes that are ready together share one pull request, so they are tested once.

## Inside a `/graph` run

- **The lead plans, the builders build.** The lead writes one run file with the groups of work in the order a person meets them. One fresh `reviewer` on the strongest model reads only the plan and the list of designs, once, and answers in ten lines: what is missing, what is in the wrong order, what will be built twice.
- **Every builder gets a contract:** the goal, what to read, which files it may change, the checks that prove it is done, and how long its answer may be. Every part that is ready gets its builder at once, unless you [set a limit](projects-and-teams.md#how-many-agents).
- **Nobody waits for the lead.** The lead writes the next briefs ahead into each builder's queue folder. When a builder finishes, a hook tidies what it left behind and hands it the next brief.
- **Nobody signs off their own work.** A builder compiles and moves on. The lead, or a `tester` that did not build it, compares the running app with the design and sends one list of exact fixes per group.
- **Every step that compiles is committed** on the feature branch, so a run that stops loses nothing.
- **The expensive checks come once, at the end,** in the same order as above.
