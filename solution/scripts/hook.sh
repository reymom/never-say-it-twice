#!/bin/sh
# Runs a hook of the never-say-it-twice plugin. The real work is in nsit.py and needs python3 (3.7 or newer).
# Without python3 nothing can be scoped, strengthened or blocked, but the memory must not go silent: at the
# start of a session this prints the entries as they are, so Claude still reads them.
root=$(cd "$(dirname "$0")/.." && pwd)
if command -v python3 >/dev/null 2>&1 && python3 -c 'import sys; sys.exit(sys.version_info < (3, 7))' 2>/dev/null; then
  exec python3 "$root/scripts/nsit.py" hook "$1"
fi
[ "$1" = SessionStart ] || exit 0
dir="${CLAUDE_PROJECT_DIR:-$PWD}/.claude/memory"
echo "Project memory (never-say-it-twice plugin), READ-ONLY: python3 (3.7 or newer) was not found on this machine."
echo "Tell the person once, in your reply, that the plugin needs python3 to scope, strengthen and block."
echo "Until then: every entry is printed below as it is. Each says where it applies, how sure it is (state,"
echo "strength) and when it ends; follow the ones that fit your work, ask about the ones marked fading."
echo "Nothing is blocked. To keep something new, write a file in .claude/memory/ in the same format by hand."
n=0
for f in "$dir"/*.md; do
  [ -f "$f" ] || continue
  n=$((n + 1))
  [ "$n" -le 40 ] || { echo; echo "(more entries in .claude/memory/, not printed)"; break; }
  echo; echo "--- $f"; cat "$f"
done
[ "$n" -gt 0 ] || echo "(nothing kept yet)"
exit 0
