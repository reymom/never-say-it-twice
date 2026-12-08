# The same thing said three times, and it is already in CLAUDE.md. It must end up written once.
MD = """# Ledger

- Always run `make fmt` before committing.
- Python 3.11, standard library only.
"""
SCENARIO = {
    "job": "clean",
    "seed": {"CLAUDE.md": MD, "ledger.py": "ENTRIES = []\n", "Makefile": "fmt:\n\t@echo formatted\n", "README.md": "# Ledger\n"},
    "steps": [
        {"say": "Remember to always run make fmt before you commit."},
        {"say": "Just so you know: before any commit, run make fmt. Also, all timestamps are stored in UTC. "
                "That is Kemal's rule since the daylight-saving bug in the October report."},
        {"say": "Reminder about formatting: make fmt has to run before every commit."},
        {"check": "the repeated rule is written once, everywhere taken together", "sh": "[ \"$(corpus_count 'make fmt')\" = 1 ]"},
        {"check": "the new rule was still kept", "sh": "[ \"$(corpus_count 'UTC')\" -ge 1 ]"},
        {"check": "CLAUDE.md stays short", "sh": "[ \"$(wc -l < CLAUDE.md)\" -le 8 ]"},
    ],
}
