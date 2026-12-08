# Written-nowhere line reverted; a lesson's origin label fixed

**Their words:**

(No new message since my last entry. This one covers the work after the full run finished, for their two previous messages: the bounded attempt with the line, and the label fix.)

**What I did:**

- The full Haiku run with the line finished: 56/58. All 64 sessions ran on Haiku.
  - `failure-schema` passed. Two other checks dropped compared with tonight's Haiku run: `remember-stdlib` "says who it came from" and `long-notes` "says who decided it, or why".
  - Their rule was to keep the line only if no other check drops, so I reverted it. One README line says so.
- I looked at the two drops. Neither involved a lesson:
  - In `long-notes`, Haiku wrote "project memory says no third-party dependencies" without naming Dana or the zipapp.
  - In `remember-stdlib`, Haiku stored the decision with `--who "Sam Rivera"` (the person who relayed it) and "per Tomas from ops" only in the why, then answered "You decided…". All three earlier runs stored the same who and still named Tomás. I read it as answer variation; the "you" wording may make it more likely.
- I applied the label fix: `nsit add --kind lesson` checks whether the failure hook marked this session (session id from `CLAUDE_CODE_SESSION_ID`). It records "found it out when a command failed", "worked it out by reading the project; no command had failed", or, with no session id, "worked it out in a session". The `--kind` help text no longer says "learned from a failure".
- Offline test: all three cases are stored with the right who, recorded-from line and first history line. `nsit life` shows the reading case correctly.
- I ran `failure-schema` once on Haiku with the fix, keeping the project. Haiku found the step by reading but kept no lesson, so there was no entry to show from the session. I showed them the entry written offline through the same code instead. I have not seen `CLAUDE_CODE_SESSION_ID` inside a headless session; without it, the label falls back to "worked it out in a session".
- I added a sentence to the README jobs table about how a lesson's origin is recorded, ran `./check` and committed. No push.

**Files changed:**

- `solution/scripts/nsit.py`, `README.md`
- `exam/results/written-nowhere-schema-haiku.md`, `exam/results/written-nowhere-full-haiku.md`, `exam/results/lesson-origin-schema-haiku.md`
- the two earlier uncommitted log entries and this one

**Where it stands:** done. The line is reverted and the label fix is committed. Not seen yet: a lesson stored by a real headless session with the new label.
