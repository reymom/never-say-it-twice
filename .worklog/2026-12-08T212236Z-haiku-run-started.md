# The full suite once on Haiku: started

**Their words:**

> One more: the full suite once on Haiku with the plugin, model named explicitly, one session at a time. The judges said they run on Haiku to Sonnet. Add it to the README table next to tonight's Sonnet runs, say if anything dropped against this afternoon's Haiku numbers, ./check, commit, no push.

**What I did:**

- I started one run in the background: `./exam/run --model haiku --workers 1`, writing to `exam/results/table-haiku-plugin.md`. That is 21 scenarios and 64 sessions.
- I checked that it runs one `claude -p` at a time, with `--model haiku`.

**Files changed:** none yet.

**Where it stands:** not finished; the run is in progress. Once it finishes I'll add the README column and the comparison, run `./check` and commit. No push.
