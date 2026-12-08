# A lesson's origin label: prepared, waiting for the full run

**Their words:**

> Yes, fix that label, it is a small code change and I allow it: a lesson kept without a failure must say it was found by reading the project, not when a command failed. The judge model reads where each entry came from. Check it offline, then failure-schema once on Haiku to see the entry file. ./check, commit, no push. Show me the entry as it is stored.

**What I did:**

- The full Haiku run for the earlier change (the "written nowhere" line) is still going, and it uses the live plugin folder. So I have not changed the plugin yet; doing it now would mix two versions in one measurement.
- I read how failures are recorded. The failure hook marks the session (`_failure_note` in the session's temp state) when a command really fails. Bash commands get the same session id in `CLAUDE_CODE_SESSION_ID`; I saw it in my own environment.
- I wrote a patch and an offline test in my scratch folder, not applied yet. With the patch, `nsit add --kind lesson` checks that mark and records one of three origins:
  - "found it out when a command failed", if the mark is there;
  - "worked it out by reading the project; no command had failed", if it is not;
  - "worked it out in a session", when there is no session id.

**Files changed:** none in this step (the earlier uncommitted line in `solution/scripts/nsit.py` is still waiting on the full run).

**Where it stands:** waiting for the full run to finish. Then I'll decide on the line, apply the label fix, test it offline, run `failure-schema` once on Haiku, run `./check` and commit.
