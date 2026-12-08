# Keeping a memory no longer waits on a permission prompt

**Their words:**

> I tried the plugin by hand on my Rust crate with ./try-plugin, Sonnet, normal permissions. I told it a rule in passing. Claude ran `sed -n 12,64p src/exec/common.rs; nsit add --rule ...` chained in one Bash call and the permission check blocked it ("1 action blocked by auto mode: Destructive or Unwanted Actions"). Nothing was stored. Claude then told me to run nsit add myself.
>
> If the judges' sessions behave like this, the plugin remembers nothing. So:
> 1. How does the exam start its sessions? If it skips permissions, it is not measuring this. Tell me.
> 2. Fix it so storing never depends on a permission prompt. Check the Claude Code docs before choosing: the PreToolUse hook approving a Bash call that is only an nsit command, never chained with anything else, is the first thing I would look at. The instructions must tell Claude to call nsit alone.
> 3. Add one scenario that runs with normal permissions, no skip flag, and fails if the entry is not stored.
>
> At most five Haiku sessions, one at a time. Tell me what you find before building anything big.

**What I did:**

- I checked `exam/run`. Every session started with `--permission-mode acceptEdits --allowedTools "Bash,..."`, so Bash was pre-allowed and the exam never measured permissions.
- I asked the docs helper agent from earlier about hook approvals. It reported that a PreToolUse "allow" skips the prompt but not the user's deny or ask rules, and that headless runs in manual mode refuse anything needing a prompt. It also reported that the docs do not say whether a hook "allow" skips the auto-mode classifier. I did not read the docs pages myself.
- I added a per-scenario permission mode to the runner, a scenario `remember-permissions` with nothing pre-allowed (two sessions), and `remember-permissions-auto` in auto mode (its first session only).
- Baseline on the current plugin, two Haiku sessions: both checks failed. Claude's lone `nsit add` calls were refused, nothing was kept, and session 2 knew nothing.
- Fix: the PreToolUse hook approves a Bash call only when the whole command is one `nsit` call, checked by a strict scanner with 19 offline cases. A command that chains `nsit` with anything else is denied with a note to run it alone. `nsit add --replaces`, which rewrites a line of CLAUDE.md, is left to the normal permission check. Claude's instructions now say to run nsit alone.
- After the fix, three Haiku sessions: manual mode 2/2, auto mode 1/1. The stream shows the nsit call accepted with `source: hook` in both. Five sessions in total, one at a time.
- In those runs Claude never chained nsit, so the deny-when-chained path was tested only offline.
- I updated the README (hooks table, a section on why storing needs no permission, how the exam starts sessions). `./check` passes.

**Files changed:**

- `solution/scripts/nsit.py`
- `exam/run`, `exam/scenarios/remember-permissions.py`, `exam/scenarios/remember-permissions-auto.py`
- `exam/results/permissions-before-haiku.md`, `exam/results/permissions-after-haiku.md`
- `README.md`
- `.worklog/2026-12-08T150026Z-memory-without-permission-prompt.md` (this entry)

**Where it stands:** done for the three items. Open: whether they want `--replaces` approved too, and a hand retry on their crate, since the chained case was not reproduced by a model session. The final default-model table is still waiting for their go tonight.
