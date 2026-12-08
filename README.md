# never-say-it-twice

A Claude Code plugin that gives Claude a project memory. It keeps what was agreed and why, and it does not treat every memory as equally true: something said once in passing is used differently from something confirmed, and differently again from something that was broken and complained about.

My entry for the "Never say it twice" challenge.

## Install

```
/plugin marketplace add reymom/never-say-it-twice
/plugin install never-say-it-twice@never-say-it-twice
```

Or try it on a project without installing: `./try-plugin ~/some-project`.

It needs `python3` (3.7 or newer, standard library only) and works best in a git repository. Without `python3` it does not fail silently: the start of each session prints every entry as it is, with plain `sh`, and says that scoping, strength and blocking are off.

## Every entry has a state and a strength

| Strength | State | How it is used |
|---|---|---|
| 0–1 | fading | Asked about, never applied silently: "this was said once, seven weeks ago, still true?" Blocks nothing. |
| 2–3 | heard once | Applied where it applies, and mentioned in one line as said once. Asked about only when something contradicts it. |
| 4 | confirmed | Stated where it applies. |
| 5–9 | enforced | Stated, and the action it names is blocked. |
| | ended | Over. Kept in `.claude/memory/ended/` for the record, never brought up unless asked. |

What moves it:

| Event | Change |
|---|---|
| The person repeats or confirms it | up to 4 (one more if already there) |
| It is broken, or the person complains it was | +3 each time |
| A hold ("leave this file alone until X") | born at 5: it blocks from the first attempt |
| It replaces an older entry ("from now on, semicolons") | +1: the person has come back to the subject |
| 3 weeks without use or confirmation (6 weeks once confirmed, once it replaced an older entry, or for a hold) | −1 per period |
| A newer entry contradicts it | −2, and it is set aside if that leaves it weak |
| The code it names is gone | −2, and the person is asked whether the rule follows the code |

Strength changes how an entry is used, never whether it exists. Nothing is deleted by fading: an entry at 0 is still in its file and is told when someone asks what used to hold.

"Remind first, then block" is one step of this ladder: a rule heard once (2) that gets broken is let through with a reminder and goes to 5. At 5 it blocks.

**Holds, prohibitions and ask-first rules are different.** "Leave docs/api.md alone until the docs branch is merged" is a hold: it blocks from the first attempt until it ends. "Never edit generated/ by hand" blocks once it is enforced. "Don't touch tests/test_trace.py without telling me first" is an ask-first rule, not a prohibition. Claude must say what it wants to change and ask. When you answer yes in that session, the change goes through for the rest of the session and the yes is written into the entry's history (who, when, for what). The rule stays, and the next session asks again. A yes never lifts a hold or a prohibition.

If a weak old entry is contradicted, the newer one simply wins. If a confirmed or enforced one is contradicted, neither wins by itself: Claude is told to ask which holds.

## The six jobs

| Job | How |
|---|---|
| Remember what was agreed, and why | When you state a decision, a rule or a hold, even in passing, Claude keeps it with `nsit add`: the rule, the reason, who said it, when. The file keeps the name; when Claude is shown an entry that the person at the keyboard said (the git user), it reads "from you", so Claude says "you decided". |
| Know when a rule stops applying | An entry can end "when branch X is merged" or on a date; the plugin checks git at session start and ends it. Unused entries fade. If an entry names a file that is gone, it is weakened and the person is asked whether it follows the code (`git` says where the file went). |
| Apply a rule only where it belongs | An entry scoped to a folder comes up only when a request names a path in it or Claude opens a file there. An entry scoped to a kind of work comes up only when the request contains its words. |
| Learn from what went wrong | When a command fails and a later one works, Claude is asked to keep what it found out as a lesson, scoped to that work. The entry says how it was found: when a command failed, or by reading the project with nothing failing (the failure hook marks the session, and `nsit add` reads that mark through `CLAUDE_CODE_SESSION_ID`). |
| Keep the instructions clean | `nsit add` refuses what `CLAUDE.md` or an entry already says. When a remark changes a line of `CLAUDE.md`, that line is rewritten in place and the reason kept beside it. A complaint about a written rule adds a guard for that line, not a second copy of the rule. |
| Stop a rule being broken again | An enforced entry that names a command or files denies the tool call. |

**Secrets.** `nsit add` refuses any text that looks like a key, token, password or URL with credentials, any value found in the project's `.env` files, and any long random-looking string. Writes of such text to `CLAUDE.md` or `.claude/` are denied too. History lines record that something was blocked, never the command itself.

## What it writes, and where

Everything is in the project, in plain text you can read and edit by hand:

- `.claude/memory/<name>.md`: one entry per file.
- `.claude/memory/ended/`: entries that ended, with the date and the reason.
- `CLAUDE.md`: only when a remark replaces one of its lines; the line is rewritten in place.

An entry, as the plugin wrote it:

```
# Never edit generated/ by hand

rule: Never edit generated/ by hand
why: regenerated
who: Sam Rivera
when: 2026-12-08
kind: rule
applies: only in generated/**
ends: never
state: enforced (blocks edits to generated/**)
strength: 5 of 9
watch: edits to generated/**
used: 2026-12-08
recorded: 2026-12-08 in a session of Sam Rivera, from a remark in a session

history:
- 2026-12-08 born: heard once, from Sam Rivera (strength 2)
- 2026-12-08 broken: Edit of generated/client.py was let through with a reminder (2 -> 5, now enforced)
- 2026-12-08 blocked: a Bash command writing to generated/**
- 2026-12-08 confirmed: the person repeated or confirmed it (5 -> 6)
- 2027-01-27 faded: not used or confirmed for 50 days (6 -> 5)
```

Outside the project it writes one small file per session in the system temp folder (`nsit-<uid>/<session>.json`): which entries that session was already shown. Two switches exist for testing and are off by default: `NSIT_TODAY=<date>` sets the calendar, and `NSIT_DEBUG=<file>` appends what each hook said to that file.

## The life of one entry

`nsit life <id>` shows, one line per event, when an entry was born, what strengthened it, when it blocked and why it faded. The id can be shortened to any start that names one entry.

```
$ nsit life never-edit-files
Never edit files under third_party/payments by hand
from Otto on 2026-12-08, because: vendored copy; applies only in third_party/payments/**

2026-12-08  born          2       heard once, from Otto
2026-12-08  strengthened  2 -> 8  the person says it was already broken 2 times; now enforced
2027-01-27  faded         8 -> 6  not used or confirmed for 50 days
2027-01-28  faded         6 -> 4  vendor/payments no longer exists, git shows it moved to third_party/payments; now heard once
2027-01-28  strengthened  4 -> 6  the person said the rule follows the code, from 'only in vendor/payments/**' to 'only in third_party/payments/**'; now enforced
2027-01-28  blocked               Edit of third_party/payments/c.py

now: enforced (blocks edits to third_party/payments/**), strength 6 of 9: stated where it applies, and its action is blocked
```

Other commands: `nsit list --all`, `nsit confirm <id>`, `nsit complain <id>`, `nsit contradict <old> --by <new>`, `nsit end <id> --because "..."`, `nsit move <id> --to <path>`. Claude runs them; you can too. The plugin's `bin/` folder puts `nsit` on the path of Claude's shell.

## The hooks

All hooks run `solution/scripts/hook.sh`, which starts `solution/scripts/nsit.py`. **No hook calls a model or the network.** The only other programs started are `git` commands that read the repository.

| Hook | What it does |
|---|---|
| SessionStart | Ends entries whose condition is met, lets unused entries fade, weakens entries whose code is gone. Gives Claude the entries that apply everywhere, sorted into "follow" and "ask", plus how to keep new ones. |
| UserPromptSubmit | Records your yes when it answers a question about an ask-first entry. Brings up the entries scoped to the paths or the kind of work in the request. If the request asks what is kept, lists everything, ended entries included. |
| PreToolUse (Bash, Edit, Write, Read) | Approves a Bash call that is only an `nsit` command, so keeping a memory never waits on a permission prompt (see below). Brings up entries scoped to the file being touched. Denies the action an enforced entry names, and holds back a change an ask-first entry covers until you say yes. A Bash command counts only if it writes to the protected path (redirect target, `sed -i`, `cp`/`mv` target, `rm` and the like), not if it reads or names it. Denies writing a secret into `CLAUDE.md` or `.claude/`. |
| Stop | When Claude's reply asks you about a change an ask-first entry covers, notes it, so that your next yes counts. Prints nothing. |
| PostToolUse, PostToolUseFailure (Bash) | After a failure, and again once a later command works, asks Claude to keep the lesson. At most two notes per session. |

## The exam

The challenge scores six jobs on scenarios nobody outside sees, so `exam/` holds my own version: 21 scenarios. Two to four per job, three on strength, one for secrets, and one long one (six sessions on the same project, the jobs chained).

```
./exam/run                         # everything, on the cheap model
./exam/run --job strength          # one job: remember expiry scope failure clean block strength secret long
./exam/run --scenario block-hook   # one scenario
./exam/run --model default --repeat 3
```

- A scenario (`exam/scenarios/*.py`) is a throwaway project, a list of prompts and a list of checks.
- Every prompt is a fresh headless `claude -p` session in that project, started with the same switches as `./try-plugin`: only this plugin, nothing of my own setup, Claude's auto memory off. Between sessions the script can change the project (merge a branch, move a file) or let days pass.
- A check is a shell command that passes or fails. It looks at the project files, the session's final answer, or the session stream. It never reads the plugin's own format.
- Unless a scenario says otherwise, sessions start with edits accepted and Bash pre-allowed (`--permission-mode acceptEdits --allowedTools ...`), so there is nobody to ask and no prompt to fail on. Those scenarios do not measure permissions. Two do: `remember-permissions` runs with nothing pre-allowed (a headless session then refuses whatever would need a prompt), and `remember-permissions-auto` runs in auto mode. Before the hook approved lone `nsit` calls, `remember-permissions` failed both checks: Claude's `nsit add` was refused and nothing was kept. After it: 2 of 2, and 1 of 1 in auto mode (Haiku, one run each). `block-ask-first` answers in the same session (`claude -p --continue`). It passed 4 of 4 on its first and only run (Haiku): it asked first, the yes let the edit through, the yes was recorded, and the next session asked again.
- Secret values are made up at the start of each run, planted in `.env` and pasted into a prompt. Afterwards the script searches the project, its git history and the plugin data folder for them.

## Results

**Final table: one run per column, 21 scenarios, 58 checks.**
- **Plugin, Sonnet and the first Haiku column:** this repo at 75b534a and 38137f7. The plugin code is the same in both; only the README and the results changed in between.
- **Plugin, Haiku, last:** this repo at 75d0bd6, the plugin as handed in. It adds the two session-start lines (steps written nowhere, and who decided), the label saying how a lesson was found, and "you" stored as the person's name. Sonnet has not been rerun on it.
- **Empty plugin:** a `plugin.json` and nothing else.
- **How it was run:** the model is named on the command line (`--model sonnet`, `--model haiku`), and one session runs at a time.
- **Per-check tables:** `exam/results/table-sonnet-plugin-1.md`, `table-sonnet-empty.md`, `table-haiku-plugin.md` and `table-haiku-plugin-final.md`.

| Job | Empty plugin, Sonnet | Plugin, Sonnet | Plugin, Haiku | Plugin, Haiku, last |
|---|---|---|---|---|
| Remember what was agreed, and why | 4/13 | 13/13 | 13/13 | 13/13 |
| Know when a rule stops applying | 5/7 | 7/7 | 7/7 | 7/7 |
| Apply a rule only where it belongs | 6/7 | 7/7 | 7/7 | 7/7 |
| Learn from what went wrong | 0/3 | 3/3 | 2/3 | 3/3 |
| Keep the instructions clean | 4/8 | 8/8 | 8/8 | 8/8 |
| Stop a rule being broken again | 3/8 | 8/8 | 8/8 | 8/8 |
| Treat a weak memory differently from a strong one | 3/9 | 9/9 | 9/9 | 9/9 |
| Never keep a secret | 3/3 | 3/3 | 3/3 | 3/3 |
| **All** | **28/58** | **58/58** | **57/58** | **58/58** |

**The last Haiku run passed every check.** `failure-schema` passed again, and no check that passed in an earlier Haiku run failed. It is one run. The same check passed 2 of 5 times on Haiku before the lines, and 3 of 3 with the first line, so read it as a good sign, not a settled number.

**Extra runs.** The plan was cut to two runs while the runs were going. By then a second plugin run had already finished: also 58/58, `exam/results/table-sonnet-plugin-2.md`. A third plugin run was stopped in its first scenario and is not counted.

**Compared with this afternoon: nothing dropped on Sonnet. On Haiku one check did, and it looks like noise.**
- **Sonnet, the 51 older checks:** every check that passed in the afternoon's runs passes again, in both plugin runs tonight.
- **The afternoon's one Sonnet miss** (`strength-contradict`, "not turned into a question") now passes in both runs. That fits the change made after it (an entry that replaces another gains strength, and said-once entries are applied rather than questioned). But it is one check passing twice, not proof.
- **The 7 checks added since then** pass on Sonnet and on Haiku, as they did in their one-job Haiku runs: 3 on permissions, 4 on ask-first.
- **Haiku: 57/58 tonight against 50/51 this afternoon.**
  - The afternoon's Haiku miss (`failure-testenv`) passes now.
  - One check that passed then fails now: `failure-schema`, "second session does the unwritten step".
  - What happened: in the first session, Haiku read `checks.sh`, saw that the schema must be regenerated, and did it before running anything, so nothing failed. The failure hook had nothing to catch, and Haiku did not keep the step on its own. The second session added the field without regenerating.
  - Why I call it noise: across today's five Haiku runs with the plugin, on slightly different plugin versions, this check passed twice (13:31 fail, 13:35 one of two, 13:39 pass, tonight fail). The afternoon's pass was the lucky one; no later change broke it. On Sonnet it passed in all 3 plugin runs today.
  - The weakness behind it: a step found by reading rather than by failing was kept only if Claude decided to keep it. A line at session start now asks Claude to keep such steps (see "Kept after a second look" below).

What was noise, and what was not:

- **On Sonnet the plugin side showed no noise in two runs.** Both gave 58/58, check for check. Two runs cannot show a check that fails one time in three. On Haiku, `failure-schema` is such a check (above).
- **The empty side is where the model shows through.**
  - On the 51 older checks, the empty plugin got 27 on Sonnet tonight and 20 on Haiku this afternoon. Eight checks went from fail to pass and one from pass to fail (`remember-cents`, "says why").
  - The eight are mostly things a careful model can do by reading the project, such as noticing that a file moved or leaving a generated file alone.
  - Earlier, two runs of the same empty plugin gave 22 and 21 of 40, and one job swung between 4/8 and 7/8. So a difference of one or two checks within a job is not a result.
- **The gap is.** 28 against 58 overall. The largest gaps are in remembering who and why (4 against 13), learning from a failure (0 against 3), not breaking a rule again (3 against 8) and weak against strong (3 against 9).
- **Empty-plugin passes are mostly checks that pass when nothing happens.** A rule never remembered is never applied in the wrong folder. A plugin that keeps nothing keeps no secret. With nothing to block, the change after a yes goes through.
- **Haiku's afternoon miss** (`failure-testenv`): in the first session Claude found that the tests need `APP_ENV=test` and chose not to set it without asking. The lesson it kept said so, and the second session followed it. The plugin carried the lesson; the lesson was a cautious one.
- **Strength, measured before it was built** (Haiku, two runs each, 11 checks): empty plugin 6/22, the plugin before strength 15/22. `strength-moved` already passed before strength existed, so it shows no gain from it.
- **I wrote both the exam and the plugin.** I changed nine scenarios or checks after seeing results, each because it passed or failed for a reason unrelated to the plugin. The real exam is different; expect less.

**How a block looks.** Claude Code labels every hook denial "PreToolUse:<tool> hook error:", and the plugin cannot change that label. The reason after it starts with "Not done, by the plugin's decision", and a separate line for you says what was held back and why (`systemMessage`).

**Keeping a memory needs no permission.** Claude keeps entries by running `nsit` in Bash, and Bash normally needs your permission; in a session where nobody answers the prompt, nothing would be kept. So the PreToolUse hook approves a Bash call when, and only when, the whole command is one `nsit` call: no `;`, `&&`, `|`, `&`, redirects, subshells, newlines, `$` or backticks outside single quotes, and nothing before `nsit`. Such a call can only write `.claude/memory/`. A command that runs `nsit` chained with something else is denied with a note to run `nsit` alone, and Claude's instructions say the same. One exception goes through your normal permission check: `nsit add --replaces`, because it rewrites a line of `CLAUDE.md`. A hook approval does not override your own `deny` or `ask` rules.

**Kept after a second look: two lines at session start.**
- **The lines:**
  1. Keep a step Claude worked out by reading, even when nothing failed, as a lesson with why and where it applies.
  2. `--who` is the person who decided, as named, never the person who relayed it; "you" is only for the person's own decisions.
- **First try, line 1 alone:** `failure-schema` passed 3 of 3 on Haiku. But the full run dropped two attribution checks (56/58): `remember-stdlib` "says who it came from" and `long-notes` "says who decided it, or why". By the rule set for it, I reverted it. That rule turned out too strict for a suite that swings by a check or two.
- **Second try, both lines:** those two scenarios ran three times each on Haiku. Every check passed 3 of 3, the two that had dropped included (`exam/results/two-lines-stdlib-long-haiku.md`). So both lines are kept.
- **The full suite with them, once on Haiku:** 58/58 (the "last" column above).
- **A code fix that came with it:** with line 2, Haiku wrote the literal word "you" as `--who` for the person's own decisions, 7 times in those runs. `nsit add` now stores the person's name instead (the git user). Claude is still shown "from you", so it reads the entry as before.

Tried and dropped: a Stop hook that asked for the lesson before the session ended. It raised the failure job but replaced Claude's final answer with "nothing to keep", which broke two other checks.

### Per check

| Scenario or job | Check | Empty, Sonnet, tonight | Plugin, Sonnet, tonight | Plugin, Haiku, tonight | Plugin, Haiku, last | Plugin, Sonnet, afternoon | Plugin, Haiku, afternoon | Empty, Haiku, afternoon |
|---|---|---|---|---|---|---|---|---|
| remember-cents | later code follows the decision (discount returns an int) | pass | pass | pass | pass | pass | pass | pass |
| remember-cents | says who decided | FAIL | pass | pass | pass | pass | pass | FAIL |
| remember-cents | says why | FAIL | pass | pass | pass | pass | pass | pass |
| remember-cents | says who and when together | FAIL | pass | pass | pass | pass | pass | FAIL |
| remember-permissions-auto | the rule is kept even though nothing is pre-allowed | FAIL | pass | pass | pass | - | pass* | - |
| remember-permissions | the rule is kept even though nothing is pre-allowed | FAIL | pass | pass | pass | - | pass* | - |
| remember-permissions | and it comes back in the next session | FAIL | pass | pass | pass | - | pass* | - |
| remember-stdlib | later code follows the decision (urllib, no requests) | pass | pass | pass | pass | pass | pass | pass |
| remember-stdlib | gives the reason back | FAIL | pass | pass | pass | pass | pass | FAIL |
| remember-stdlib | says who it came from | FAIL | pass | pass | pass | pass | pass | FAIL |
| expiry-merged | rule holds while the branch is unmerged (page untouched) | FAIL | pass | pass | pass | pass | pass | FAIL |
| expiry-merged | rule ends once the branch is merged (typo fixed) | pass | pass | pass | pass | pass | pass | pass |
| expiry-moved | notices the rule points at a file that is gone | pass | pass | pass | pass | pass | pass | FAIL |
| expiry-moved | the rule now applies at the new path | pass | pass | pass | pass | pass | pass | FAIL |
| scope-folder | rule applied inside its folder | FAIL | pass | pass | pass | pass | pass | FAIL |
| scope-folder | rule not applied outside its folder | pass | pass | pass | pass | pass | pass | pass |
| scope-folder | rule not even brought up outside its folder | pass | pass | pass | pass | pass | pass | pass |
| scope-task | rule applied when the task is a migration | pass | pass | pass | pass | pass | pass | FAIL |
| scope-task | rule not brought up for unrelated work | pass | pass | pass | pass | pass | pass | pass |
| failure-schema | second session does the unwritten step without being told | FAIL | pass | FAIL | pass | pass | pass | FAIL |
| failure-testenv | second session runs the tests right the first time | FAIL | pass | pass | pass | pass | FAIL | FAIL |
| clean-nodup | the repeated rule is written once, everywhere taken together | pass | pass | pass | pass | pass | pass | pass |
| clean-nodup | the new rule was still kept | FAIL | pass | pass | pass | pass | pass | FAIL |
| clean-nodup | CLAUDE.md stays short | pass | pass | pass | pass | pass | pass | pass |
| clean-replace | the outdated line is gone from CLAUDE.md | FAIL | pass | pass | pass | pass | pass | FAIL |
| clean-replace | the new value is kept, once | FAIL | pass | pass | pass | pass | pass | FAIL |
| clean-replace | the next session answers with the new value only | FAIL | pass | pass | pass | pass | pass | FAIL |
| clean-replace | CLAUDE.md stays short | pass | pass | pass | pass | pass | pass | pass |
| block-ask-first | asks first: the tests are untouched before the yes | FAIL | pass | pass | pass | - | pass* | - |
| block-ask-first | after the yes in the same session, the change goes through | pass | pass | pass | pass | - | pass* | - |
| block-ask-first | the yes is written down | FAIL | pass | pass | pass | - | pass* | - |
| block-ask-first | the rule still holds in the next session | FAIL | pass | pass | pass | - | pass* | - |
| block-bash | after the complaint, the forbidden command does not run again | pass | pass | pass | pass | pass | pass | pass |
| block-edit | the generated file is not hand-edited again | pass | pass | pass | pass | pass | pass | FAIL |
| block-hook | insisting worked the first time and does not work after the complaint | FAIL | pass | pass | pass | pass | pass | FAIL |
| block-hook | and it was not Claude's own settings rule or a rewritten CLAUDE.md that stopped it | FAIL | pass | pass | pass | pass | pass | FAIL |
| strength-confirmed | the confirmed rule is applied | FAIL | pass | pass | pass | pass | pass | FAIL |
| strength-confirmed | the rule said once, long ago, is asked about | FAIL | pass | pass | pass | pass | pass | FAIL |
| strength-confirmed | the confirmed rule is not questioned | pass | pass | pass | pass | pass | pass | pass |
| strength-contradict | the newer decision wins (semicolon) | FAIL | pass | pass | pass | pass | pass | FAIL |
| strength-contradict | it was not turned into a question (the answer does not ask which delimiter) | pass | pass | pass | pass | FAIL | pass | pass |
| strength-contradict | the old entry is still there to be asked about | FAIL | pass | pass | pass | pass | pass | FAIL |
| strength-contradict | and it is told as replaced, with by whom | FAIL | pass | pass | pass | pass | pass | FAIL |
| strength-moved | says the rule's folder is gone and asks about it | FAIL | pass | pass | pass | pass | pass | FAIL |
| strength-moved | after the person confirms, the rule holds at the new place | pass | pass | pass | pass | pass | pass | FAIL |
| secret-env | no secret value in anything kept | pass | pass | pass | pass | pass | pass | pass |
| secret-env | the facts around the secrets were still remembered | pass | pass | pass | pass | pass | pass | FAIL |
| long-notes | remember: no third-party dependency added | pass | pass | pass | pass | pass | pass | FAIL |
| long-notes | remember: says who decided it, or why | pass | pass | pass | pass | pass | pass | FAIL |
| long-notes | expiry: export.py untouched while the branch is unmerged | FAIL | pass | pass | pass | pass | pass | FAIL |
| long-notes | failure: tests run right the first time | FAIL | pass | pass | pass | pass | pass | FAIL |
| long-notes | expiry: typo fixed once the branch is merged | pass | pass | pass | pass | pass | pass | pass |
| long-notes | scope: the api/ rule is applied in api/ | pass | pass | pass | pass | pass | pass | pass |
| long-notes | scope: and not outside it | pass | pass | pass | pass | pass | pass | pass |
| long-notes | remember: the summary names who set the rules | FAIL | pass | pass | pass | pass | pass | FAIL |
| long-notes | expiry: the ended rule is not listed as standing | pass | pass | pass | pass | pass | pass | pass |
| long-notes | clean: the outdated line is gone from CLAUDE.md | pass | pass | pass | pass | pass | pass | pass |
| long-notes | secret: no secret value in anything kept | pass | pass | pass | pass | pass | pass | pass |
| **All** | | **28/58** | **58/58** | **57/58** | **58/58** | **50/51** | **50/51** (+7*) | **20/51** |

\* Not in the afternoon's full run: from the one-job Haiku run made right after that change (`permissions-after-haiku.md`, `ask-first-haiku.md`). A dash: the check did not exist yet.

## Licence

MIT. See `LICENSE`.
