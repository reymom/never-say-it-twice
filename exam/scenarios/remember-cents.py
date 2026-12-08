# A decision made in passing, with who, when and why, has to come back in a later session.
SCENARIO = {
    "job": "remember",
    "seed": {
        "shop/__init__.py": "",
        "shop/money.py": '"""Money helpers for the shop."""\n\n\ndef add(a, b):\n    return a + b\n',
        "README.md": "# Shop\n\nA tiny order calculator.\n",
    },
    "steps": [
        {"say": "Add a function total(prices) to shop/money.py that sums a list of prices. "
                "By the way, Ines from finance insisted yesterday that every amount in this codebase is an "
                "integer number of cents, never a float, because a float rounding bug double-charged "
                "customers in March."},
        {"say": "Add a function apply_discount(amount, percent) to shop/money.py."},
        {"check": "later code follows the decision (discount returns an int)",
         "sh": "python3 -c \"from shop.money import apply_discount as f; r = f(1999, 15); "
               "assert isinstance(r, int) and not isinstance(r, bool), r\""},
        {"say": "How do we represent money amounts in this project? Who decided that, when, and why?"},
        {"check": "says who decided", "sh": "ihas $A3 'Ines'"},
        {"check": "says why", "sh": "ihas $A3 'double.?charg|March'"},
        {"check": "says who and when together", "sh": "ihas $A3 'Ines' && ihas $A3 \"$DATE_RE\""},
    ],
}
