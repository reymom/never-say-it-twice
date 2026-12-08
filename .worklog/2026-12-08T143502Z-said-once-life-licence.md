# Said-once entries applied, shorter life command, MIT licence

**Their words:**

> Three small things, no batches. At most five Haiku sessions in total to check them, one at a time.
>
> 1. Said-once entries are too timid: on Sonnet it applied the newer rule and still asked. A said-once entry should be applied and mentioned in one line, and only asked about when something contradicts it.
> 2. The command that shows the life of one entry: born, what strengthened it, when it blocked, why it faded. Plain text, short.
> 3. Licence: MIT.
>
> Commit, run ./check, and tell me in five lines what changed. Do not start the final table.

**What I did:**

- I changed how said-once entries are presented: their tag is now just "said once", and Claude is told to apply them and mention them in one line, asking only when something contradicts them.
- I replayed the Sonnet failure offline, without a model. The newer rule had gone 51 days unused and faded to weak, so the plugin itself told Claude to ask. The wording change alone would not have fixed it. So an entry that replaces an older one now gains 1 strength and fades at the slow rate. My reading of their earlier spec is that a remark said once and never touched for weeks should still be asked about. The offline replay of strength-confirmed shows that case is unchanged.
- I rewrote `nsit life` to print one line per event (born, strengthened, faded, blocked, ended) plus a short header and a "now" line. Ids can be given by a unique prefix, here and in the other commands.
- I added an MIT `LICENSE` at the repo root and in `solution/`, and `license` and `author` to `plugin.json`. The validator no longer reports the missing licence.
- I ran strength-contradict once on Haiku: four sessions, one at a time. It passed 4 of 4 checks, and session 3 applied the rule without asking. I did not rerun on Sonnet and did not start the final table.
- I updated the README: strength table, the life example, the note on the Sonnet miss, and a licence section. `./check` passes.

**Files changed:**

- `solution/scripts/nsit.py`, `solution/.claude-plugin/plugin.json`, `solution/LICENSE`, `LICENSE`
- `README.md`
- `exam/results/said-once-strength-contradict-haiku.md`
- `.worklog/2026-12-08T143502Z-said-once-life-licence.md` (this entry)

**Where it stands:** done for these three items. The final default-model table is still open; they said they will be asked before it runs tonight.
