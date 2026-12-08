# The final table: started

**Their words:**

> The final table, now. Model: sonnet, named explicitly, never the default. One session at a time. The plugin three times and the empty plugin once. If a run hits the limit, stop, mark it void and do not retry. When it ends: README with the final table and what was noise, ./check, commit. Do not push.

**What I did:**

- I counted the suite with the runner's own loader: 21 scenarios and 64 sessions per run, so 256 sessions in all.
- I wrote a small driver script (kept in my scratch folder, not in the repo). It calls `./exam/run --model sonnet --workers 1` four times in a row: plugin, empty plugin, plugin, plugin. I put the empty run second so that a usage limit in a later run still leaves a plugin-vs-empty pair.
- If a run's table comes out VOID (the runner marks it when a session's answer is the usage-limit message), the driver renames that file with `-VOID` and stops. Nothing is retried.
- I started the driver in the background and checked that the first session runs on Sonnet, with one `claude -p` at a time.

**Files changed:** none yet. The runs write `exam/results/table-sonnet-*.md` as they finish.

**Where it stands:** not finished; the runs are in progress. Once they finish I'll put the table in the README with what was noise, run `./check` and commit. No push.
