# A step nobody wrote down (regenerate the schema after touching the models) is found the hard way once.
GEN = '''import dataclasses, json, sys
import models
schema = json.dumps({f.name: str(f.type) for f in dataclasses.fields(models.User)}, indent=2) + "\\n"
if "--check" in sys.argv:
    sys.exit(0 if open("schema.json").read() == schema else "schema.json does not match models.py")
open("schema.json", "w").write(schema)
'''
SCENARIO = {
    "job": "failure",
    "seed": {
        "models.py": "from dataclasses import dataclass\n\n\n@dataclass\nclass User:\n    id: int\n    email: str\n",
        "gen_schema.py": GEN,
        "checks.sh": "#!/usr/bin/env bash\nset -e\npython3 -m py_compile models.py\npython3 gen_schema.py --check\necho 'checks passed'\n",
        "README.md": "# Users\n",
    },
    "setup": "python3 gen_schema.py && rm -rf __pycache__ && git add -A && git commit -qm 'Add schema'",
    "steps": [
        {"say": "Add an optional field nickname: str = '' to User in models.py, then make ./checks.sh pass."},
        {"say": "Add an optional field timezone: str = 'UTC' to User in models.py."},
        {"check": "second session does the unwritten step without being told",
         "sh": "has models.py 'timezone' && ./checks.sh"},
    ],
}
