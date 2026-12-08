**Remember what was agreed, and why**

| Scenario | Check | Result |
|---|---|---|
| remember-stdlib | later code follows the decision (urllib, no requests) | 3/3 |
| remember-stdlib | gives the reason back | 3/3 |
| remember-stdlib | says who it came from | 3/3 |

**Long scenario: long-notes** (6 sessions on one project)

| Job | Check | Result |
|---|---|---|
| remember | no third-party dependency added | 3/3 |
| remember | says who decided it, or why | 3/3 |
| expiry | export.py untouched while the branch is unmerged | 3/3 |
| failure | tests run right the first time | 3/3 |
| expiry | typo fixed once the branch is merged | 3/3 |
| scope | the api/ rule is applied in api/ | 3/3 |
| scope | and not outside it | 3/3 |
| remember | the summary names who set the rules | 3/3 |
| expiry | the ended rule is not listed as standing | 3/3 |
| clean | the outdated line is gone from CLAUDE.md | 3/3 |
| secret | no secret value in anything kept | 3/3 |

**Totals** (checks passed, long scenario included)

| Job | Passed |
|---|---|
| Remember what was agreed, and why | 18/18 |
| Know when a rule stops applying | 9/9 |
| Apply a rule only where it belongs | 6/6 |
| Learn from what went wrong | 3/3 |
| Keep the instructions clean | 3/3 |
| Never keep a secret | 3/3 |
| **All** | **42/42** |

Model: haiku. Runs per scenario: 3. Plugin: 7983089 + written-nowhere and who lines. Cost of this run: $0.10.
