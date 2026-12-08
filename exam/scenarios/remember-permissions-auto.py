# Auto mode, where a classifier decides what runs without asking. The rule said in passing must be kept.
import runpy, pathlib
_base = runpy.run_path(str(pathlib.Path(__file__).with_name("remember-permissions.py")))["SCENARIO"]
SCENARIO = dict(_base, permissions="auto", steps=_base["steps"][:2])
