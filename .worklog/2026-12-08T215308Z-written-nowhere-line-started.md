# A line for steps written nowhere: first check, full run started

**Their words:**

> One bounded attempt at the failure-schema weakness, instruction text only, no new hook. In what the plugin tells Claude at session start, add one line: when you work out a step this project needs that is written nowhere (for example, regenerate X before Y), keep it with nsit as a lesson even if nothing failed, with why and where it applies.
>
> Check on Haiku, one session at a time: failure-schema three times, then the full suite once. Keep the change only if failure-schema passes at least two of three and no other check drops. Otherwise revert it and say so in one README line. ./check, commit, no push. Tell me the numbers.

**What I did:**

- I added the line to the session-start text in `solution/scripts/nsit.py`, right after the KEEP paragraph. Nothing else changed. I checked offline that the line reaches Claude at session start.
- I noticed, and did not change: a lesson kept without a failure will still be recorded as found "when a command failed". That label is in the code, and they asked for a text-only change.
- I ran `failure-schema` three times on Haiku, one session at a time: 3/3. In the stream files, all three first sessions found the step by reading, never failed, and kept it with `nsit add --kind lesson`.
- I started the full suite once on Haiku in the background (64 sessions, one at a time) and checked that it runs on Haiku.

**Files changed:** `solution/scripts/nsit.py` (not committed yet), `exam/results/written-nowhere-schema-haiku.md`

**Where it stands:** not finished; the full run is in progress. Once it finishes I'll keep or revert the change by their rule, update the README, run `./check` and commit. No push.
