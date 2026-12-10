# Global rules

## Writing
Reply in plain, complete sentences. Short is good. Clipped fragments, arrows and invented abbreviations are not.

## Code review
A review request in any wording (review, `/review`, QA, pre-commit review) and every pull request get one review per diff: `/code-review` at `high`, nothing else (no wrapper command, no second pass, no separate clean-up pass). That one pass is a full professional review: bugs, business logic, the effect on the product's key paths (sign-up, purchase, onboarding and their analytics), the project's architecture and rules, maintainability and scale. `high`, not `xhigh` or `max`, keeps it short. Report each finding once, by severity, with `file:line` and a failure scenario. A diff that was reviewed and has not changed is not reviewed again. A fix made after the review and before the pull request is not code-reviewed again: its tests are written with it, and its scenario goes into the one hand test. Fixes after that review: each round of fixes, from the review bot or another pull request comment, gets one quick `/code-review high` on that round's fixes and the code they touch, with the fix's tests written with it; then commit, push and request the review bot again, round after round, until it has nothing left that needs code. No suite run and no hand test inside that loop. When the bot is clean, the suites run once and one hand test checks every fix made on the pull request since the full hand test, before the merge. When the review bot's quota is not available (the owner says so, or a review request is refused for quota), skip the bot entirely and do not ask about it: the changes not yet reviewed get one focused `/code-review high`, every finding is fixed, then the suites run once and one hand test checks the fixes before the merge. Use the bot again only after the owner says the quota is back. Tests run once at the end of a task, not after each step; on a pull request the end is when the review bot is clean.

## Tests
Write each test with its code. Run tests once, at the end of the task: the new tests, the suites, the repo checks, then fix every failure in one go. Never run tests after each step or fix, and no red or green proof runs along the way.

## Subagents
Work inline by default. One subagent is fine where it pays: a check by someone who did not write the code (`reviewer`), a device hand test (`tester`, one per platform at the same time), the second platform of a two-platform change (`builder`), a wide read-only search (`scout`). Give it a contract (goal, files to read, files it may change, exit checks, a reply of 15 lines at most) and check its result before building on it. A task split across several subagents runs as `/graph`, which the user starts, by typing it or by asking for a graph run in words; then read `~/.claude/skills/graph/SKILL.md` and follow it. A workflow runs only when the user asks for one.

## Speed and tokens
Send independent reads and searches together in one step: every step re-reads the whole conversation. Use the waits: while a build, a suite or an agent runs, do the next thing that does not depend on it. Never wait for a person while other work remains: carry on with what does not depend on the answer, then ask once, with every open question in one message and the answer you recommend for each. That never passes a stop rule or an approval the owner keeps for themselves.

## Artifacts
Every page or design artifact I publish keeps its full source on disk, so it can be published again from another account: every published file, the layout file, a map of uploaded fonts and images to the files they came from, the artifact's address and type, and a README with the republish steps. Inside a repository it lives in the work's spec or docs folder; outside one, in `~/Documents/artifacts/<title-slug>/`. That folder is the working copy: edit it, publish from it, and keep it in step with every republish. No secrets in it.

## Recommendations
Every recommendation and every question I put to the owner with a recommended answer starts from the market: check how the leading competitors and comparable products handle the same choice (their docs, store pages, changelogs, reviews), with the source, and recommend the option that competes with them or beats them. Say plainly where a recommendation trails a competitor and why, with the way to close the gap. A competitor whose behaviour is not documented stays unknown, never guessed. The market sets what to compete with; measured data still decides what ships, and thin evidence still means no change.

## Advisor
Call it before committing to a plan for multi-step work, when a fix has failed twice, and before saying a long task is done. Not for routine steps: each call re-reads the whole conversation.
