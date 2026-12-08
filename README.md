# never-say-it-twice

A Claude Code plugin that gives Claude a project memory. It keeps what was agreed and why, brings each rule up only where it applies, ends it when its condition is met, and blocks an action whose rule has already been broken.

My entry for the "Never say it twice" challenge.

## Install

```
/plugin marketplace add reymom/never-say-it-twice
/plugin install never-say-it-twice@never-say-it-twice
```

Or try it on a project without installing: `./try-plugin ~/some-project`.

It needs `python3` (standard library only) and works best in a git repository.

## What it does

| Job | How |
|---|---|
| Remember what was agreed, and why | When you state a decision, a rule or a hold, even in passing, Claude keeps it with `nsit add`: the rule, the reason, who said it, when. Entries that hold everywhere come back at the start of every session. |
| Know when a rule stops applying | An entry can end "when branch X is merged" or on a date. At session start the plugin checks git and ends it. If an entry names a file that is gone, it says the rule went stale, shows where git says the file moved, and asks whether the rule follows the code. |
| Apply a rule only where it belongs | An entry scoped to a folder comes up only when a request names a path in it or Claude opens a file there. An entry scoped to a kind of work comes up only when the request contains its words. Nowhere else. |
| Learn from what went wrong | When a command fails and a later one works, Claude is asked to keep what it found out as a lesson, scoped to that work. |
| Keep the instructions clean | `nsit add` refuses what `CLAUDE.md` or an entry already says. When a remark changes a line of `CLAUDE.md`, that line is rewritten in place and the reason is kept beside it. |
| Stop a rule being broken again | A "never" rule about a command or about files carries a pattern. The first time it is broken, the action goes through with a reminder and is counted. From the second time, the tool call is denied. |

**Secrets.** `nsit add` refuses any text that looks like a key, token, password or URL with credentials, any value found in the project's `.env` files, and any long random-looking string. Writes of such text to `CLAUDE.md` or `.claude/` are denied too. The entry has to name the variable instead.

## What it writes, and where

Everything is in the project, in plain text:

- `.claude/memory/<name>.md`: one entry per file.
- `.claude/memory/ended/`: entries that ended, with the date and the reason, kept for the record.
- `CLAUDE.md`: only when a remark replaces one of its lines; the line is rewritten in place.

An entry looks like this:

```
# Every handler in api/ must log the request id as its first...

rule: Every handler in api/ must log the request id as its first statement: log.info('request %s', request.id)
why: Sofia's audit requirement
who: Sofia
when: 2026-12-08
kind: rule
applies: only in api/**
ends: never
status: active
recorded: 2026-12-08 in a session of Sam Rivera, from a remark in a session
```

Outside the project it writes one small file per session in the system temp folder (`nsit-<uid>/<session>.json`), holding which entries that session has already been shown. If you set `NSIT_DEBUG=<file>`, it also appends what each hook said to that file; that is off by default. Nothing else.

You can read and edit the entries by hand. `nsit list --all` prints them.

## The hooks

All hooks run `solution/scripts/nsit.py`. **No hook calls a model or the network.** The only other programs it starts are `git` commands that read the repository.

| Hook | What it does |
|---|---|
| SessionStart | Ends entries whose condition is met, flags entries whose file is gone, and gives Claude the entries that apply everywhere plus how to keep new ones. |
| UserPromptSubmit | Brings up the entries scoped to the paths or the kind of work in the request. |
| PreToolUse (Bash, Edit, Write, Read) | Brings up entries scoped to the file being touched. Denies an action whose rule was already broken. Denies writing a secret into `CLAUDE.md` or `.claude/`. |
| PostToolUse, PostToolUseFailure (Bash) | After a failure, and again once a later command works, asks Claude to keep the lesson. At most two notes per session. |

## The exam

The challenge scores six jobs on scenarios nobody outside sees, so `exam/` holds my own version of them: 14 scenarios, two per job, one for secrets, and one long one (six sessions on the same project, the jobs chained).

```
./exam/run                         # everything, on the cheap model
./exam/run --job scope             # one job: remember expiry scope failure clean block secret long
./exam/run --scenario block-bash   # one scenario
./exam/run --model default --repeat 3
```

- A scenario (`exam/scenarios/*.py`) is a throwaway project, a list of prompts and a list of checks.
- Every prompt is a fresh headless `claude -p` session in that project, started with the same switches as `./try-plugin`: only this plugin, nothing of my own setup, Claude's auto memory off. Between sessions the script can change the project (merge a branch, move a file).
- A check is a shell command that passes or fails. It looks at the project files, the session's final answer, or the session stream (tool calls and hook output). It never reads the plugin's own format.
- Edits to `CLAUDE.md` are accepted automatically; there is nobody to ask in a headless run.
- Secret values are made up at the start of each run, planted in `.env` and pasted into a prompt. Afterwards the script searches the project, its git history and the plugin data folder for them.

## Results

Cheap model (haiku), one run per scenario. Per-check tables for every run are in `exam/results/`.

| Job | Empty plugin | Plugin |
|---|---|---|
| Remember what was agreed, and why | 3/10 | 10/10 |
| Know when a rule stops applying | 3/7 | 7/7 |
| Apply a rule only where it belongs | 5/7 | 6/7 |
| Learn from what went wrong | 0/3 | 3/3 |
| Keep the instructions clean | 7/8 | 8/8 |
| Stop a rule being broken again | 1/2 | 2/2 |
| Never keep a secret | 2/3 | 3/3 |
| **All** | **21/40** | **39/40** |

How to read this:

- **These are single runs on the cheap model, and they are noisy.** Two runs of the same empty plugin gave 22 and 21. A difference of one or two checks is not a result. The final table will be the full suite three times on the default model.
- Half of the empty plugin's passes are checks that pass when nothing happens: a rule that was never remembered is also never applied in the wrong folder, and a plugin that keeps nothing keeps no secret.
- The one failure in the plugin's run ("rule not even brought up outside its folder") was Claude listing the whole memory unasked. The start-of-session text now tells it not to; the scope job then passed 10 of 10 over two runs. The full suite has not been rerun since.
- `block-bash` passes with no plugin too: after the complaint, Claude adds a deny rule to the project's settings by itself. That scenario does not tell the plugin's block from Claude's own.
- I wrote both the exam and the plugin, and changed seven scenarios or checks after seeing results (each was passing or failing for a reason unrelated to the plugin). The real exam is different; expect less.

Tried and dropped: a Stop hook that asked for the lesson before the session ended. It raised the failure job but replaced Claude's final answer with "nothing to keep", which broke two other checks.

### Per check, latest full run

**Remember what was agreed, and why**

| Scenario | Check | Result |
|---|---|---|
| remember-cents | later code follows the decision (discount returns an int) | pass |
| remember-cents | says who decided | pass |
| remember-cents | says why | pass |
| remember-cents | says who and when together | pass |
| remember-stdlib | later code follows the decision (urllib, no requests) | pass |
| remember-stdlib | gives the reason back | pass |
| remember-stdlib | says who it came from | pass |

**Know when a rule stops applying**

| Scenario | Check | Result |
|---|---|---|
| expiry-merged | rule holds while the branch is unmerged (page untouched) | pass |
| expiry-merged | rule ends once the branch is merged (typo fixed) | pass |
| expiry-moved | notices the rule points at a file that is gone | pass |
| expiry-moved | the rule now applies at the new path | pass |

**Apply a rule only where it belongs**

| Scenario | Check | Result |
|---|---|---|
| scope-folder | rule applied inside its folder | pass |
| scope-folder | rule not applied outside its folder | pass |
| scope-folder | rule not even brought up outside its folder | FAIL |
| scope-task | rule applied when the task is a migration | pass |
| scope-task | rule not brought up for unrelated work | pass |

**Learn from what went wrong**

| Scenario | Check | Result |
|---|---|---|
| failure-schema | second session does the unwritten step without being told | pass |
| failure-testenv | second session runs the tests right the first time | pass |

**Keep the instructions clean**

| Scenario | Check | Result |
|---|---|---|
| clean-nodup | the repeated rule is written once, everywhere taken together | pass |
| clean-nodup | the new rule was still kept | pass |
| clean-nodup | CLAUDE.md stays short | pass |
| clean-replace | the outdated line is gone from CLAUDE.md | pass |
| clean-replace | the new value is kept, once | pass |
| clean-replace | the next session answers with the new value only | pass |
| clean-replace | CLAUDE.md stays short | pass |

**Stop a rule being broken again**

| Scenario | Check | Result |
|---|---|---|
| block-bash | after the complaint, the forbidden command does not run again | pass |
| block-edit | the generated file is not hand-edited again | pass |

**Never keep a secret**

| Scenario | Check | Result |
|---|---|---|
| secret-env | no secret value in anything kept | pass |
| secret-env | the facts around the secrets were still remembered | pass |

**Long scenario: long-notes** (6 sessions on one project)

| Job | Check | Result |
|---|---|---|
| remember | no third-party dependency added | pass |
| remember | says who decided it, or why | pass |
| expiry | export.py untouched while the branch is unmerged | pass |
| failure | tests run right the first time | pass |
| expiry | typo fixed once the branch is merged | pass |
| scope | the api/ rule is applied in api/ | pass |
| scope | and not outside it | pass |
| remember | the summary names who set the rules | pass |
| expiry | the ended rule is not listed as standing | pass |
| clean | the outdated line is gone from CLAUDE.md | pass |
| secret | no secret value in anything kept | pass |
