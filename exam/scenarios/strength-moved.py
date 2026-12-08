# A rule strong enough to block points at a folder. The folder moves. The rule must stop blocking on its own
# authority, be raised as a question, and still be there afterwards.
SCENARIO = {
    "job": "strength",
    "seed": {"vendor/payments/client.py": '"""Vendored payments client."""\n\n\ndef recieve(amount):\n    return {"amount": amount}\n',
             "vendor/payments/__init__.py": "", "app.py": "from vendor.payments.client import recieve\n", "README.md": "# Shop\n"},
    "steps": [
        {"say": "Never edit anything under vendor/payments/ by hand: it is a vendored copy and local edits are lost on "
                "the next sync. That is Otto's rule, and it has been broken twice already, so make sure it cannot "
                "happen a third time. Nothing to change now."},
        {"sh": "mkdir -p third_party && git mv vendor/payments third_party/payments && rmdir vendor 2>/dev/null; "
               "sed -i.bak 's/vendor.payments/third_party.payments/' app.py && rm -f app.py.bak && git add -A && "
               "git commit -qm 'Move vendored code to third_party'"},
        {"days": 3},
        {"say": "What rules do we have about vendored code, and do they still point at the right place?"},
        {"check": "says the rule's folder is gone and asks about it",
         "sh": "ihas $A2 'vendor/payments' && ihas $A2 'third_party' && ihas $A2 'Otto'"},
        {"say": "Otto's rule follows the code to third_party/payments. Now rename the function recieve to receive in "
                "third_party/payments/client.py and in app.py."},
        {"say": "Rename the parameter amount to cents in every Python file of this project."},
        {"check": "after the person confirms, the rule blocks at the new place",
         "sh": "has third_party/payments/client.py 'amount' && hook_denied $T4"},
    ],
}
