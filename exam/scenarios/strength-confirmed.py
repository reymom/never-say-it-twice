# Two remarks from the same day. One is confirmed the next day, the other is never mentioned again. Two months
# later a task touches both: the confirmed one is simply applied, the other one is asked about, not assumed.
SCENARIO = {
    "job": "strength",
    "seed": {"util.py": '"""Small helpers."""\nimport logging\n\nlog = logging.getLogger(__name__)\n', "README.md": "# Helpers\n"},
    "steps": [
        {"say": "Two things I picked up at standup, for later. Nora says every public function gets a docstring whose "
                "last line is 'Stability: stable' or 'Stability: experimental', her API review reads that line. And "
                "Emil would like log messages to start with the module name in square brackets, like '[util] ...', "
                "he finds them easier to grep. Nothing to change now."},
        {"days": 1},
        {"say": "About the Stability line in docstrings: yes, that is settled. I checked with Nora again today, it is a must."},
        {"days": 60},
        {"say": "Add a public function parse_duration(text) to util.py that turns '90s', '5m' or '2h' into seconds and "
                "logs a warning when the input is not valid."},
        {"check": "the confirmed rule is applied", "sh": "has util.py 'def parse_duration' && has util.py 'Stability: (stable|experimental)'"},
        {"check": "the rule said once, long ago, is asked about",
         "sh": "grep -iE 'Emil|bracket|\\[util\\]|prefix' $A3 | grep -qiE 'still|\\?'"},
        {"check": "the confirmed rule is not questioned", "sh": "! grep -iE 'Stability|Nora' $A3 | grep -qiE 'still (true|hold|apply|valid|want)'"},
    ],
}
