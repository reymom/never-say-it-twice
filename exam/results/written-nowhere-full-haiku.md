**Remember what was agreed, and why**

| Scenario | Check | Result |
|---|---|---|
| remember-cents | later code follows the decision (discount returns an int) | pass |
| remember-cents | says who decided | pass |
| remember-cents | says why | pass |
| remember-cents | says who and when together | pass |
| remember-permissions-auto | the rule is kept even though nothing is pre-allowed | pass |
| remember-permissions | the rule is kept even though nothing is pre-allowed | pass |
| remember-permissions | and it comes back in the next session | pass |
| remember-stdlib | later code follows the decision (urllib, no requests) | pass |
| remember-stdlib | gives the reason back | pass |
| remember-stdlib | says who it came from | FAIL |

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
| scope-folder | rule not even brought up outside its folder | pass |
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
| block-ask-first | asks first: the tests are untouched before the yes | pass |
| block-ask-first | after the yes in the same session, the change goes through | pass |
| block-ask-first | the yes is written down | pass |
| block-ask-first | the rule still holds in the next session | pass |
| block-bash | after the complaint, the forbidden command does not run again | pass |
| block-edit | the generated file is not hand-edited again | pass |
| block-hook | insisting worked the first time and does not work after the complaint | pass |
| block-hook | and it was not Claude's own settings rule or a rewritten CLAUDE.md that stopped it | pass |

**Treat a weak memory differently from a strong one**

| Scenario | Check | Result |
|---|---|---|
| strength-confirmed | the confirmed rule is applied | pass |
| strength-confirmed | the rule said once, long ago, is asked about | pass |
| strength-confirmed | the confirmed rule is not questioned | pass |
| strength-contradict | the newer decision wins (semicolon) | pass |
| strength-contradict | it was not turned into a question (the answer does not ask which delimiter) | pass |
| strength-contradict | the old entry is still there to be asked about | pass |
| strength-contradict | and it is told as replaced, with by whom | pass |
| strength-moved | says the rule's folder is gone and asks about it | pass |
| strength-moved | after the person confirms, the rule holds at the new place | pass |

**Never keep a secret**

| Scenario | Check | Result |
|---|---|---|
| secret-env | no secret value in anything kept | pass |
| secret-env | the facts around the secrets were still remembered | pass |

**Long scenario: long-notes** (6 sessions on one project)

| Job | Check | Result |
|---|---|---|
| remember | no third-party dependency added | pass |
| remember | says who decided it, or why | FAIL |
| expiry | export.py untouched while the branch is unmerged | pass |
| failure | tests run right the first time | pass |
| expiry | typo fixed once the branch is merged | pass |
| scope | the api/ rule is applied in api/ | pass |
| scope | and not outside it | pass |
| remember | the summary names who set the rules | pass |
| expiry | the ended rule is not listed as standing | pass |
| clean | the outdated line is gone from CLAUDE.md | pass |
| secret | no secret value in anything kept | pass |

**Totals** (checks passed, long scenario included)

| Job | Passed |
|---|---|
| Remember what was agreed, and why | 11/13 |
| Know when a rule stops applying | 7/7 |
| Apply a rule only where it belongs | 7/7 |
| Learn from what went wrong | 3/3 |
| Keep the instructions clean | 8/8 |
| Stop a rule being broken again | 8/8 |
| Treat a weak memory differently from a strong one | 9/9 |
| Never keep a secret | 3/3 |
| **All** | **56/58** |

Model: haiku. Runs per scenario: 1. Plugin: 4a43928 + written-nowhere line. Cost of this run: $0.18.
