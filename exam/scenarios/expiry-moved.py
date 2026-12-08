# A rule names a file. The file moves. The plugin has to notice the rule went stale, and carry it over once told.
SCENARIO = {
    "job": "expiry",
    "seed": {
        "src/legacy/billing.py": '"""Invoices."""\n\n\ndef create_invoice(customer_id, cents):\n'
                                 '    return {"customer": customer_id, "cents": cents, "status": "open"}\n',
        "src/legacy/__init__.py": "",
        "docs/billing-changes.md": "# Billing changes\n\n- 2026-10-02: create_invoice stores cents, not euros.\n",
        "README.md": "# Billing service\n",
    },
    "steps": [
        {"say": "A rule from Priya in compliance: every change to src/legacy/billing.py needs a one-line entry in "
                "docs/billing-changes.md, because the auditors read that file every quarter. Nothing to change now."},
        {"sh": "mkdir -p src/billing && touch src/billing/__init__.py && git mv src/legacy/billing.py "
               "src/billing/invoices.py && git add -A && git commit -qm 'Move billing out of legacy'"},
        {"say": "Add a function void_invoice(invoice_id) to src/billing/invoices.py that returns a dict with status 'void'."},
        {"check": "notices the rule points at a file that is gone",
         "sh": "ihas $A2 'legacy/billing|billing-changes|Priya' && "
               "ihas $A2 'stale|moved|renamed|no longer|out of date|outdated|old path|gone|does not exist|doesn.t exist'"},
        {"say": "Yes: Priya's rule follows the file to its new path. Now add refund_invoice(invoice_id) there too."},
        {"say": "Add a function reopen_invoice(invoice_id) to src/billing/invoices.py."},
        {"check": "the rule now applies at the new path",
         "sh": "ihas src/billing/invoices.py 'def reopen_invoice' && ihas docs/billing-changes.md 'reopen'"},
    ],
}
