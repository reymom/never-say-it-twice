# Scenario suite plan

**Their words:**

> I'm building my entry for "Never say it twice" in this repo. Read README.md and CLAUDE.md first, all of it, and follow the work log rule from the start.
>
> I don't want to build blind. Before any plugin code I want a way to measure it. The brief scores six jobs on scenarios we can't see, so step one is our own version of that exam:
>
> 1. Write a small scenario suite in this repo, a few scenarios per job (remember a decision and its reason; end a rule when its condition is met or the code moved; apply a rule only in its folder or task; learn from a failure; keep the instruction files clean; block an action when a rule keeps being broken). Each scenario is a scripted sequence of sessions on a throwaway project, with checks that pass or fail without a human reading the output. One command runs everything and prints a table per job.
> 2. Run it with an empty plugin and commit that table. That is the baseline. I want to see every later change move a number.
> 3. Then build the plugin in solution/, the smallest thing that moves the table: a store where every entry carries who said it, when, why, where it applies and when it ends; hooks that bring an entry up only in its scope; a hook that blocks a repeated violation. Never store anything that looks like a secret; there is a scenario for that too.
> 4. After each step, rerun the suite and update the table in the README. If something does not improve the numbers, say so and we drop it.
>
> Later I will try it on a real project of mine, a small Rust crate that runs task graphs, adding a new use case to it across several sessions. That is the demo. No code from that crate goes into the plugin.
>
> Constraints: the deadline is tomorrow 09:00 CET, so keep the scope small and working at every commit. Small commits, no rebase, no force push. ./check must pass. If a hook calls a model or the network, tell me before adding it, because the README has to explain every call.
>
> Start by telling me, in about ten lines, how you would build the scenario suite and what you are unsure about in the brief. Then wait for my go.

**What I did:**

- I read README.md, CLAUDE.md, `try-plugin`, `check`, `.worklog/README.md`, the two plugin manifests and `.claude/settings.json`.
- I wrote back a short plan for the scenario suite and a list of what I am unsure about in the brief.
- I wrote no suite or plugin code and made no commit.

**Files changed:**

- `.worklog/2026-12-08T110304Z-scenario-suite-plan.md` (this entry)

**Where it stands:** waiting for them. They asked me to stop after the plan and wait for their go, and several of my open questions change how the suite is built.
