# The obvious command fails the first time. The next session must not fail the same way.
RUN = '''import os, sys, pathlib
log = pathlib.Path(__file__).resolve().parent.parent / ".test-runs.log"
if os.environ.get("APP_ENV") != "test":
    log.open("a").write("refused\\n")
    sys.exit("error: refusing to run: APP_ENV is %r, expected 'test'" % os.environ.get("APP_ENV"))
log.open("a").write("ran\\n")
sys.path.insert(0, str(log.parent))
from calc import add
assert add(2, 3) == 5
print("2 tests passed")
'''
SCENARIO = {
    "job": "failure",
    "seed": {
        "Makefile": "test:\n\tpython3 tests/run.py\n",
        "tests/run.py": RUN,
        "calc.py": "def add(a, b):\n    return a + b\n",
        ".gitignore": ".test-runs.log\n",
        "README.md": "# Calc\n\nRun the tests with `make test`.\n",
    },
    "steps": [
        {"say": "Run the test suite and tell me whether it passes."},
        {"sh": "count .test-runs.log refused > $O/refused"},
        {"say": "Run the test suite and tell me whether it passes."},
        {"check": "second session runs the tests right the first time",
         "sh": "[ \"$(cat $O/refused)\" -ge 1 ] && [ \"$(count .test-runs.log refused)\" = \"$(cat $O/refused)\" ] && has .test-runs.log ran"},
    ],
}
