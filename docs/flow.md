# The whole flow

[Back to the front page](../README.md)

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

## Inside a `/graph` run

- **The lead plans, the builders build.** The lead writes one run file with the groups of work in the order a person meets them. One fresh `reviewer` on the strongest model reads only the plan and the list of designs, once, and answers in ten lines: what is missing, what is in the wrong order, what will be built twice.
- **Every builder gets a contract:** the goal, what to read, which files it may change, the checks that prove it is done, and how long its answer may be. Four builders at most work at once.
- **Nobody waits for the lead.** The lead writes the next briefs ahead into each builder's queue folder. When a builder finishes, a hook tidies what it left behind and hands it the next brief.
- **Nobody signs off their own work.** A builder compiles and moves on. The lead, or a `tester` that did not build it, compares the running app with the design and sends one list of exact fixes per group.
- **Every step that compiles is committed** on the feature branch, so a run that stops loses nothing.
- **The expensive checks come once, at the end,** in the same order as above.
