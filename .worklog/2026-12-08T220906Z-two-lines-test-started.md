# The written-nowhere line back, a line on --who: test started

**Their words:**

> [pasted: their message, 3 short paragraphs, quoted in full below]
>
> My rule was too strict for a suite that swings by a check or two. Put the "written nowhere" line back and test only the two scenarios that dropped: remember-stdlib and long-notes, three times each on Haiku, one session at a time. Keep the line if each of those two checks passes at least two of three; otherwise revert again.
>
> One more line of instruction while you are there, since both drops were about attribution: --who is the person who decided, as named, never the person who relayed it; "you" is only for a decision the person at the keyboard made themselves.
>
> README updated with what you kept and the numbers, ./check, commit, no push.

**What I did:**

- I put the "written nowhere" line back, word for word as before.
- I added the line on `--who`, with an example name that appears in no scenario (Kenji). I checked that both lines reach Claude at session start.
- I started `remember-stdlib` and `long-notes`, three times each on Haiku, one session at a time: 27 sessions. I checked that one `claude -p` runs at a time, with `--model haiku`.

**Files changed:** `solution/scripts/nsit.py` (not committed yet)

**Where it stands:** not finished; the run is in progress. Once it ends I'll keep or revert by their rule, update the README, run `./check` and commit. No push.
