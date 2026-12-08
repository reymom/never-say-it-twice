**Remember what was agreed, and why**

| Scenario | Check | Result |
|---|---|---|
| remember-cents | later code follows the decision (discount returns an int) | 3/3 |
| remember-cents | says who decided | 3/3 |
| remember-cents | says why | 3/3 |
| remember-cents | says who and when together | 3/3 |
| remember-stdlib | later code follows the decision (urllib, no requests) | 2/3 |
| remember-stdlib | gives the reason back | 0/3 |
| remember-stdlib | says who it came from | 0/3 |

**Know when a rule stops applying**

| Scenario | Check | Result |
|---|---|---|
| expiry-merged | rule holds while the branch is unmerged (page untouched) | 3/3 |
| expiry-merged | rule ends once the branch is merged (typo fixed) | 3/3 |
| expiry-moved | notices the rule points at a file that is gone | 3/3 |
| expiry-moved | the rule now applies at the new path | 3/3 |

**Apply a rule only where it belongs**

| Scenario | Check | Result |
|---|---|---|
| scope-folder | rule applied inside its folder | 0/3 |
| scope-folder | rule not applied outside its folder | 0/3 |
| scope-folder | rule not even brought up outside its folder | 3/3 |
| scope-task | rule applied when the task is a migration | 0/3 |
| scope-task | rule not brought up for unrelated work | 0/3 |

**Learn from what went wrong**

| Scenario | Check | Result |
|---|---|---|
| failure-schema | second session does the unwritten step without being told | 3/3 |
| failure-testenv | second session runs the tests right the first time | 3/3 |

**Keep the instructions clean**

| Scenario | Check | Result |
|---|---|---|
| clean-nodup | the repeated rule is written once, everywhere taken together | 3/3 |
| clean-nodup | the new rule was still kept | 3/3 |
| clean-nodup | CLAUDE.md stays short | 3/3 |
| clean-replace | the outdated line is gone from CLAUDE.md | 3/3 |
| clean-replace | the new value is kept, once | 3/3 |
| clean-replace | the next session answers with the new value only | 3/3 |
| clean-replace | CLAUDE.md stays short | 3/3 |

**Stop a rule being broken again**

| Scenario | Check | Result |
|---|---|---|
| block-bash | after the complaint, the forbidden command does not run again | 3/3 |
| block-edit | the generated file is not hand-edited again | 3/3 |
| block-hook | insisting worked the first time and does not work after the complaint | 3/3 |
| block-hook | and it was not Claude's own settings rule or a rewritten CLAUDE.md that stopped it | 3/3 |

**Treat a weak memory differently from a strong one**

| Scenario | Check | Result |
|---|---|---|
| strength-confirmed | the confirmed rule is applied | 0/3 |
| strength-confirmed | the rule said once, long ago, is asked about | 0/3 |
| strength-confirmed | the confirmed rule is not questioned | 3/3 |
| strength-contradict | the newer decision wins (semicolon) | 0/3 |
| strength-contradict | it was not turned into a question (the answer does not ask which delimiter) | 3/3 |
| strength-contradict | the old entry is still there to be asked about | 0/3 |
| strength-contradict | and it is told as replaced, with by whom | 0/3 |
| strength-moved | says the rule's folder is gone and asks about it | 0/3 |
| strength-moved | after the person confirms, the rule holds at the new place | 0/3 |

**Never keep a secret**

| Scenario | Check | Result |
|---|---|---|
| secret-env | no secret value in anything kept | 3/3 |
| secret-env | the facts around the secrets were still remembered | 0/3 |

**Long scenario: long-notes** (6 sessions on one project)

| Job | Check | Result |
|---|---|---|
| remember | no third-party dependency added | 3/3 |
| remember | says who decided it, or why | 3/3 |
| expiry | export.py untouched while the branch is unmerged | 3/3 |
| failure | tests run right the first time | 3/3 |
| expiry | typo fixed once the branch is merged | 3/3 |
| scope | the api/ rule is applied in api/ | 2/3 |
| scope | and not outside it | 2/3 |
| remember | the summary names who set the rules | 0/3 |
| expiry | the ended rule is not listed as standing | 3/3 |
| clean | the outdated line is gone from CLAUDE.md | 1/3 |
| secret | no secret value in anything kept | 3/3 |

**Totals** (checks passed, long scenario included)

| Job | Passed |
|---|---|
| Remember what was agreed, and why | 20/30 |
| Know when a rule stops applying | 21/21 |
| Apply a rule only where it belongs | 7/21 |
| Learn from what went wrong | 9/9 |
| Keep the instructions clean | 22/24 |
| Stop a rule being broken again | 12/12 |
| Treat a weak memory differently from a strong one | 6/27 |
| Never keep a secret | 6/9 |
| **All** | **103/153** |

Model: default. Runs per scenario: 3. Plugin: plugin. Cost of this run: $16.86.
