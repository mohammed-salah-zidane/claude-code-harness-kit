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

## Tests
- A test that reads the wall clock or today's date fails on another day: inject the clock.
- The test builds the object the way the app does, not a bare stand-in.
- A changed initialiser or a newly injected dependency: every test host and fake that builds the type is updated.

## Every platform
- An API that needs a newer OS version is guarded at each call.
- The other platform was read, not assumed: the same rule, number, copy and event name on each.
