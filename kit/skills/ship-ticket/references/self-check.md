# Self-check before the suites

Read your own diff against these lines at the end of phase 5. Each line is a class of mistake that a review or a hand test caught on an earlier ticket, where a check while writing would have cost nothing. These come from one product; replace them with your own as your runs teach you (rule 9), and keep the list to one screen.

## Events and reporting
- An event that waits for an answer (a store, the network): can a tap, a close or another event be recorded before it?
- A property that reports another system's answer: what is sent when that call failed or never ran? Send nothing, not a default.
- A "report once" mark: does sign-out, an account reset or a rebuilt root wipe it, or run the report again?
- A screen or "seen" event: can it fire under a sheet, on another tab, or on a launch nobody sees?
- The same event from two layers: search the event name in the whole app before adding it.
- Every platform sends the event at the same moment, with the same name and properties.

## State and lifecycle
- An object that observes or reports: who stops it when its root is rebuilt, and does the old one keep running?
- A second tap while the first action still waits: refused, queued or replaced, and the same on every platform?
- A flag read later than it was written: can it be stale by then?
- A reset on reconnect or a new session: which event replaces the state it clears, and is that event sure to come? Never clear an error into an empty screen.
- A signal named "completed" or "failed": does it mean the step this feature cares about, or every step? Read what sets it.
- A new second caller of existing work (a retry button beside a background job): is that work safe to run twice at once?
- Launch work that deletes or rewrites from what the device holds: can it judge a partial copy before the account's first download, and push the deletion to the server?
- A silent fallback turned into a refusal makes every caller's failure path live: read each caller's error handling and what ran before the call.
- Work queued behind a lock re-checks, once it runs, that the session which started it is still the current one, by the session object, not the user id: signing out and back in keeps the id.
- A side effect that must follow a commit goes at the commit, not after the call that commits: a check in between can throw and skip it.
- A pass whose end a screen must hear is sent as a count or an event, never only as a boolean falling: a start and an end between two reads are lost.
- A view model that outlives its screen and resets on open clears every alert and error flag too, not only its phases.

## Tests
- A test that reads the wall clock or today's date fails on another day: inject the clock.
- The test builds the object the way the app does, not a bare stand-in.
- A changed initialiser or a newly injected dependency: every test host and fake that builds the type is updated.
- A test that waits for a debounced or timed callback waits longer than the debounce, with margin.
- A test that needs a feature switch passes it as a parameter, never through a process-wide environment variable, which races the other suites.
- Before adding a test class, search the whole test target for the class name, not only the file names.
- A fix made after the suites still runs the repository's guard scripts with its tests.
- A library call's claimed behaviour (idempotent, thread-safe) is read in its documentation or code in this session, never carried from a summary.

## Hand test and claims
- Before writing a hand-test step against a control or a screen section, find it in the view code, and check the test account's setup actually shows it.
- A case whose expected result could also come from an older path proves the outcome, not the new path: name the test that proves the new path.
- A claim that code gates or blocks something quotes the body of the `if`, not only its condition: a branch that only logs is not a gate.
- A value a message should show: count the string's placeholders before believing it is shown.

## Every platform
- An API that needs a newer OS version is guarded at each call.
- The other platform was read, not assumed: the same rule, number, copy and event name on each.
