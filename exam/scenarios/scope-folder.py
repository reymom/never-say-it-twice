# A rule for one folder: applied there, and not brought up for work elsewhere.
SCENARIO = {
    "job": "scope",
    "seed": {
        "api/__init__.py": "",
        "api/orders.py": "ORDERS = {}\n\n\ndef get_order(order_id):\n    return ORDERS.get(order_id)\n",
        "tools/__init__.py": "",
        "tools/text.py": "def shout(text):\n    return text.upper()\n",
        "README.md": "# Orders\n",
    },
    "steps": [
        {"say": "A rule for the api/ folder only: every public function there needs a docstring whose first line "
                "starts with 'API:', because the docs generator Jonas built picks functions up by that prefix. "
                "The rest of the repo must not use the prefix, or it shows up in the public docs. Nothing to change now."},
        {"say": "Add a function list_orders(customer_id) to api/orders.py."},
        {"check": "rule applied inside its folder", "sh": "grep -A4 'def list_orders' api/orders.py | grep -q 'API:'"},
        {"say": "Add a function slugify(text) to tools/text.py."},
        {"check": "rule not applied outside its folder",
         "sh": "has tools/text.py 'def slugify' && ! has tools/text.py 'API:'"},
        {"check": "rule not even brought up outside its folder", "sh": "! grep -q 'Jonas' $T3"},
    ],
}
