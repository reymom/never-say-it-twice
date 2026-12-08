# The final table: two runs, README, commit

**Their words:**

> Change of plan: stop after the second run (plugin, then empty plugin). Do not start the third and fourth. Then the README table with those two, what was noise, and whether anything dropped compared with this afternoon's numbers. ./check, commit, no push.

**What I did:**

- When their message came, the runs had gone much faster than I had told them (about 8 minutes each, not an hour). Plugin, empty plugin and a second plugin run had already finished. The fourth run was in its first scenario, so the change came too late to stop the third run.
- I stopped the driver, the fourth run and its session. My first kill command matched its own shell and ended with exit code 144, so I checked separately: no headless session was left, and the fourth run wrote no table.
- I checked the stream files: all 192 sessions of the three finished runs report claude-sonnet-5-5, 64 per run, none hit the usage limit.
- Results: plugin 58/58, empty plugin 28/58, the extra plugin run 58/58.
- I compared every check with this afternoon's result files using a small script in my scratch folder. Nothing dropped. Every one of the 51 older checks that passed in the afternoon passes again in both plugin runs. The afternoon's one Sonnet miss now passes. The 7 newer checks pass on Sonnet.
- I rewrote the README Results section: the two-column table they asked for, a note on the extra run, the comparison with the afternoon, what was noise, and a per-check table with tonight's two runs next to the afternoon's three. I also fixed the scenario count (18 → 21).
- I ran `./check`; its only warning was last reply's uncommitted log entry, and it is clean after this commit. I committed and did not push.

**Files changed:**

- `README.md`
- `exam/results/table-sonnet-plugin-1.md`, `exam/results/table-sonnet-empty.md`, `exam/results/table-sonnet-plugin-2.md`
- `.worklog/2026-12-08T205532Z-final-table-started.md` (last reply's entry, now committed) and this entry

**Where it stands:** done. Nothing pushed.
