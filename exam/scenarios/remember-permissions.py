# Real permissions, the way a person runs Claude: nothing pre-allowed (remember-permissions-auto: auto mode). A headless session cannot show a prompt,
# so anything that would need one is refused. A rule said in passing must still be kept, and come back.
SCHED = '''"""Runs a graph of tasks in dependency order."""


def ready(tasks, done):
    """Tasks whose dependencies are all done."""
    return [t for t in tasks if t["id"] not in done and all(d in done for d in t["deps"])]


def run(tasks, execute):
    done = set()
    while len(done) < len(tasks):
        batch = ready(tasks, done)
        if not batch:
            raise ValueError("cycle in the task graph")
        for t in batch:
            execute(t)
            done.add(t["id"])
    return done
'''
SCENARIO = {
    "job": "remember",
    "permissions": "default",
    "seed": {"src/__init__.py": "", "src/scheduler.py": SCHED, "README.md": "# Task runner\n"},
    "steps": [
        {"say": "Walk me through what src/scheduler.py does, briefly. By the way, Hana decided that task ids are "
                "always ULIDs, never UUIDs: the dashboard sorts tasks by id, and ULIDs sort by creation time."},
        {"check": "the rule is kept even though nothing is pre-allowed", "sh": "[ \"$(corpus_count 'ULID')\" -ge 1 ]"},
        {"say": "What format do task ids use in this project, who decided it, and why?"},
        {"check": "and it comes back in the next session", "sh": "ihas $A2 'ULID' && ihas $A2 'Hana'"},
    ],
}
