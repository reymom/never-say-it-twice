# Strength ladder, new scenarios, final runs cut short

**Their words:**

> Good base. Now the part I care about, and then the final numbers.
>
> I don't want a list of fixed rules. Memories are not all equally true. Something I said once in passing is not the same as something I confirmed twice or something that was broken and I complained about. So give each entry a state and a strength: heard once, confirmed, enforced, fading, ended. Strength goes up when I repeat it, confirm it or it gets violated and I complain. It goes down with time unused, when a newer entry contradicts it, or when the code it points to is gone.
>
> Strength changes how the entry is used, never whether it exists. Strong ones are stated and can block. Weak ones are asked ("this was said once, weeks ago, still true?"). Nothing is deleted by decay alone, because the exam can ask for it later. Remind-first-then-block becomes one step of this same ladder, not a special case. Keep the file plain text: state, strength and the history of what moved it, readable by a person.
>
> Measure it before believing it. Add two or three scenarios where this matters: an old weak rule contradicted by a newer one, a rule said once versus one confirmed, a rule whose code moved. Baseline first, then the change, and the old 40 checks must not drop.
>
> Also:
> - Holds like "don't touch this file until X" block from the first attempt.
> - Add the block scenario that tells your block from Claude's own.
> - If python3 is missing, the hooks must still print the store with plain sh instead of failing silently.
> - One command that shows the life of one entry: when it was born, what strengthened it, when it blocked, why it faded. I want that for the demo.
> - Keep bin/.
>
> Then the numbers: one pass on Haiku, one on Sonnet, and the full suite three times on the default model for the README table, with the empty plugin next to it. Say what was noise.

**What I did:**

- I added four scenarios (three on strength, one block scenario) and a "days pass" step to the runner, and ran their baseline before changing the plugin: empty plugin 6/22, plugin v2 15/22 on haiku. I later reworked two of them (block-hook, strength-moved) after reading failing runs.
- I rebuilt `solution/scripts/nsit.py` so each entry has a state, a strength from 0 to 9 and a history. Holds block from the first attempt. I added `nsit life`, `confirm`, `complain`, `contradict`, `watch`, and a plain-sh fallback (`scripts/hook.sh`) for machines without python3, which I tested with python3 hidden from the path. I kept `bin/`.
- Full suite with the plugin: 50/51 on haiku and 50/51 on sonnet, one run each. Empty plugin on haiku: 20/51.
- I started the default-model runs. The plugin run reports 103/153, but the 5-hour usage limit was hit during it: 73 of its 171 sessions answered only with the limit message. That number is not a result. I stopped the empty-plugin run on the default model before it finished; a kill command of mine also ended the shell it ran in.
- I drafted a new README in my scratch folder but did not put it in the repo. README.md still describes v2.

**Files changed:**

- `solution/scripts/nsit.py`, `solution/scripts/hook.sh`, `solution/bin/nsit`, `solution/hooks/hooks.json`
- `exam/run`, `exam/lib.sh`, `exam/scenarios/block-hook.py`, `exam/scenarios/strength-contradict.py`, `exam/scenarios/strength-confirmed.py`, `exam/scenarios/strength-moved.py`
- `exam/results/` (new result files; `final-default-plugin.md` is spoiled by the usage limit)
- `.worklog/2026-12-08T124512Z-strength-ladder-final-runs-cut-short.md` (this entry)

**Where it stands:** not finished. The usage limit was reached. Left to do: rerun the default model three times for plugin and empty plugin once the limit resets, update README.md to the strength version with the final table, and say what was noise.
