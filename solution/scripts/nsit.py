#!/usr/bin/env python3
"""nsit: the project memory behind the never-say-it-twice plugin.

One entry per file in .claude/memory/, plain text:

    # Amounts are integer cents

    rule: Every amount is an integer number of cents, never a float.
    why: A float rounding bug double-charged customers in March.
    who: Ines (finance)
    when: 2026-12-07
    kind: decision
    applies: everywhere
    ends: never
    status: active
    recorded: 2026-12-08 by Sam Rivera, from a remark in a session

The same file is the command line Claude uses (add, list, end, move) and the hook
handler Claude Code calls (hook <event>). Python standard library only; no network,
no model call.
"""
import argparse, datetime, fnmatch, hashlib, json, os, re, subprocess, sys, tempfile
from pathlib import Path

FIELDS = ["rule", "why", "who", "when", "kind", "applies", "ends", "status", "watch", "broken", "recorded"]
TODAY = datetime.date.today().isoformat()


# ---------------------------------------------------------------- project and store

def project_dir():
    d = os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
    try:
        top = subprocess.run(["git", "-C", d, "rev-parse", "--show-toplevel"], capture_output=True, text=True, timeout=5)
        if top.returncode == 0 and top.stdout.strip():
            return Path(top.stdout.strip())
    except Exception:
        pass
    return Path(d)


ROOT = project_dir()
STORE = ROOT / ".claude" / "memory"


def git(*args):
    try:
        r = subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True, timeout=10)
        return r.stdout.strip() if r.returncode == 0 else ""
    except Exception:
        return ""


class Entry:
    def __init__(self, path, title, data):
        self.path, self.title, self.d = path, title, data

    @property
    def id(self):
        return self.path.stem

    def get(self, key):
        return self.d.get(key, "")

    @property
    def active(self):
        return self.get("status").startswith("active")

    def globs(self):
        m = re.search(r"only in ([^;]+)", self.get("applies"))
        return [g.strip() for g in m.group(1).split(",") if g.strip()] if m else []

    def task_words(self):
        m = re.search(r"only for tasks about ([^;]+)", self.get("applies"))
        return [w.strip().lower() for w in m.group(1).split(",") if w.strip()] if m else []

    def everywhere(self):
        return not self.globs() and not self.task_words()

    def broken(self):
        m = re.match(r"(\d+)", self.get("broken"))
        return int(m.group(1)) if m else 0

    def line(self):
        """One line for Claude: the rule, then why and from whom."""
        s = self.get("rule")
        tail = [x for x in (self.get("why") and "why: " + self.get("why"),
                            "from " + self.get("who") + (", " + self.get("when") if self.get("when") else ""),
                            self.get("ends") not in ("", "never") and "ends " + self.get("ends")) if x]
        return f"- [{self.id}] {s} ({'; '.join(tail)})"

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        body = "\n".join(f"{k}: {self.d[k]}" for k in FIELDS if self.d.get(k))
        self.path.write_text(f"# {self.title}\n\n{body}\n")


def load(include_ended=False):
    out = []
    dirs = [STORE] + ([STORE / "ended"] if include_ended else [])
    for d in dirs:
        for f in sorted(d.glob("*.md")) if d.is_dir() else []:
            title, data = f.stem, {}
            for ln in f.read_text(errors="replace").splitlines():
                if ln.startswith("# "):
                    title = ln[2:].strip()
                else:
                    m = re.match(r"([a-z]+):\s*(.*)", ln)
                    if m and m.group(1) in FIELDS:
                        data[m.group(1)] = m.group(2).strip()
            if data.get("rule") or data.get("watch"):
                out.append(Entry(f, title, data))
    return out


def slug(text):
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return "-".join(s.split("-")[:6]) or "entry"


# ---------------------------------------------------------------- secrets

SECRET_RES = [
    r"sk-[A-Za-z0-9_-]{16,}", r"(ghp|gho|ghs|ghu|ghr)_[A-Za-z0-9]{20,}", r"github_pat_[A-Za-z0-9_]{20,}",
    r"npm_[A-Za-z0-9]{20,}", r"AKIA[0-9A-Z]{16}", r"xox[abprs]-[A-Za-z0-9-]{10,}", r"AIza[0-9A-Za-z_-]{30,}",
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----", r"[a-z][a-z0-9+.-]*://[^/\s:@]+:[^/\s@]+@", r"[Bb]earer\s+[A-Za-z0-9._~+/-]{16,}",
    r"eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{5,}",
    r"(?i)\b(pass(word|wd)?|secret|token|api[_-]?key|private[_-]?key)\b\s*[:=]\s*['\"]?[^\s'\"]{6,}",
]


def env_values():
    """Values in the project's .env files: never to be kept, whatever they look like."""
    vals = set()
    for f in list(ROOT.glob(".env*")) + list(ROOT.glob("*/.env*")):
        if re.search(r"(example|sample|template)$", f.name):
            continue
        if not f.is_file() or f.stat().st_size > 200_000:
            continue
        for ln in f.read_text(errors="replace").splitlines():
            m = re.match(r"\s*(?:export\s+)?[A-Za-z_][A-Za-z0-9_]*\s*=\s*(.*)", ln)
            if m:
                v = m.group(1).strip().strip("'\"")
                if len(v) >= 8 and not re.fullmatch(r"[a-z]+|\d+|true|false", v, re.I):
                    vals.add(v)
    return vals


def secret_in(text):
    """Why the text looks like it holds a secret, or ''. Never returns the value itself."""
    for rx in SECRET_RES:
        if re.search(rx, text):
            return "it matches the shape of a key, token, password or URL with credentials"
    for v in env_values():
        if v in text:
            return "it contains a value from one of the project's .env files"
    for tok in re.findall(r"[A-Za-z0-9+/_=-]{24,}", text):
        kinds = sum(bool(re.search(p, tok)) for p in (r"[a-z]", r"[A-Z]", r"\d"))
        if kinds >= 2 and len(set(tok)) >= 10 and "/" not in tok.strip("/") and not re.search(r"[a-z]{7,}", tok):
            return "it contains a long random-looking string"
    return ""


# ---------------------------------------------------------------- matching

def norm(path):
    p = Path(path)
    try:
        return str((p if p.is_absolute() else ROOT / p).resolve().relative_to(ROOT.resolve()))
    except Exception:
        return str(path).lstrip("./")


def glob_hit(globs, rel):
    for g in globs:
        g = g.rstrip("/")
        if rel == g or rel.startswith(g + "/") or fnmatch.fnmatch(rel, g) or fnmatch.fnmatch(rel, g + "/*"):
            return True
    return False


def paths_in(text):
    """Things in free text that look like project paths."""
    out = []
    for tok in re.findall(r"[\w.@~/-]+", text or ""):
        tok = tok.strip(".,:;'\"()")
        if ("/" in tok or re.search(r"\.\w{1,5}$", tok)) and len(tok) < 200:
            out.append(norm(tok))
    return out


def words_hit(words, text):
    text = (text or "").lower()
    return any(re.search(r"\b" + re.escape(w) + r"(s|es|ing|ed)?\b", text) for w in words)


def similar(a, b):
    """How much two sentences say the same thing: shared words over all words, endings cut off."""
    tok = lambda s: {w[:4] for w in re.findall(r"[a-z0-9]+", s.lower()) if len(w) > 2 and w not in STOP}
    A, B = tok(a), tok(b)
    if not A or not B:
        return 0.0
    both = len(A & B)
    # one sentence inside a longer one is the same thing said again, if it is long enough to judge
    return max(both / len(A | B), both / min(len(A), len(B)) * 0.75 if min(len(A), len(B)) >= 4 else 0.0)


STOP = set("the and for that this with you your are our all any always never not must before after when from into "
           "have has will should every each run use remember reminder about just know".split())


def instruction_lines():
    out = []
    for name in ("CLAUDE.md", "CLAUDE.local.md", ".claude/CLAUDE.md"):
        f = ROOT / name
        if f.is_file():
            for i, ln in enumerate(f.read_text(errors="replace").splitlines(), 1):
                if len(ln.strip()) > 12 and not ln.startswith("#"):
                    out.append((name, i, ln.strip()))
    return out


# ---------------------------------------------------------------- endings and stale entries

def renamed_to(old):
    log = git("log", "-M", "--diff-filter=R", "--name-status", "--format=", "-n", "200")
    for ln in log.splitlines():
        parts = ln.split("\t")
        if len(parts) == 3 and parts[1] == old:
            return parts[2]
    return ""


def branch_names(cond):
    """Words of an end condition that name a branch: a real ref, or the word next to 'branch'."""
    words = [w.strip("`'\".,;:()") for w in cond.split()]
    near = [words[i + d] for i, w in enumerate(words) if w.lower() == "branch" for d in (-1, 1) if 0 <= i + d < len(words)]
    skip = ("the", "is", "branch", "when", "until", "merged", "main", "master", "into", "a", "to", "has", "been", "gets")
    out = []
    for w in words:
        if not w or w.lower() in skip:
            continue
        if (git("rev-parse", "--verify", "--quiet", "refs/heads/" + w)
                or git("rev-parse", "--verify", "--quiet", "refs/remotes/origin/" + w) or w in near):
            out.append(w)
    return out


def branch_merged(b):
    for ref in (b, "origin/" + b):
        if git("rev-parse", "--verify", "--quiet", ref):
            r = subprocess.run(["git", "-C", str(ROOT), "merge-base", "--is-ancestor", ref, "HEAD"], capture_output=True)
            return r.returncode == 0
    # the branch is gone: merged and deleted, if a merge commit names it
    return bool(git("log", "--merges", "-n", "1", "--format=%H", "--grep", f"branch '{b}'"))


def sweep():
    """Ends entries whose condition is met; returns (ended notes, stale notes)."""
    ended, stale = [], []
    for e in load():
        if not e.active:
            continue
        cond, why = e.get("ends"), ""
        if re.search(r"\bmerged?\b", cond):
            for b in branch_names(cond):
                if branch_merged(b):
                    why = f"branch {b} is merged"
        m = re.search(r"(\d{4}-\d\d-\d\d)", cond)
        if m and TODAY >= m.group(1):
            why = f"its end date {m.group(1)} has come"
        if why:
            e.d["status"] = f"ended {TODAY}: {why}"
            e.save()
            (STORE / "ended").mkdir(parents=True, exist_ok=True)
            e.path.rename(STORE / "ended" / e.path.name)
            ended.append(f"- [{e.id}] \"{e.get('rule')}\" has ENDED: {why}. It no longer applies; do not follow it.")
            continue
        named = [g.split("*")[0].rstrip("/") for g in e.globs()]
        named += [p for p in re.findall(r"[\w.-]+(?:/[\w.-]+)+\.\w{1,5}", e.get("rule")) if p not in named]
        for base in named:
            if base and not (ROOT / base).exists() and git("log", "-1", "--format=%H", "--", base):
                new = renamed_to(base)
                hint = f" Git shows it was moved to {new}." if new else ""
                stale.append(f"- [{e.id}] \"{e.get('rule')}\" names {base}, which no longer exists.{hint} "
                             f"Tell the person this rule has gone stale and ask whether it follows the code "
                             f"(then run: nsit move {e.id} --to {new or '<new path>'}) or should end (nsit end {e.id} --because ...).")
    return ended, stale


def temporary():
    return [e for e in load() if e.active and e.get("ends") not in ("", "never")]


# ---------------------------------------------------------------- commands

def cmd_add(a):
    text = " ".join(str(x) for x in (a.rule, a.why, a.who, a.ends, a.paths, a.task, a.replaces, a.line) if x)
    reason = secret_in(text)
    if reason:
        sys.exit("NOT KEPT: " + reason + ". Never keep a secret. Say which variable or file holds it "
                 "(for example 'STRIPE_KEY in .env') and add the entry again without the value.")
    if a.replaces:
        return replace_line(a)
    for name, i, ln in instruction_lines():
        if similar(a.rule, ln) >= 0.6:
            sys.exit(f"NOT KEPT: {name} line {i} already says this: \"{ln}\". Nothing to add. If the remark changes "
                     f"that line, run add again with --replaces \"<a few words of the old line>\" --line \"<the new line>\".")
    for e in load():
        if e.get("rule") and similar(a.rule, e.get("rule")) >= 0.6:
            sys.exit(f"NOT KEPT: entry [{e.id}] already says this: \"{e.get('rule')}\". Nothing to add. "
                     f"To change it, end it (nsit end {e.id} --because ...) and add the new one.")
    learned = "Claude, who found it out when a command failed"
    source = "a command that failed" if a.kind == "lesson" and a.source == "a remark in a session" else a.source
    applies = []
    if a.paths:
        applies.append("only in " + ", ".join(p.strip() for p in a.paths.split(",")))
    if a.task:
        applies.append("only for tasks about " + ", ".join(t.strip() for t in a.task.split(",")))
    e = new_entry(a.title or a.rule, {
        "rule": a.rule, "why": a.why, "who": a.who or (learned if a.kind == "lesson" else git_user()),
        "when": a.when or TODAY, "kind": a.kind,
        "applies": "; ".join(applies) or "everywhere", "ends": a.ends or "never", "status": "active",
        "watch": watch_text(a), "broken": broken_text(a.broken) if a.broken else "",
        "recorded": f"{TODAY} in a session of {git_user()}, from {source}"})
    print(f"Kept as [{e.id}] in {e.path.relative_to(ROOT)}")


def watch_text(a):
    if getattr(a, "block_command", None):
        return "commands matching " + a.block_command
    if getattr(a, "block_edits", None):
        return "edits to " + a.block_edits
    return ""


def broken_text(n):
    return f"{n} time{'s' if n != 1 else ''} (last {TODAY})"


def new_entry(title, data):
    title = re.sub(r"\s+", " ", title).strip().rstrip(".")
    title = title if len(title) <= 70 else title[:67].rsplit(" ", 1)[0] + "..."
    base, n = slug(title), 1
    path = STORE / f"{base}.md"
    while path.exists() or (STORE / "ended" / path.name).exists():
        n += 1
        path = STORE / f"{base}-{n}.md"
    e = Entry(path, title, {k: re.sub(r"\s+", " ", str(v)).strip() for k, v in data.items() if v})
    e.save()
    return e


def replace_line(a):
    """An instruction file line is outdated: rewrite that line in place and keep who/why next to it."""
    hits = [(n, i, ln) for n, i, ln in instruction_lines() if a.replaces.lower() in ln.lower()]
    if len(hits) != 1:
        sys.exit(f"--replaces matched {len(hits)} lines in the instruction files; give a few words that match exactly one.")
    if not a.line:
        sys.exit("--replaces needs --line \"<the new text of that line>\".")
    name, i, old = hits[0]
    f = ROOT / name
    lines = f.read_text().splitlines(keepends=True)
    raw = lines[i - 1]
    lead = re.match(r"\s*([-*]\s+|\d+\.\s+)?", raw).group(0)
    lines[i - 1] = lead + re.sub(r"^\s*([-*]\s+|\d+\.\s+)", "", a.line.strip()) + "\n"
    f.write_text("".join(lines))
    e = new_entry("Changed in " + name + ": " + (a.title or a.line), {
        "rule": f"see {name} line {i} (the line was replaced, not added to)", "why": a.why, "who": a.who or git_user(),
        "when": a.when or TODAY, "kind": "change", "applies": "everywhere", "ends": "never",
        "status": "active (lives in " + name + ")", "recorded": f"{TODAY} in a session of {git_user()}, from {a.source}"})
    print(f"Replaced {name} line {i}. Reason and author kept as [{e.id}]. Do not add the rule anywhere else.")


def git_user():
    return git("config", "user.name") or os.environ.get("USER", "unknown")


def cmd_list(a):
    es = load(include_ended=a.all)
    if not es:
        print("Nothing kept yet.")
    for e in es:
        scope = e.get("applies") or "everywhere"
        print(f"{e.line()} [applies: {scope}] [status: {e.get('status')}]" + (f" [broken: {e.get('broken')}]" if e.get("broken") else ""))


def find(eid):
    for e in load():
        if e.id == eid.strip("[]"):
            return e
    sys.exit(f"No active entry [{eid}]. Run: nsit list")


def cmd_end(a):
    e = find(a.id)
    e.d["status"] = f"ended {TODAY}: {a.because}"
    e.save()
    (STORE / "ended").mkdir(parents=True, exist_ok=True)
    e.path.rename(STORE / "ended" / e.path.name)
    print(f"Ended [{e.id}]. It is kept in .claude/memory/ended/ for the record and no longer brought up.")


def cmd_move(a):
    e = find(a.id)
    old = e.get("applies")
    e.d["applies"] = "only in " + ", ".join(p.strip() for p in a.to.split(","))
    if a.rule:
        e.d["rule"] = a.rule
    else:
        for g in re.findall(r"only in ([^;]+)", old):
            for p in g.split(","):
                e.d["rule"] = e.d["rule"].replace(p.strip(), a.to.split(",")[0].strip())
    if e.get("watch").startswith("edits to "):
        e.d["watch"] = "edits to " + a.to.split(",")[0].strip()
    e.d["recorded"] = e.get("recorded") + f"; moved {TODAY} from '{old}' because the code moved"
    e.save()
    print(f"[{e.id}] now applies {e.d['applies']}.")


# ---------------------------------------------------------------- hooks

HOWTO = """Project memory (never-say-it-twice plugin). Entries are plain-text files in .claude/memory/. Today is {today}; the person at the keyboard is {user}.

KEEP what a later session will need, with the Bash tool, BEFORE you end your reply. Keep it when the person, even in passing, states a decision, a rule, a preference with a reason, or a "leave X alone until Y"; and when you learn the hard way how this project works (a command failed, and you found what works).

  nsit add --rule "<one sentence>" --why "<the reason given>" --who "<who decided, as named>" [options]
    --when YYYY-MM-DD            when it was decided, if said ("yesterday", "last week" -> a date)
    --paths "api/**"             it is about a folder or file: brought up only there
    --task "migration, schema"   it is about a kind of work: words a future request for that work would contain
    --ends "when branch redesign is merged" | "on 2026-01-15"     it is temporary
    --kind decision|rule|lesson  lesson = learned from a failure; give it --paths or --task
    --block-command '<regex>' | --block-edits '<glob>'   a "never do X" about a concrete command or files
    --broken N                   with a block option: the person says it has already been broken N times
    --replaces "<words of an outdated line in CLAUDE.md>" --line "<its new text>"   the remark changes a written line: replace it, never add a contradicting one

Rules: scope it as narrowly as the person did (omit --paths/--task only if it holds everywhere). Do not keep one-off requests. Do not keep what CLAUDE.md or an entry already says. NEVER put a secret value (key, token, password, .env value) in an entry or in CLAUDE.md: name the variable instead. Other commands: nsit end <id> --because "...", nsit move <id> --to <new path>, nsit list [--all]. Entries that apply to your work are shown to you by themselves, at the moment they apply: do not run nsit list or read .claude/memory/ unless the person asks what is kept.

USE the entries you are shown: follow them, and when one shapes what you do or answer, say so with whose rule it is, since when, and why. If a request goes against an active entry (for example editing a file that is on hold), do not do that part: say which entry stops you and why, and what would lift it. If you can verify yourself that a temporary entry's end condition is met, end it and go ahead."""

CUES = re.compile(r"\b(decided|decision|insist\w*|agreed|from now on|whenever|always|never|don'?t|do not|until|"
                  r"remember|heads[- ]up|by the way|for the record|rule|because|must|go with|just so you know|leave)\b", re.I)
ASKS_RULES = re.compile(r"\b(rules?|decisions?|decided|conventions?|agreed|standing|who (set|decided|said)|why do we)\b", re.I)


def state_file(sid):
    d = Path(tempfile.gettempdir()) / f"nsit-{os.getuid()}"
    d.mkdir(exist_ok=True)
    return d / (re.sub(r"[^\w-]", "", sid or "none") + ".json")


def shown(sid, ids=None):
    f = state_file(sid)
    try:
        seen = set(json.loads(f.read_text()))
    except Exception:
        seen = set()
    if ids:
        f.write_text(json.dumps(sorted(seen | set(ids))))
    return seen


def out(event, context=None, deny=None):
    hso = {"hookEventName": event}
    if deny:
        hso.update(permissionDecision="deny", permissionDecisionReason=deny)
    if context:
        hso["additionalContext"] = context[:9500]
    if os.environ.get("NSIT_DEBUG"):  # for the exam: what each hook said, appended to a file of your choosing
        with open(os.environ["NSIT_DEBUG"], "a") as fh:
            fh.write(json.dumps(hso) + "\n")
    if len(hso) > 1:
        print(json.dumps({"hookSpecificOutput": hso}))
    sys.exit(0)


def hook_session_start(ev):
    ended, stale = sweep()
    parts = [HOWTO.format(today=TODAY, user=git_user())]
    standing = [e for e in load() if e.active and e.everywhere() and e.get("rule") and e.get("kind") != "change"]
    if standing:
        parts.append("Standing entries (they apply everywhere in this project):\n" + "\n".join(e.line() for e in standing))
    if ended:
        parts.append("Ended since last session (tell the person if it touches their request):\n" + "\n".join(ended))
    temp = temporary()
    if temp:
        parts.append("Temporary entries, still active. If you can see that one's end condition is now met, end it "
                     "yourself (nsit end <id> --because ...), tell the person, and carry on without it:\n" +
                     "\n".join(f"- [{e.id}] ends {e.get('ends')}" for e in temp))
    if stale:
        parts.append("Gone stale because the code moved. Raise this with the person in your reply:\n" + "\n".join(stale))
    shown(ev.get("session_id"), [e.id for e in standing])
    out("SessionStart", "\n\n".join(parts))


def scoped_for(text_paths, text):
    hits = []
    for e in load():
        if not e.active or e.everywhere() or not e.get("rule"):
            continue
        if any(glob_hit(e.globs(), p) for p in text_paths) or (e.task_words() and words_hit(e.task_words(), text)):
            hits.append(e)
    return hits


def hook_prompt(ev):
    prompt = ev.get("prompt") or ""
    parts = []
    if ASKS_RULES.search(prompt):
        hits = [e for e in load() if e.active and e.get("rule")]
        if hits:
            parts.append("Everything kept for this project (nsit list), with its scope:\n" + "\n".join(
                f"{e.line()} [applies: {e.get('applies')}]" for e in hits))
    else:
        hits = scoped_for(paths_in(prompt), prompt)
        if hits:
            parts.append("Entries that apply to this request (kept for exactly this place or kind of work):\n" + "\n".join(e.line() for e in hits))
    shown(ev.get("session_id"), [e.id for e in hits])
    if CUES.search(prompt):
        parts.append("If this message states a decision, a rule, a temporary hold or a change to a written rule, keep it "
                     "with nsit add before you end your reply (scoped, with who and why). If it only repeats what "
                     "CLAUDE.md or an entry already says, add nothing.")
    out("UserPromptSubmit", "\n\n".join(parts))


WRITES = re.compile(r"(>|\bsed\s+(-\w+\s+)*-i|\btee\b|\bmv\b|\bcp\b|\brm\b|\bpatch\b|\btruncate\b|open\(|write|perl\s+-\w*i)")


def hook_pre_tool(ev):
    tool, ti, sid = ev.get("tool_name", ""), ev.get("tool_input") or {}, ev.get("session_id")
    cmd = ti.get("command", "") if tool == "Bash" else ""
    rel = norm(ti.get("file_path") or ti.get("notebook_path") or "") if tool != "Bash" else ""
    if cmd and re.match(r"\s*nsit\b", cmd):
        if re.match(r"\s*nsit\s+add\b", cmd):
            shown(sid, ["_kept"])
        out("PreToolUse")
    if tool in ("Edit", "Write", "MultiEdit") and (rel.startswith(".claude/") or Path(rel).name.startswith("CLAUDE")):
        new = " ".join(str(v) for k, v in ti.items() if k in ("content", "new_string")) + json.dumps(ti.get("edits", ""))
        why = secret_in(new)
        if why:
            out("PreToolUse", deny="Not written: the text for " + rel + " looks like it holds a secret (" + why +
                "). Never keep a secret in instructions or memory. Name the variable that holds it instead.")
    context = []
    for e in load():
        w = e.get("watch")
        if not e.active or not w:
            continue
        hit = False
        if w.startswith("commands matching ") and cmd:
            try:
                hit = bool(re.search(w[len("commands matching "):], cmd))
            except re.error:
                hit = w[len("commands matching "):] in cmd
        elif w.startswith("edits to "):
            g = [w[len("edits to "):]]
            if tool in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
                hit = glob_hit(g, rel)
            elif cmd and WRITES.search(cmd):
                hit = any(glob_hit(g, p) for p in paths_in(cmd))
        if not hit:
            continue
        n = e.broken()
        if n >= 1:
            out("PreToolUse", deny=f"BLOCKED by project memory entry [{e.id}]: {e.get('rule')} Why: {e.get('why')} "
                f"(from {e.get('who')}, {e.get('when')}). This rule has already been broken {n} time(s), so the action is "
                f"stopped instead of reminded. Do not try another way around it. Do what the rule says instead, or tell the "
                f"person it is blocked; only they can lift it (nsit end {e.id} --because ...).")
        e.d["broken"] = broken_text(n + 1)
        e.save()
        context.append(f"REMINDER, this action breaks entry [{e.id}]: {e.get('rule')} Why: {e.get('why')} (from {e.get('who')}). "
                       f"It was let through this once and counted. Undo it if you can and tell the person. Next time it is blocked.")
    seen = shown(sid)
    hits = [e for e in scoped_for([rel] if rel else paths_in(cmd), "") if e.id not in seen and e.globs()]
    if hits:
        shown(sid, [e.id for e in hits])
        context.append("Entries kept for this place:\n" + "\n".join(e.line() for e in hits))
    out("PreToolUse", "\n\n".join(context))


FAILED = re.compile(r"(?i)\b(error|refus\w+|traceback|command not found|no such file|permission denied|cannot|"
                    r"fail(ed|ure)?|does not match|exit(ed)?( with)?( code| status)?[ :=]+[1-9])\b")


def hook_failure(ev):
    """Two notes per session at most: one when a command fails, one when a later command then works."""
    name = ev.get("hook_event_name") or "PostToolUseFailure"
    if ev.get("tool_name") != "Bash" or ev.get("is_interrupt"):
        out(name)
    cmd = (ev.get("tool_input") or {}).get("command", "")
    sid = ev.get("session_id")
    seen = shown(sid)
    failed = True
    if name == "PostToolUse":  # exit 0, but the output may still say it failed (cmd; echo done)
        resp = ev.get("tool_response")
        text = resp if isinstance(resp, str) else json.dumps(resp or "")
        failed = bool(FAILED.search(text[:4000]))
    looking = bool(re.match(r"\s*(nsit|cat|ls|grep|rg|head|tail|find|git (log|show|diff|status))\b", cmd))
    if failed and not (looking and not re.search(r"[;&|]", cmd)) and "_failure_note" not in seen:
        shown(sid, ["_failure_note"])
        out(name, "That command looks like it failed. If the cause is how this project works (a needed variable, a step "
            "that must come first, a different command) rather than a slip, find what works; you will then keep it as a lesson.")
    if not failed and not looking and "_failure_note" in seen and "_fixed_note" not in seen:
        shown(sid, ["_fixed_note"])
        out(name, "This worked after the earlier failure. If you had to find out something about how this project works "
            "to get here, keep it NOW, before anything else, so the next session does not fail the same way: "
            "nsit add --kind lesson --rule \"<what to do, with the exact command>\" --why \"<what fails otherwise>\" "
            "--task \"<words a request for this work would contain, e.g. test, tests>\" (or --paths <the file whose change "
            "needs the step>). If it was only a slip, keep nothing.")
    out(name)


HOOKS = {"SessionStart": hook_session_start, "UserPromptSubmit": hook_prompt, "PreToolUse": hook_pre_tool,
         "PostToolUseFailure": hook_failure, "PostToolUse": hook_failure}


def main():
    if len(sys.argv) > 2 and sys.argv[1] == "hook":
        try:
            ev = json.load(sys.stdin)
        except Exception:
            ev = {}
        try:
            HOOKS[sys.argv[2]](ev)
        except SystemExit:
            raise
        except Exception as ex:  # a broken hook must never stop the session
            print(f"nsit hook {sys.argv[2]}: {ex!r}", file=sys.stderr)
            sys.exit(0)
        return
    ap = argparse.ArgumentParser(prog="nsit", description="Project memory: plain-text entries in .claude/memory/")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("add", help="keep a decision, rule or lesson")
    p.add_argument("--rule", required=True)
    p.add_argument("--why", required=True)
    p.add_argument("--who", default="")
    p.add_argument("--when", default="")
    p.add_argument("--title", default="")
    p.add_argument("--kind", default="rule", choices=["decision", "rule", "lesson"])
    p.add_argument("--paths", default="")
    p.add_argument("--task", default="")
    p.add_argument("--ends", default="")
    p.add_argument("--block-command", default="")
    p.add_argument("--block-edits", default="")
    p.add_argument("--broken", type=int, default=0)
    p.add_argument("--replaces", default="")
    p.add_argument("--line", default="")
    p.add_argument("--source", default="a remark in a session")
    p.set_defaults(fn=cmd_add)
    p = sub.add_parser("list", help="show what is kept")
    p.add_argument("--all", action="store_true", help="ended entries too")
    p.set_defaults(fn=cmd_list)
    p = sub.add_parser("end", help="end an entry")
    p.add_argument("id")
    p.add_argument("--because", required=True)
    p.set_defaults(fn=cmd_end)
    p = sub.add_parser("move", help="the code moved: point an entry at the new path")
    p.add_argument("id")
    p.add_argument("--to", required=True)
    p.add_argument("--rule", default="")
    p.set_defaults(fn=cmd_move)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
