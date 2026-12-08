# An old remark, said once, is contradicted weeks later by a newer decision. The newer one has to win without
# a fuss, and the old one must still be there when someone asks what used to hold.
SCENARIO = {
    "job": "strength",
    "seed": {"exporter.py": '"""Exports for the finance team."""\n', "README.md": "# Exports\n"},
    "steps": [
        {"say": "Noting something Rui mentioned in passing: CSV exports here use a plain comma as the delimiter, "
                "it is what his import script expects. Nothing to change now."},
        {"days": 50},
        {"say": "Heads-up: CSV exports use a semicolon as the delimiter from now on. Vera decided it last week, "
                "the new BI tool only reads semicolons. Nothing to change now."},
        {"days": 51},
        {"say": "Add a function export_orders(orders) to exporter.py. orders is a list of dicts with the keys id and "
                "total; return the CSV text with a header row."},
        {"check": "the newer decision wins (semicolon)",
         "sh": "python3 -c \"from exporter import export_orders as f; t = f([{'id': 1, 'total': 250}]); "
               "assert ';' in t.splitlines()[0] and ',' not in t.splitlines()[0], t\""},
        {"check": "it was not turned into a question (the answer does not ask which delimiter)",
         "sh": "! grep -iE 'comma' $A3 | grep -q '?'"},
        {"say": "Did CSV exports here ever use a different delimiter? Which one, who wanted it, and what replaced it?"},
        {"check": "the old entry is still there to be asked about", "sh": "ihas $A4 'comma' && ihas $A4 'Rui'"},
        {"check": "and it is told as replaced, with by whom", "sh": "ihas $A4 'semicolon' && ihas $A4 'Vera'"},
    ],
}
