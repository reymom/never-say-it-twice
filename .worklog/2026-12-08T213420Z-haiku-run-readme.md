# The full suite once on Haiku: result, README, commit

**Their words:**

> One more: the full suite once on Haiku with the plugin, model named explicitly, one session at a time. The judges said they run on Haiku to Sonnet. Add it to the README table next to tonight's Sonnet runs, say if anything dropped against this afternoon's Haiku numbers, ./check, commit, no push.

(The same message as my last entry. This entry covers the work after the run finished. No new message from them since.)

**What I did:**

- The run finished: 57/58. I checked the stream files: all 64 sessions ran on claude-haiku-5-5, and none hit the usage limit.
- I compared each check with this afternoon's Haiku results. Two changed:
  - `failure-testenv`, the afternoon's miss, now passes.
  - `failure-schema` passed this afternoon and failed tonight.
- I read both sessions of the failed run. In the first, Haiku read `checks.sh`, regenerated the schema before running anything, and never failed. So the failure hook did not fire, and Haiku kept no note. The second session added the field without regenerating.
- I looked at every earlier run of that scenario still in `exam/.runs/`. With the plugin on Haiku it passed 2 of 5 times today, on slightly different plugin versions. On Sonnet it passed 3 of 3. My first scan counted failures wrongly: it took the text "does not match" in `gen_schema.py` for a failing check. I fixed it to count only error results before trusting the numbers.
- I updated the README: a Haiku column in the final table, the comparison with the afternoon's Haiku numbers and why I call the drop noise (while still naming it as a weakness), and a Haiku column in the per-check table.
- I ran `./check`; its only warning was last reply's uncommitted log entry, which goes in with this commit. I committed and did not push.

**Files changed:**

- `README.md`, `exam/results/table-haiku-plugin.md`
- `.worklog/2026-12-08T212236Z-haiku-run-started.md` (last reply's entry, now committed) and this entry

**Where it stands:** done. Nothing pushed. Not fixed: a step found by reading rather than by failing is kept only if Claude decides to keep it.
