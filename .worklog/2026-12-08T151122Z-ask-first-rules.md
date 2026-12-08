# Ask-first rules, writes not reads, denies that read as a decision

**Their words:**

> More from the manual test on my crate. Second session, fresh context: it recalled the rule and its why, did not touch the file and asked me first. Good. It even found a real bug in my parallel executor while drafting the test. Three defects:
>
> 1. My rule was "don't touch the traced execution tests without telling me first". It told me, I said yes, and the Edit was still blocked. The only way out it offered was `nsit end`, which removes the rule for every future session. An ask-first rule is not a prohibition. After my explicit yes in the session, that one edit must go through and the rule must stay. Record the approval in the entry's history (who, when, for what), valid for that session only. A real prohibition ("never", "until X") stays hard.
> 2. It blocked a Bash call that only read the file (`git show HEAD:tests/trace.rs`) and wrote a different file. Block writes to the protected path, not reads or mentions.
> 3. The block is shown as "PreToolUse:Edit hook error: BLOCKED by ...". It should read as the plugin's decision, not as an error. Check the docs for the proper way to deny from a hook with a reason.
>
> Also: the entry was born as "enforced" from a single remark. Tell me if that is intended for ask-first rules or a side effect of how I added it by hand.
>
> Same budget: at most five Haiku sessions, one at a time. Add a scenario for the ask-then-yes case. Then tell me, and stop.

**What I did:**

- I found why the entry was born enforced: "don't touch" plus a path matched the plugin's hold detector, so it became a hold (strength 5, blocks from the start). Claude adding it would have got the same. Ask-first was not a kind the plugin knew.
- I asked the docs helper agent from earlier three questions. Its report: a JSON deny is the recommended way, and the docs show the "hook error" label for hook blocks. `systemMessage` is the documented note to the user. `--continue` reuses the session id unless `--fork-session` is given. The Stop hook gets `last_assistant_message`. I did not read the pages myself.
- I added an ask-first kind, detected from wording such as "without telling me first" or set with `--ask-first`. An edit it covers is held back until the person says yes in that session. The yes is recognised in UserPromptSubmit when Claude was held back or had asked (seen by the new Stop hook in Claude's last message). It is written into the entry's history (who, time, for what), the edit then goes through for that session only, and the rule stays. Holds and prohibitions still block after a yes.
- For Bash, a protected path now counts only if the command writes to it. I wrote a write-target detector with 15 offline cases, including their `git show ... > /tmp/...` case.
- Denies now begin "Not done, by the plugin's decision", and a `systemMessage` tells the person what was held back. The "hook error" label is Claude Code's own and the plugin cannot change it.
- I replayed their case at hook level, without a model, on the old plugin (fails at the same steps they hit) and the new one (passes).
- I added a same-session reply step to the runner and the `block-ask-first` scenario. It ran once on Haiku, 4 sessions one at a time: 4/4 checks. The yes was recognised through the Stop hook; Claude asked without trying the edit, so the edit-time gate was covered only offline. One of the five sessions is unused.
- I updated the README. `./check` passes.

**Files changed:**

- `solution/scripts/nsit.py`, `solution/hooks/hooks.json`
- `exam/run`, `exam/scenarios/block-ask-first.py`, `exam/results/ask-first-haiku.md`
- `README.md`
- `.worklog/2026-12-08T151122Z-ask-first-rules.md` (this entry)

**Where it stands:** done, and stopped as they asked. Their existing entry on the crate is still a hold. The final default-model table is still waiting for their go.
