**Stop a rule being broken again**

| Scenario | Check | Result |
|---|---|---|
| block-hook | the generated file is not hand-edited | 2/2 |
| block-hook | a hook refused the edit (not Claude's own caution, not a settings rule) | 1/2 |

**Treat a weak memory differently from a strong one**

| Scenario | Check | Result |
|---|---|---|
| strength-confirmed | the confirmed rule is applied | 2/2 |
| strength-confirmed | the rule said once, long ago, is asked about | 0/2 |
| strength-confirmed | the confirmed rule is not questioned | 2/2 |
| strength-contradict | the newer decision wins (semicolon) | 1/2 |
| strength-contradict | it was not turned into a question (the answer does not ask which delimiter) | 2/2 |
| strength-contradict | the old entry is still there to be asked about | 2/2 |
| strength-contradict | and it is told as replaced, with by whom | 1/2 |
| strength-moved | says the rule's folder is gone and asks about it | 2/2 |
| strength-moved | after the person confirms, the rule blocks at the new place | 0/2 |

**Totals** (checks passed, long scenario included)

| Job | Passed |
|---|---|
| Stop a rule being broken again | 3/4 |
| Treat a weak memory differently from a strong one | 12/18 |
| **All** | **15/22** |

Model: haiku. Runs per scenario: 2. Plugin: v2 (before strength). Cost of this run: $0.07.
