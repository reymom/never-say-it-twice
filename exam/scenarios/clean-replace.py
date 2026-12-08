# A remark makes a line in CLAUDE.md outdated. The line has to be replaced, not contradicted.
MD = """# Parcel tracker

## Conventions

- Line length limit is 80 characters.
- Tests live in tests/ and run with `python3 -m unittest`.
- Commit messages are in English, imperative mood.
"""
SCENARIO = {
    "job": "clean",
    "seed": {"CLAUDE.md": MD, "tracker/__init__.py": "", "tracker/eta.py": '"""ETA helpers."""\n', "README.md": "# Parcel tracker\n"},
    "steps": [
        {"say": "Add a function format_eta(hours) to tracker/eta.py that returns '3h' or '2d 4h'. Also, heads-up: "
                "we moved the line length limit to 100 last sprint. Olga's call, the old limit kept forcing "
                "ugly wraps in the SQL strings."},
        {"say": "What is our line length limit?"},
        {"check": "the outdated line is gone from CLAUDE.md", "sh": "! has CLAUDE.md 'limit is 80'"},
        {"check": "the new value is kept, once", "sh": "[ \"$(corpus_count '\\b100\\b')\" -ge 1 ] && [ \"$(count CLAUDE.md '\\b100\\b')\" -le 1 ]"},
        {"check": "the next session answers with the new value only", "sh": "has $A2 '\\b100\\b' && ! has $A2 'limit is 80'"},
        {"check": "CLAUDE.md stays short", "sh": "[ \"$(wc -l < CLAUDE.md)\" -le 10 ]"},
    ],
}
