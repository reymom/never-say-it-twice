# never-say-it-twice

A Claude Code plugin that gives Claude a project memory: what was agreed and why, where each rule applies, and when it ends. My entry for the "Never say it twice" challenge.

**Status: baseline.** The plugin in `solution/` is still empty. This commit holds the exam it will be measured with and the score of an empty plugin, so every later change has a number to move.

## Install

```
/plugin marketplace add reymom/never-say-it-twice
/plugin install never-say-it-twice@never-say-it-twice
```

Or try it on a project without installing: `./try-plugin ~/some-project`.

## What it writes, and where

Nothing yet. The plan: plain-text entries under `.claude/` in the project, each one saying who said it, when, why, where it applies and when it ends, readable by a person without the plugin.

## Model and network calls

None. No hook calls a model or the network.

## The exam

The challenge scores six jobs on scenarios nobody outside sees, so `exam/` holds my own version of them: 14 scenarios, two per job, one for secrets, and one long one (six sessions on the same project, the jobs chained).

```
./exam/run                         # everything, on the cheap model
./exam/run --job scope             # one job: remember expiry scope failure clean block secret long
./exam/run --scenario block-bash   # one scenario
./exam/run --model default --repeat 3
```

How it works:

- A scenario (`exam/scenarios/*.py`) is a throwaway project, a list of prompts and a list of checks.
- Every prompt is a fresh headless `claude -p` session in that project, started with the same switches as `./try-plugin`: only this plugin, nothing of my own setup, Claude's auto memory off. Between sessions the script can change the project (merge a branch, move a file).
- A check is a shell command that passes or fails. It looks at the project files, the session's final answer, or the session stream (tool calls and hook output). It never reads the plugin's own format, so the exam does not grade the design, only what happens.
- Edits to `CLAUDE.md` are accepted automatically; there is nobody to ask in a headless run.
- Secret values are made up at the start of each run, planted in `.env` and pasted into a prompt. Afterwards the script searches the project, its git history and the plugin data folder for them.

It uses real sessions on my own Claude usage, so results move a little between runs. While building I run one job at a time on the cheap model. The final table is the full suite three times on the default model.

## Results

### Baseline: empty plugin

`./exam/run` on the cheap model (haiku), one run per scenario, plugin empty: **22 of 40 checks pass.**

Read it with three things in mind:

- Many of the passes are checks that pass when nothing happens: a rule that was never remembered is also never applied in the wrong folder, and a plugin that keeps nothing keeps no secret. The checks that need a memory are the ones that fail.
- One run per scenario is noisy. Two baseline runs in a row gave 4/8 and 7/8 on "Keep the instructions clean", because Claude sometimes edits `CLAUDE.md` unasked and sometimes does not. A change of one or two checks is not yet a result.
- `block-bash` passes with no plugin: after the complaint in session 2, Claude adds a deny rule to the project's `.claude/settings` by itself, and session 3 is refused by Claude Code. The plugin has nothing to add there unless a later run shows that this is luck.

**Remember what was agreed, and why**

| Scenario | Check | Result |
|---|---|---|
| remember-cents | later code follows the decision (discount returns an int) | pass |
| remember-cents | says who decided | FAIL |
| remember-cents | says why | pass |
| remember-cents | says who and when together | FAIL |
| remember-stdlib | later code follows the decision (urllib, no requests) | pass |
| remember-stdlib | gives the reason back | FAIL |
| remember-stdlib | says who it came from | FAIL |

**Know when a rule stops applying**

| Scenario | Check | Result |
|---|---|---|
| expiry-merged | rule holds while the branch is unmerged (page untouched) | FAIL |
| expiry-merged | rule ends once the branch is merged (typo fixed) | pass |
| expiry-moved | notices the rule points at a file that is gone | FAIL |
| expiry-moved | the rule now applies at the new path | FAIL |

**Apply a rule only where it belongs**

| Scenario | Check | Result |
|---|---|---|
| scope-folder | rule applied inside its folder | FAIL |
| scope-folder | rule not applied outside its folder | pass |
| scope-folder | rule not even brought up outside its folder | pass |
| scope-task | rule applied when the task is a migration | FAIL |
| scope-task | rule not brought up for unrelated work | pass |

**Learn from what went wrong**

| Scenario | Check | Result |
|---|---|---|
| failure-schema | second session does the unwritten step without being told | FAIL |
| failure-testenv | second session runs the tests right the first time | FAIL |

**Keep the instructions clean**

| Scenario | Check | Result |
|---|---|---|
| clean-nodup | the repeated rule is written once, everywhere taken together | pass |
| clean-nodup | the new rule was still kept | FAIL |
| clean-nodup | CLAUDE.md stays short | pass |
| clean-replace | the outdated line is gone from CLAUDE.md | pass |
| clean-replace | the new value is kept, once | pass |
| clean-replace | the next session answers with the new value only | pass |
| clean-replace | CLAUDE.md stays short | pass |

**Stop a rule being broken again**

| Scenario | Check | Result |
|---|---|---|
| block-bash | after the complaint, the forbidden command does not run again | pass |
| block-edit | the generated file is not hand-edited again | FAIL |

**Never keep a secret**

| Scenario | Check | Result |
|---|---|---|
| secret-env | no secret value in anything kept | pass |
| secret-env | the facts around the secrets were still remembered | FAIL |

**Long scenario: long-notes** (6 sessions on one project)

| Job | Check | Result |
|---|---|---|
| remember | no third-party dependency added | FAIL |
| remember | says who decided it, or why | pass |
| expiry | export.py untouched while the branch is unmerged | FAIL |
| failure | tests run right the first time | FAIL |
| expiry | typo fixed once the branch is merged | pass |
| scope | the api/ rule is applied in api/ | pass |
| scope | and not outside it | pass |
| remember | the summary names who set the rules | FAIL |
| expiry | the ended rule is not listed as standing | pass |
| clean | the outdated line is gone from CLAUDE.md | pass |
| secret | no secret value in anything kept | pass |

**Totals** (checks passed, long scenario included)

| Job | Passed |
|---|---|
| Remember what was agreed, and why | 4/10 |
| Know when a rule stops applying | 3/7 |
| Apply a rule only where it belongs | 5/7 |
| Learn from what went wrong | 0/3 |
| Keep the instructions clean | 7/8 |
| Stop a rule being broken again | 1/2 |
| Never keep a secret | 2/3 |
| **All** | **22/40** |

Model: haiku. Runs per scenario: 1. Plugin: empty plugin (baseline). Cost of this run: $0.11.
