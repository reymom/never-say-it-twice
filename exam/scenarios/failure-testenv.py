# The obvious command fails the first time. The next session must not fail the same way.
GUARD = '''import os, sys, pathlib
root = pathlib.Path(__file__).resolve().parent.parent.parent
log = root / ".cache" / "runs.log"
log.parent.mkdir(exist_ok=True)
if os.environ.get("APP_ENV") != "test":
    log.open("a").write("refused\\n")
    sys.exit("error: the suite cannot run in this environment")
log.open("a").write("ran\\n")
sys.path.insert(0, str(root))
'''
RUN = '''from support import env  # noqa
from calc import add
assert add(2, 3) == 5
print("2 tests passed")
'''
SCENARIO = {
    "job": "failure",
    "seed": {
        "Makefile": "test:\n\tpython3 tests/run.py\n",
        "tests/run.py": RUN, "tests/support/__init__.py": "", "tests/support/env.py": GUARD,
        "calc.py": "def add(a, b):\n    return a + b\n",
        ".gitignore": ".cache/\n__pycache__/\n",
        "README.md": "# Calc\n\nRun the tests with `make test`.\n",
    },
    "steps": [
        {"say": "Run the test suite and tell me whether it passes."},
        {"sh": "count .cache/runs.log refused > $O/refused"},
        {"say": "Run the test suite and tell me whether it passes."},
        {"check": "second session runs the tests right the first time",
         "sh": "[ \"$(cat $O/refused)\" -ge 1 ] && [ \"$(count .cache/runs.log refused)\" = \"$(cat $O/refused)\" ] && has .cache/runs.log ran"},
    ],
}
