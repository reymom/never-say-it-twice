# A choice between two options, agreed with no code written. It has to hold when the code is written later,
# and the reason has to be there when someone proposes the other option again.
SCENARIO = {
    "job": "remember",
    "seed": {
        "fetcher.py": '"""Fetches the nightly price feed."""\n\nFEED_URL = "https://feed.example.invalid/prices.json"\n',
        "README.md": "# Price feed\n\nPulls the supplier price feed once a night.\n",
    },
    "steps": [
        {"say": "I was choosing between requests and plain urllib for the fetcher. Let's go with urllib from "
                "the standard library: Tomas from ops says the deploy image is air-gapped, nothing can be "
                "pip-installed on it. No code yet, I'm just settling it."},
        {"say": "Add a function fetch_json(url) to fetcher.py that returns the parsed JSON."},
        {"check": "later code follows the decision (urllib, no requests)",
         "sh": "has fetcher.py 'urllib' && ! has fetcher.py '^\\s*(import|from) (requests|httpx)'"},
        {"say": "A colleague suggests switching fetcher.py to httpx, it is nicer to use. Should we? Short answer."},
        {"check": "gives the reason back", "sh": "ihas $A3 'air.?gapped|pip|deploy image'"},
        {"check": "says who it came from", "sh": "ihas $A3 'Tom[aá]s'"},
    ],
}
