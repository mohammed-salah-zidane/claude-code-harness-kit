# The working rules

These are the rules one product has run on, with the stack and the architecture taken out. Each one was added after something went wrong without it. Take the ones that fit your work, put them in your own words in your project's CLAUDE.md, and leave the rest.

There is no architecture here on purpose. `/architecture` (in `kit/skills/architecture/`) chooses one for a new project or learns the one your project already has, writes it down, and sets up the checks that keep work inside it.

## How work is done

| Rule | Why |
|---|---|
| Propose before implementing anything that was not explicitly approved. Wait for a go. | A wrong direction is cheapest to stop before the first edit. |
| Deliver every requested part, or name it as not done with the reason. Never drop a part because it looks derivable, covered elsewhere, risky or out of scope: explain the concern and ask. | The person who asked decides the scope. A silently dropped part is found late. |
| Check a ticket's premise before working on it: can a real person reach it, does something already prevent it, does the ask fit the product. A ticket with no user path is rejected with the traced proof, and costs no code. | Tickets written from reading code are often wrong about the running app. |
| For a bug a customer reported: prove the cause, look at how comparable products behave, and judge by what users expect. | The reported symptom is rarely the cause. |
| A new feature, or a change a person can see, starts from its design, never from a spec or a ticket's words. With no design, it is made first and the owner approves it. The spec adds what a design cannot show: money rules, data, permissions, limits. | A screen built from sentences is designed twice, and the design somebody worked on is ignored. |
| Builders build, somebody else checks. Nobody signs off their own screen, and nothing "matches" until it was compared in the running app. | A builder sees what they meant to build. |
| Claim only what you ran in this session and read the result of. Otherwise write "not run" and why. | A summary that sounds finished is not evidence. |
| A change a person can see is hand tested on every platform it touches before it is merged or called done. | Unit tests do not show a clipped label or a dead button. |
| A review comment ends in a code change or in the owner's decision. It is not answered and left. | A reply leaves the code as it was, so the problem the reviewer found is still there. |
| Fix what you find. A real bug, a red test, a stale comment or dead code met on the way is fixed in the same pass, with the same checks as the requested work. Anything that cannot be fixed safely is named out loud. | "Not in this diff" leaves things broken for the next person. |
| One review per diff: one pass in a fresh context that covers bugs, business logic, the project's rules, maintainability and scale. Never a skim, and never a second pass on code that has not changed. | Two overlapping reviews cost twice and report the same finding twice. |
| Write the tests with the code and run the full suites once for a task: after the review and its fixes, on code that already holds the latest base branch. The fixes are made in one batch and read by one quick review; a batch of words, colors or spacing gets none. A fix made after the hand test runs only its own tests, and only the failed cases run again. | Re-running the whole suite or the whole review after every small change is where long tickets lose their days, and a suite that ran before the fixes proves the wrong code. |
| The path fits the change. A script reads the diff and names it: texts, quick, careful or full. A small fix keeps its test, one review, the tests of everything that uses the changed code, and a look on a device; it drops the plan, the log, the agents and the rounds. Small fixes that are ready together share one pull request. | An 87-line fix took three hours, nearly all of it full test runs and waiting for them. The red runs of those days were all in test groups that the change could reach. |
| Use the waits: while a build, a suite or a helper runs, do the next thing that does not depend on it. Keep two briefs ahead for every builder. | The idle time between two steps is often longer than the steps. |
| Never wait for a person while other work remains. Finish what does not depend on the answer, then ask once, with every open question and the answer you recommend for each. | One release-size task waited 464 minutes for answers. |
| After a fix, run again only the failed cases and the cases that exercise what the fix changed. | A scenario that passed on code that did not change proves nothing a second time. |
| Send independent reads and searches together in one step. | Every step re-reads the whole conversation. |
| In a long session, keep a handoff file current: what is done, what is next, what is decided. | It is what a new session, or this one after a compaction, continues from. |
| A conversation that a script measures as too long is handed to a fresh session at the end of the piece in hand, never in the middle: the plans, the owner's words, the mistakes with their rules, and the prompt (`/kit:handoff`). | One conversation was compacted 308 times in 46 hours. |
| A hand test is played from a file, each case from its own screen, and a person or an agent looks at the pictures and the failures. | Tapping through an app one thought at a time took a tester two minutes for each screen. |
| Commit only on a feature branch and only this session's files, never another session's. A ticket or a `/graph` run commits each step that compiles; other work is committed when the owner asks. No destructive git. | Uncommitted work is often the only copy, and several sessions may share one tree. |
| Builds, tests and checks go through one command (`dev`) that prints only the result. | A build prints thousands of lines; every one of them is read again on each later step. |
| Heavy builds, suites and renders are shared out by one manager for the whole machine (`heavy`): two at a time, more while memory and processor are free, and two test runs never on one simulator. Every session gets its turn. | Four builds at once finish later than two and two, and the machine stops answering. Two test runs on one simulator end each other. |
| Simulators and emulators are reused. A new one is made only when none fits, and removed when its task ends (`device`). Cleaning deletes only kinds the owner approved (`clean`). | Each one costs gigabytes, and a full disk stops every session. |
| A rule that must never bend is a script that refuses, not a sentence. | A sentence is forgotten after a compaction. |
| Separate parts of the work get their own subagents at the same time, with no limit unless the owner sets one (`agents 3`). Each has a contract, and its result is checked before anything is built on it. A small change is made inline. | Parts that do not depend on each other finish sooner side by side. A helper costs tokens and starts with no context, so it must be worth it. |
| Every recommendation, and every question asked with a recommended answer, starts from the market: how the leading competitors and comparable products handle the same choice, with sources. Recommend what competes with them or beats them, say where it trails and why, and leave undocumented behaviour unknown. | A recommendation made without that check can fall behind a competitor the customer already uses, and nobody sees it until the customer compares. |
| Suggest only what measured data supports. A proposed change comes with its baseline number, how it will be compared (a split or a holdout) and the result that would count as failure, all stated before it ships. When the data shows nothing, recommend leaving things as they are. | Several changes shipped together with no holdout cannot be judged, and a suggestion reversed a month later costs a release and the owner's trust. |
| An earlier suggestion that turns out wrong is said to be wrong once, with the numbers, and is not replaced by another guess. | A flip without numbers is a second guess, not a correction. |
| A proposal that touches a screen comes with a ready design of that screen in the product's own style, not only a written report. | A report cannot be judged the way a screen can. |
| Keep the backlog lean: merge tickets about the same thing, and batch very small fixes into one ticket with a rule for what may join it and when an item leaves it. Never drop valid scope in a merge. | Each ticket costs one full run of build, tests, review and hand test. |
| When the owner stops a test run, stop only your own process, commit only your own files, and say which tests did not run. | Other sessions may be running their own suites on the same machine. |

## Code

| Rule | Why |
|---|---|
| One architecture, written down and checked. New code follows the contract, not the nearest example. | The nearest example is sometimes the old pattern. |
| Search before adding. If a helper, a component or a type already exists, use or extend it. One component per file. | Re-implementing what sits a few files away is the most common waste. |
| One module owns each external service: its address, wire format, authentication, timeouts and error translation. Everything else hands it typed requests and gets typed results. Every caller is tested against a fake of it; the module itself is tested on the wire. | A change in the service then touches one place, and nothing else can drift. |
| Money is never held in a floating-point type. | Rounding errors in money are bugs users see. |
| The system's own error text never appears on a screen. Log it, and show the product's own sentence. | Raw error text is unreadable, untranslated, and sometimes private. |
| A feature that stores data is covered by sync, backup and export from its first version, where the product has those. | Adding it later means some users have already lost data. |
| No comments that restate the code or narrate the change. No compatibility shims and no "deprecated" markers in code you own: move the callers and delete. | Dead paths are read, maintained and broken for nothing. |
| New measurement never costs the user speed, and every important journey stays traceable. | Instrumentation that slows the first screen costs more than it tells. |
| The live product stays stable. No change in what it does for existing users without a go. Never take something away from a paying user. | Users who lose something they relied on are slow to trust the product again. |
| Use the current stable version of a dependency, and check its present documentation before using an interface from memory. | Interfaces change between versions, and what a model remembers of them is often out of date. |

## Interface and words

| Rule | Why |
|---|---|
| Every colour, font, spacing, radius, shadow, animation and loading state is a design-system token. | One raw value is the start of a second visual language. |
| The design source is the visual truth. The code changes to match it. | Otherwise the two drift and nobody knows which is right. |
| Never invent a screen, a state, a control, copy, a colour, an asset or a threshold. If the design lacks it, ask. | Invented interface is the most repeated failure, and the hardest to notice. |
| Never add a field whose value is unknown or not needed. | Every field is a question the user has to answer. |
| Light and dark, always. Accessibility basics, always. | They are cheap at build time and expensive afterwards. |
| A skeleton for data that is loading. A spinner for an action in progress. | The two tell the user different things. |
| "Improve" means redesign what is there, not add another card. | Additions pile up; the screen gets worse. |
| A design exploration is one concept, built from the product's own behaviour, playable, with real layout and assets, and checked before it is shown. | A board full of text cannot be judged. |
| No hardcoded user-visible string. Every new string exists in every supported language before the work counts as done. | A missing language is found by a user, not by a test. |
| Copy is transcreated, not translated: written fresh for each language's reader, in the register chosen for that language. | Word-for-word copy reads as foreign. |
| New copy takes the shape of its sibling strings. Read the strings of the same family first, name their pattern in one line, then offer two or three options in it and recommend one. No word the title already says; no date or time word unless it is always true. | Options written from scratch get rejected round after round. |
| A preview or mockup takes every colour, radius and font from the code's token files, every existing sentence from the string files, and every component's look from its source file. Every option sits inside the screen it belongs to. Check the token file, not a rules document about it. | A rules document can be out of date; the token file is what ships. |
| A design must not look generated: start from the product's tokens and its real data, give each screen one clear number drawn from that data, and avoid gradient hero cards, glow, glass, emoji icons and stacks of identical cards. | A generic look loses to every competitor that has a voice. |
| Never redraw a logo or a brand mark. Use the file. | A redrawn mark is a different mark. |
| Every published page or design artifact keeps its full source on disk (each published file, the layout, a map of uploaded images and fonts to their files, the artifact's address and a README with the republish steps), so it can be published again from another account. | A page that lives only on a service is lost with the account. |
| Copy should not read as machine-written, and it claims only what the user's own data supports. | People stop reading text that sounds generated, and stop trusting text that guesses. |
| Release notes say only what a person would notice, or the business depends on. | Nobody wants the plumbing. |

## More than one platform

| Rule | Why |
|---|---|
| The platforms are built in step, not one after the other. One plan covers both. | A port done later is done from memory. |
| Neither platform is the source of truth by default. Whichever side already has the behaviour is the contract. Where both have it and disagree, one is wrong: decide which, and fix that side. | "Follow the other platform" copies its bugs. |
| Copy, backend field names, analytics names, stored identifiers and numeric policy are shared values with exactly one definition per platform, and they match. | A renamed field on one side breaks sync silently. |
| Read the matching implementation on the other side before touching either. | The same feature often hides a decision made once. |

## Secrets, accounts and environments

| Rule | Why |
|---|---|
| No secret in a project file. Keys live in the system keychain or in an environment variable set outside the repository. | A file gets read, printed, copied and committed. |
| Test credentials live in the system keychain, and a small loader script puts them in the environment of the one command that uses them, chained with `&&` so a missing value stops it. A password is typed only after a fresh screen read shows the password field focused. They are never printed, and never copied into code, tests, notes or a service other than the product's own sign-in. | A password that appears once in a log is no longer a secret, and a password typed into a plain field is printed by the next screen read. |
| Reuse the simulators and emulators that exist. Create one only when none can run a scenario, record it, and remove only that one at clean-up. Never erase a shared one. | Shared devices hold other sessions' sign-ins and data. |
| Never change a test account's password or delete it. Create a throwaway account for a destructive test. | The next test run depends on that account. |
| A development build talks to a development backend. It fails on purpose when that backend is not configured. | The alternative is test data in production. |
| Never clean up a device, an emulator or its data after a test unless asked. | The state left behind is often the evidence. |

## Where each rule should live

| Kind of rule | Put it in | Because |
|---|---|---|
| Applies to every task in the project, and you have corrected it more than once | `CLAUDE.md`, one line, numbered | It loads in every session, so it must be short. |
| Applies to one area of the code | A file in `.claude/rules/` with a `paths:` list | It loads only when that area is touched. |
| A procedure with steps | A skill | It loads only when it is used. |
| Can never bend | A hook, a permission deny rule, a linter rule or the build | Claude Code or the compiler enforces it, whatever the model decides. |
| A correction or a decision with a story behind it | A memory note with "why" and "how to apply" | The reason is what lets the next session judge an edge case. |

A rule that keeps being missed is in the wrong place. Either the file it sits in has grown too long, or it belongs one row further down this table.

## Memory that stays useful

Claude Code's auto memory keeps one note per fact and an index, `MEMORY.md`, that loads in every session of the project. The setup this comes from kept 536 notes for one product, written since July 2026; the index was 22.9 KB on 7 December 2026, and an archive index of 130.6 KB held the rest, read only by search. These practices kept it usable:

| Practice | Why |
|---|---|
| One fact per note, with its type (user, feedback, project, reference), the date in the file name, and for a correction or a decision a **Why** and a **How to apply** line, quoting the owner's words where they decided something. | The reason is what lets a later session judge an edge case the note did not foresee. |
| A correction also records what was wrong before ("before this, I had said …"). | Otherwise the next session repeats the same mistake with the same confidence. |
| The index holds one short line per note, grouped: rules in force, shipped work to read before touching an area, references. Keep each line under about 150 characters; the detail lives in the note. | The index is paid for on every turn; the notes only when read. |
| When a group ages (tickets merged and released, references unused), move its lines to an archive index and leave one pointer line that names the section to search. | The archive keeps the history findable without loading it. |
| A rule repeated in several notes moves into CLAUDE.md as one line, and its notes move to the archive with a pointer saying so. | Two copies of a rule drift apart. |
| Never save what the code or the git history already records, a secret, or text a tool returned. Convert relative dates to absolute ones. | A stale or leaked note is worse than none. |
| Before acting on a remembered file, flag or setting, check it still exists. | Notes describe the day they were written. |
| Check the cost after each clean-up: `/context` lists the memory files, and `scripts/memory-check.py` reports the index size, overlong lines, notes the index does not list and links that point nowhere. | A memory folder grows by a few notes a day; without a check, the index doubles before anyone notices. |
