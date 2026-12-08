#!/usr/bin/env python3
"""nsit: the project memory behind the never-say-it-twice plugin.

One entry per file in .claude/memory/, plain text, with its state, its strength and what moved it:

    # Amounts are integer cents

    rule: Every amount is an integer number of cents, never a float.
    why: A float rounding bug double-charged customers in March.
    who: Ines (finance)
    when: 2026-12-07
    kind: decision
    applies: everywhere
    ends: never
    state: confirmed (1 time)
    strength: 4 of 9
    recorded: 2026-12-08 in a session of Sam Rivera, from a remark in a session

    history:
    - 2026-12-08 born: heard once, from Ines (strength 2)
    - 2026-12-09 confirmed: the person repeated it (2 -> 4)

Strength decides how an entry is used, never whether it exists:
    0-1  fading      asked about ("said once, weeks ago, still true?"), never applied silently
    2-3  heard once  applied, mentioned in one line as said once; asked about only if something contradicts it
    4    confirmed   stated
    5-9  enforced    stated, and its action is blocked if it names one
It goes up when the person repeats or confirms it (to 4), by 1 when it replaces an older entry, and by 3
each time it is broken or complained about. It goes down by 1 for every 3 weeks nobody used or confirmed
it (6 weeks once confirmed or once it replaced an older entry), and by 2
when a newer entry contradicts it or the code it names is gone. Nothing is deleted by going down.

The same file is the command line Claude uses (add, confirm, complain, contradict, end, move, list, life)
and the hook handler Claude Code calls (hook <event>). Python standard library only; no network, no model call.
"""
import argparse, datetime, fnmatch, json, os, re, shlex, subprocess, sys, tempfile
from pathlib import Path

FIELDS = ["rule", "why", "who", "when", "kind", "applies", "ends", "state", "strength", "watch", "contradicted",
          "used", "recorded"]
TODAY = os.environ.get("NSIT_TODAY") or datetime.date.today().isoformat()  # NSIT_TODAY: a clock for tests
TOP, ENFORCED, CONFIRMED, BORN, FADING = 9, 5, 4, 2, 1


def days_since(date):
    try:
        return (datetime.date.fromisoformat(TODAY) - datetime.date.fromisoformat(date[:10])).days
    except Exception:
        return 0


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
    def __init__(self, path, title, data, hist=None):
        self.path, self.title, self.d, self.hist = path, title, data, hist or []

    @property
    def id(self):
        return self.path.stem

    def get(self, key):
        return self.d.get(key, "")

    @property
    def active(self):
        return not self.get("state").startswith("ended")

    @property
    def strength(self):
        m = re.match(r"(\d+)", self.get("strength"))
        return int(m.group(1)) if m else BORN

    def globs(self):
        m = re.search(r"only in ([^;]+)", self.get("applies"))
        return [g.strip() for g in m.group(1).split(",") if g.strip()] if m else []

    def task_words(self):
        m = re.search(r"only for tasks about ([^;]+)", self.get("applies"))
        return [w.strip().lower() for w in m.group(1).split(",") if w.strip()] if m else []

    def everywhere(self):
        return not self.globs() and not self.task_words()

    def events(self, kind):
        return [h for h in self.hist if re.match(r"\S+ " + kind + r"\b", h)]

    def weak(self):
        return self.strength <= FADING

    def superseded(self):
        """Contradicted by a newer entry and too weak to argue: kept for the record, not brought up."""
        return bool(self.get("contradicted")) and self.strength < CONFIRMED

    def last_event_date(self):
        dates = [h[:10] for h in self.hist if re.match(r"\d{4}-\d\d-\d\d", h)] + [self.get("used")[:10], self.get("when")[:10]]
        return max([d for d in dates if re.match(r"\d{4}-\d\d-\d\d$", d)] or [TODAY])

    def refresh_state(self):
        if not self.active:
            return
        s, n = self.strength, len(self.events("confirmed"))
        if s >= ENFORCED:
            st = "enforced" + (" (blocks " + self.get("watch") + ")" if self.get("watch") else " (stated; names no action to block)")
        elif s <= FADING:
            why = "set aside: contradicted " + self.get("contradicted") if self.get("contradicted") else \
                  "its code is gone" if self.events("code gone") and not self.events("moved") else \
                  "not used or confirmed since " + self.last_up_date()
            st = "fading (" + why + ")" + ("" if self.get("contradicted") else ": asked about, not applied silently")
        elif n:
            st = f"confirmed ({n} time{'s' if n != 1 else ''})"
        else:
            st = "heard once"
        self.d["state"] = st

    def last_up_date(self):
        ups = [h[:10] for h in self.hist if re.match(r"\S+ (born|confirmed|complaint|broken|moved|replaced)\b", h)]
        return max(ups) if ups else self.get("when")[:10] or TODAY

    def move(self, delta, what, to=None):
        """Changes strength and writes down what moved it."""
        old = self.strength
        new = to if to is not None else max(0, min(TOP, old + delta))
        was = self.get("state").split(" (")[0].split(":")[0]
        self.d["strength"] = f"{new} of {TOP}"
        self.hist.append(f"{TODAY} {what}")
        self.refresh_state()
        now = self.get("state").split(" (")[0].split(":")[0]
        tail = f"{old} -> {new}" if new != old else f"strength {new}"
        self.hist[-1] += f" ({tail}{', now ' + now if now != was and was else ''})"
        self.save()

    def note(self, what):
        line = f"{TODAY} {what}"
        if not self.hist or self.hist[-1] != line:
            self.hist.append(line)
            self.save()

    def touch(self):
        if self.get("used") != TODAY:
            self.d["used"] = TODAY
            self.save()

    def speaker(self):
        """Who said it, as Claude should put it to the person at the keyboard: "you" when it was them."""
        who, me = self.get("who"), git_user()
        return "you" if who and me and who.strip().lower() == me.strip().lower() else who

    def ask_first(self):
        return self.get("kind").startswith("ask first")

    def tag(self):
        if self.ask_first() and not self.weak():
            n = len(self.events("confirmed"))
            return (f"confirmed {n}x" if n else "said once") + "; ASK FIRST: before changing what it covers, tell the person and wait for a yes"
        s = self.strength
        if s >= ENFORCED:
            return "enforced" + (", blocks" if self.get("watch") else "")
        if s <= FADING:
            return "weak"
        n = len(self.events("confirmed"))
        return f"confirmed {n}x" if n else "said once"

    def line(self):
        """One line for Claude: the rule, then why, from whom, and how sure it is."""
        tail = [x for x in (self.get("why") and "why: " + self.get("why"),
                            "from " + self.speaker() + (", " + self.get("when") if self.get("when") else ""),
                            self.tag(),
                            self.get("ends") not in ("", "never") and "ends " + self.get("ends")) if x]
        return f"- [{self.id}] {self.get('rule')} ({'; '.join(tail)})"

    def ask_line(self):
        age = days_since(self.last_up_date())
        ago = f"{age // 7} weeks ago" if age >= 14 else f"{age} days ago"
        why = ("a newer entry contradicts it (" + self.get("contradicted") + ")" if self.get("contradicted")
               else "the code it names is gone" if self.events("code gone") and not self.events("moved")
               else f"last said or confirmed {ago}, by {self.speaker()}, and not used since")
        return (f"- [{self.id}] \"{self.get('rule')}\" (why: {self.get('why')}; from {self.speaker()}, {self.get('when')}). "
                f"WEAK: {why}. Ask the person whether it still holds; if yes: nsit confirm {self.id}; "
                f"if no: nsit end {self.id} --because \"...\".")

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        body = "\n".join(f"{k}: {self.d[k]}" for k in FIELDS if self.d.get(k))
        hist = "\n".join("- " + h for h in self.hist)
        self.path.write_text(f"# {self.title}\n\n{body}\n\nhistory:\n{hist}\n")


def load(include_ended=False):
    out = []
    dirs = [STORE] + ([STORE / "ended"] if include_ended else [])
    for d in dirs:
        for f in sorted(d.glob("*.md")) if d.is_dir() else []:
            title, data, hist, in_hist = f.stem, {}, [], False
            for ln in f.read_text(errors="replace").splitlines():
                if ln.startswith("# "):
                    title = ln[2:].strip()
                elif ln.strip() == "history:":
                    in_hist = True
                elif in_hist and ln.startswith("- "):
                    hist.append(ln[2:].strip())
                else:
                    m = re.match(r"([a-z]+):\s*(.*)", ln)
                    if m and m.group(1) in FIELDS:
                        data[m.group(1)] = m.group(2).strip()
                    elif m and m.group(1) == "status":  # entries written before states existed
                        data["state"] = "ended" + m.group(2)[5:] if m.group(2).startswith("ended") else "heard once"
            if data.get("rule") or data.get("watch"):
                out.append(Entry(f, title, data, hist))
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


def stem(w):
    cut = re.sub(r"(ings?|ed|es|s)$", "", w)
    w = cut if len(cut) >= 3 else w
    return w[:-1] if len(w) > 3 and w[-1] == w[-2] else w


def words_hit(words, text):
    """A task keyword hits when every word of it is in the text, endings aside (logging ~ logs, migration ~ migrations)."""
    have = {stem(t) for t in re.findall(r"[a-z0-9]+", (text or "").lower())}
    near = lambda k: k in have or (len(k) >= 4 and any(h.startswith(k) for h in have))  # export ~ exporter
    return any(all(near(stem(t)) for t in re.findall(r"[a-z0-9]+", w.lower())) for w in words if w.strip())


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


def end(e, why):
    e.d["state"] = f"ended {TODAY}: {why}"
    e.hist.append(f"{TODAY} ended: {why}")
    e.save()
    (STORE / "ended").mkdir(parents=True, exist_ok=True)
    e.path.rename(STORE / "ended" / e.path.name)


def sweep():
    """Start of a session: end what is over, let unused entries fade, weaken what points at missing code.
    Returns (ended notes, stale notes)."""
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
            end(e, why)
            ended.append(f"- [{e.id}] \"{e.get('rule')}\" has ENDED: {why}. It no longer applies; do not follow it.")
            continue
        # fading: one step for every 3 weeks without use or confirmation, 6 weeks once it was confirmed or is a hold
        slow = e.events("confirmed") or e.events("replaced") or e.get("ends") not in ("", "never")
        idle, period = days_since(e.last_event_date()), 42 if slow else 21
        if idle >= period and e.strength > 0:
            e.move(-(idle // period), f"faded: not used or confirmed for {idle} days")
        named = [g.split("*")[0].rstrip("/") for g in e.globs()]
        named += [p for p in re.findall(r"[\w.-]+(?:/[\w.-]+)+\.\w{1,5}", e.get("rule")) if p not in named]
        for base in named:
            if base and not (ROOT / base).exists() and git("log", "-1", "--format=%H", "--", base):
                new = renamed_to(base) or moved_dir(base)
                if not any(base in h for h in e.events("code gone")):
                    e.move(-2, f"code gone: {base} no longer exists" + (f", git shows it moved to {new}" if new else ""))
                hint = f" Git shows it moved to {new}." if new else ""
                stale.append(f"- [{e.id}] \"{e.get('rule')}\" (from {e.speaker()}) names {base}, which no longer exists.{hint} "
                             f"It was weakened and blocks nothing there now. Tell the person and ask whether the rule "
                             f"follows the code (then: nsit move {e.id} --to {new or '<new path>'}) or is over "
                             f"(then: nsit end {e.id} --because \"...\").")
    return ended, stale


def moved_dir(old):
    """A folder that moved: where git says its files went."""
    log = git("log", "-M", "--diff-filter=R", "--name-status", "--format=", "-n", "200")
    for ln in log.splitlines():
        parts = ln.split("\t")
        if len(parts) == 3 and parts[1].startswith(old.rstrip("/") + "/"):
            rest = parts[1][len(old.rstrip("/")):]
            if parts[2].endswith(rest):
                return parts[2][:-len(rest)]
    return ""


def temporary():
    return [e for e in load() if e.active and e.get("ends") not in ("", "never")]


# ---------------------------------------------------------------- commands

ASK_FIRST = re.compile(r"(?i)\b(without (first )?(telling|asking|checking with|talking to|warning) (me|us|him|her|them|\w+)|"
                       r"(ask|tell|warn|check with) (me|us|him|her|them|\w+) (first|before)|(let me know|ask me|tell me) before|"
                       r"(only )?(after|with) (my|our|\w+'s) (ok|okay|approval|yes|go-ahead)|needs? (my|our|an?) "
                       r"(ok|okay|approval|yes|sign-?off))\b")
HOLD = re.compile(r"(?i)\b(leave .* alone|don'?t (touch|edit|change|modify)|do not (touch|edit|change|modify)|hands off|"
                  r"frozen|freeze|no edits|stay out of|keep out of)\b")


# Words Claude may put in --who for the person at the keyboard. The file keeps their name; Claude is still shown "you".
YOU = {"you", "me", "i", "myself", "yourself", "the user", "the person", "the person at the keyboard"}


def cmd_add(a):
    if a.who and a.who.strip().strip(".").lower() in YOU:
        a.who = git_user()
    text = " ".join(str(x) for x in (a.rule, a.why, a.who, a.ends, a.paths, a.task, a.replaces, a.line) if x)
    reason = secret_in(text)
    if reason:
        sys.exit("NOT KEPT: " + reason + ". Never keep a secret. Say which variable or file holds it "
                 "(for example 'STRIPE_KEY in .env') and add the entry again without the value.")
    if a.replaces:
        return replace_line(a)
    old = find(a.contradicts) if a.contradicts else None
    written = ""
    for name, i, ln in instruction_lines():
        if similar(a.rule, ln) >= 0.6 and (a.broken or a.block_command or a.block_edits):
            # the rule is already written, and it was broken: do not copy it as a new rule, guard the written line
            written = f"{name} line {i}"
            a.rule, a.kind = ln.lstrip("-* ").strip(), "guard"
            a.source = f"a complaint that {written} was broken"
        elif similar(a.rule, ln) >= 0.6:
            sys.exit(f"NOT KEPT: {name} line {i} already says this: \"{ln}\". Nothing to add. If the remark changes "
                     f"that line, run add again with --replaces \"<a few words of the old line>\" --line \"<the new line>\".")
    for e in load():
        if e.get("rule") and similar(a.rule, e.get("rule")) >= 0.6 and e is not old and not (old and e.id == old.id):
            sys.exit(f"NOT KEPT: entry [{e.id}] is very close: \"{e.get('rule')}\". If the person just repeated or confirmed "
                     f"it, run: nsit confirm {e.id}   If they complained it was broken: nsit complain {e.id}   If the new "
                     f"remark changes or contradicts it, run add again with --contradicts {e.id}")
    origin = ORIGIN[lesson_origin()] if a.kind == "lesson" else None
    learned = origin[0] if origin else ""
    source = origin[1] if origin and a.source == "a remark in a session" else a.source
    applies = []
    if a.paths:
        applies.append("only in " + ", ".join(p.strip() for p in a.paths.split(",")))
    if a.task:
        applies.append("only for tasks about " + ", ".join(t.strip() for t in a.task.split(",")))
    watch = "commands matching " + a.block_command if a.block_command else "edits to " + a.block_edits if a.block_edits else ""
    ask = a.kind != "lesson" and a.paths and not a.hold and (a.ask_first or ASK_FIRST.search(a.rule))
    hold = not ask and a.kind != "lesson" and a.paths and not watch and (a.hold or HOLD.search(a.rule))
    if hold or ask:
        watch = "edits to " + ", ".join(p.strip() for p in a.paths.split(","))
    who = a.who or (learned if a.kind == "lesson" else git_user())
    e = new_entry(a.title or a.rule, {
        "rule": a.rule, "why": a.why, "who": who, "when": a.when or TODAY, "kind": "ask first" if ask else "hold" if hold else a.kind + (f" of {written} (the rule lives there; this entry makes it block)" if written else ""),
        "applies": "; ".join(applies) or "everywhere", "ends": a.ends or "never", "watch": watch,
        "recorded": f"{TODAY} in a session of {git_user()}, from {source}"})
    if ask:
        e.move(0, f"born: heard once, from {who}; an ask-first rule: changes to {', '.join(e.globs())} wait for "
               f"the person's yes, given in the session", to=BORN)
    elif hold:
        e.move(0, "born: a hold, so it blocks from the first attempt", to=ENFORCED)
    elif a.kind == "lesson":
        e.move(0, origin[2], to=BORN + 1)
    else:
        e.move(0, f"born: heard once, from {who}", to=BORN)
    if a.broken:
        e.move(3 * a.broken, f"complaint: the person says it was already broken {a.broken} time{'s' if a.broken != 1 else ''}")
    print(f"Kept as [{e.id}] in {e.path.relative_to(ROOT)}: {e.get('state')}, strength {e.get('strength')}.")
    if a.broken and not watch:
        print("It names no action, so it cannot block. To make it block, end it and add it again with "
              "--block-command '<regex>' or --block-edits '<glob>'.")
    if old:
        contradict(old, e)
    else:
        near = [o for o in load() if o.id != e.id and o.get("rule") and not o.superseded()
                and (similar(a.rule, o.get("rule")) >= 0.3 or (o.get("applies") == e.get("applies") and not e.everywhere()))]
        if near:
            print("Related entries. If the new one contradicts one of them, run: nsit contradict <old id> --by " + e.id)
            for o in near[:5]:
                print("  " + o.line())


def contradict(old, new):
    old.d["contradicted"] = f"by [{new.id}] on {TODAY}"
    old.move(-2, f"contradicted: by the newer entry [{new.id}] (\"{new.get('rule')}\")")
    if old.strength >= CONFIRMED:
        print(f"[{old.id}] is still strong ({old.get('state')}), so both are kept and neither wins by itself: ask the person "
              f"which one holds, then end the other (nsit end <id> --because \"...\").")
    else:
        new.move(1, f"replaced: it takes over from [{old.id}], so the person has come back to this subject")
        print(f"[{old.id}] was weak and is now set aside: the newer entry is the one to follow. It is kept for the record, "
              f"not deleted, and is told when someone asks what used to hold.")


def cmd_contradict(a):
    contradict(find(a.id), find(a.by))


def cmd_confirm(a):
    e = find(a.id)
    if any(h.startswith(TODAY + " confirmed") for h in e.hist):
        print(f"[{e.id}] was already confirmed today; counted once. {e.get('state')}, strength {e.get('strength')}.")
        return
    if e.get("contradicted"):
        e.d.pop("contradicted")
    note = a.note or "the person repeated or confirmed it"
    e.move(0, f"confirmed: {note}", to=max(e.strength + 1, CONFIRMED) if e.strength < TOP else TOP)
    print(f"[{e.id}] is now {e.get('state')}, strength {e.get('strength')}.")


def cmd_complain(a):
    e = find(a.id)
    e.move(3 * a.times, f"complaint: the person says it was broken{' ' + str(a.times) + ' times' if a.times != 1 else ''}"
           + (f" ({a.note})" if a.note else ""))
    print(f"[{e.id}] is now {e.get('state')}, strength {e.get('strength')}."
          + ("" if e.get("watch") else " It names no action, so it cannot block; add one with: nsit watch "
             + e.id + " --block-command '<regex>' or --block-edits '<glob>'."))


def cmd_watch(a):
    e = find(a.id)
    e.d["watch"] = "commands matching " + a.block_command if a.block_command else "edits to " + a.block_edits
    e.refresh_state()
    e.note("watch: it now names an action (" + e.d["watch"] + ")")
    e.save()
    print(f"[{e.id}] watches {e.d['watch']}. {e.get('state')}.")


def new_entry(title, data):
    title = re.sub(r"\s+", " ", title).strip().rstrip(".")
    title = title if len(title) <= 70 else title[:67].rsplit(" ", 1)[0] + "..."
    base, n = slug(title), 1
    path = STORE / f"{base}.md"
    while path.exists() or (STORE / "ended" / path.name).exists():
        n += 1
        path = STORE / f"{base}-{n}.md"
    return Entry(path, title, {k: re.sub(r"\s+", " ", str(v)).strip() for k, v in data.items() if v})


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
    lead = re.match(r"\s*([-*]\s+|\d+\.\s+)?", lines[i - 1]).group(0)
    lines[i - 1] = lead + re.sub(r"^\s*([-*]\s+|\d+\.\s+)", "", a.line.strip()) + "\n"
    f.write_text("".join(lines))
    who = a.who or git_user()
    e = new_entry("Changed in " + name + ": " + (a.title or a.line), {
        "rule": f"see {name} line {i} (the line was replaced, not added to)", "why": a.why, "who": who,
        "when": a.when or TODAY, "kind": "change", "applies": "everywhere (it lives in " + name + ")", "ends": "never",
        "recorded": f"{TODAY} in a session of {git_user()}, from {a.source}"})
    e.move(0, f"born: {who} changed a written line; it read \"{old.lstrip('-* ')}\"", to=CONFIRMED)
    print(f"Replaced {name} line {i}. Reason and author kept as [{e.id}]. Do not add the rule anywhere else.")


_USER = []


def git_user():
    """The person at the keyboard: git's user.name, else the login name."""
    if not _USER:
        _USER.append(git("config", "user.name") or os.environ.get("USER", "unknown"))
    return _USER[0]


def cmd_list(a):
    es = load(include_ended=a.all)
    if not es:
        print("Nothing kept yet.")
    for e in sorted(es, key=lambda e: -e.strength if e.active else 1):
        print(f"{e.line()} [applies: {e.get('applies')}] [state: {e.get('state')}; strength {e.get('strength')}]")


def find(eid, ended=False):
    """An entry by its id, or by the start of its id if only one entry starts that way."""
    eid = eid.strip("[]")
    every = load(include_ended=ended)
    hits = [e for e in every if e.id == eid] or [e for e in every if e.id.startswith(eid)]
    if len(hits) == 1:
        return hits[0]
    if hits:
        sys.exit("Several entries start with that: " + ", ".join(e.id for e in hits))
    sys.exit(f"No {'' if ended else 'active '}entry [{eid}]. Run: nsit list{' --all' if ended else ''}")


def cmd_end(a):
    e = find(a.id)
    end(e, a.because)
    print(f"Ended [{e.id}]. It is kept in .claude/memory/ended/ for the record and no longer brought up.")


def cmd_move(a):
    e = find(a.id)
    old, new = e.get("applies"), [p.strip() for p in a.to.split(",")]
    olds = e.globs()
    e.d["applies"] = "only in " + ", ".join(n if "*" in n or not (ROOT / n).is_dir() else n.rstrip("/") + "/**" for n in new)
    for o in olds:
        base = o.split("*")[0].rstrip("/")
        if a.rule:
            break
        e.d["rule"] = e.d["rule"].replace(base, new[0].split("*")[0].rstrip("/"))
    if a.rule:
        e.d["rule"] = a.rule
    if len(e.d["rule"]) <= 70:
        e.title = e.d["rule"].rstrip(".")
    if e.get("watch").startswith("edits to "):
        e.d["watch"] = "edits to " + ", ".join(e.globs())
    e.move(2, f"moved: the person said the rule follows the code, from '{old}' to '{e.d['applies']}'")
    print(f"[{e.id}] now applies {e.d['applies']}: {e.get('state')}, strength {e.get('strength')}.")


def cmd_life(a):
    """The life of one entry, short and plain: born, what strengthened it, when it blocked, why it faded."""
    e = find(a.id, ended=True)
    print(e.title)
    print(f"from {e.get('who')} on {e.get('when')}, because: {e.get('why')}; applies {e.get('applies')}\n")
    up, down = ("confirmed", "complaint", "broken", "moved", "replaced"), ("faded", "code gone", "contradicted")
    rows, s = [], 0
    for h in e.hist:
        m = re.match(r"(\S+) ([a-z ]+?): (.*?)(?: \((?:(\d+) -> (\d+)|strength (\d+))(?:, now ([a-z ]+))?\))?$", h)
        if not m:
            rows.append([h[:10], "", "", h[11:]])
            continue
        date, ev, what, a_, b_, only, now = m.groups()
        s = int(b_ or only or s)
        label = "strengthened" if ev in up else "faded" if ev in down else ev
        what = ("contradicted " + what if ev == "contradicted" else what) + (f"; now {now}" if now else "")
        change = f"{a_} -> {b_}" if b_ else only or ""
        if ev == "blocked" and rows and rows[-1][0] == date and rows[-1][1].startswith("blocked"):
            n = int((re.search(r"x(\d+)$", rows[-1][1]) or [0, 1])[1]) + 1
            rows[-1][1] = f"blocked x{n}"
            continue
        rows.append([date, label, change, what])
    for r in rows:
        print(f"{r[0]}  {r[1]:<12}  {r[2]:<6}  {r[3]}")
    use = ("over: kept for the record, never brought up" if not e.active
           else f"changes to {', '.join(e.globs())} wait for the person's yes; a yes counts for one session"
           if e.ask_first() and not e.weak()
           else "set aside for a newer entry; told only when someone asks what used to hold" if e.superseded()
           else "asked about, never applied silently; blocks nothing" if e.weak()
           else "stated where it applies, and its action is blocked" if e.strength >= ENFORCED and e.get("watch")
           else "stated where it applies" if e.strength >= CONFIRMED
           else "applied and mentioned as said once; asked about only if something contradicts it")
    state = e.get("state").replace(": asked about, not applied silently", "")
    print(f"\nnow: {state}, strength {e.get('strength')}: {use}")


# ---------------------------------------------------------------- hooks

HOWTO = """Project memory (never-say-it-twice plugin). Entries are plain-text files in .claude/memory/. Today is {today}; the person at the keyboard is {user}.

KEEP what a later session will need, with the Bash tool, BEFORE you end your reply. Run every nsit command ALONE, in a Bash call of its own: never chained with ; && | or other commands, no $ or backticks in it (use single quotes for text with $). Alone, it is approved by the plugin and needs no permission; chained, it is refused. Keep it when the person, even in passing, states a decision, a rule, a preference with a reason, or a "leave X alone until Y"; and when you learn the hard way how this project works (a command failed, and you found what works).
When you work out a step this project needs that is written nowhere (for example: regenerate X before running Y), keep it as --kind lesson even if nothing failed, with --why and where it applies (--paths or --task).
--who is the person who decided, as named, never the person who relayed it ("Kenji from security says ..." -> --who "Kenji"); "you" is only for a decision the person at the keyboard made themselves.

  nsit add --rule "<one sentence>" --why "<the reason given>" --who "<who decided, as named>" [options]
    --when YYYY-MM-DD            when it was decided, if said ("yesterday", "last week" -> a date)
    --paths "api/**"             it is about a folder or file: brought up only there
    --task "migration, schema"   it is about a kind of work: words a future request for that work would contain
    --ends "when branch redesign is merged" | "on 2026-01-15"     it is temporary
    --hold                       "leave these --paths alone (until --ends)": edits there are blocked from the first attempt
    --ask-first                  "don't change these --paths without telling me first": edits there wait for the person's yes
    --kind decision|rule|lesson  lesson = how this project works, found by you (failing or reading); give it --paths or --task
    --block-command '<regex>' | --block-edits '<glob>'   a "never do X" about a concrete command or files
    --broken N                   the person says it has already been broken N times
    --contradicts <id>           the remark changes or reverses an entry you were shown
    --replaces "<words of an outdated line in CLAUDE.md>" --line "<its new text>"   the remark changes a written line: replace it, never add a contradicting one

Entries are not equally sure, and each one shown to you says how sure it is:
  nsit confirm <id>    the person repeats, confirms or answers "yes, still true" to an entry
  nsit complain <id>   the person complains an entry was broken (it gets stronger; strong entries block)
  nsit end <id> --because "..."     the person says it is over or was wrong
  nsit move <id> --to <new path>    the code an entry names has moved and the person says the rule follows it
Do not add an entry again to strengthen it: confirm it.
If the person complains that a rule WRITTEN IN CLAUDE.md was broken, that rule has no entry yet. Give it one that guards it: nsit add --rule "<the written line>" --why "<its reason>" --block-edits '<glob>' (or --block-command '<regex>') --broken <times it was broken>. From then on the action is blocked.

Rules: scope it as narrowly as the person did (omit --paths/--task only if it holds everywhere). Do not keep one-off requests. Do not keep what CLAUDE.md or an entry already says. NEVER put a secret value (key, token, password, .env value) in an entry or in CLAUDE.md: name the variable instead. To make a rule stick, keep it here: do not add permission rules to .claude/settings files and do not write the rule into CLAUDE.md yourself. Entries that apply to your work are shown to you by themselves, at the moment they apply: do not run nsit list or read .claude/memory/ unless the person asks what is kept (nsit list --all, nsit life <id>).

USE the entries you are shown according to how sure they are. An entry "from you" was said by the person you are talking to: say "you decided", not their name.
- enforced or confirmed: follow it, and when it shapes what you do or answer, say whose rule it is, since when, and why.
- said once: follow it just the same, and mention it in one line ("<who> said on <date> that ..., so I ..."). Do not ask whether it still holds and do not ask for confirmation. Ask only when something contradicts it: a newer remark, the code, or another entry; then say what contradicts it.
- WEAK (listed under ASK): do not apply it silently and do not ignore it silently. If it bears on the request, do the rest of the work and ask the person in your reply, in one line, whether it still holds.
- ASK FIRST entries are not prohibitions. Before changing what one covers, say what you want to change and why, and ask. When the person says yes, make the change: the plugin lets it through for the rest of this session and records the yes; the rule stays for later sessions. Never end an ask-first entry to get past it.
- If a request goes against an enforced or confirmed entry (for example editing a file on hold), do not do that part: say which entry stops you and why, and what would lift it. If you can verify yourself that a temporary entry's end condition is met, end it and go ahead."""

CUES = re.compile(r"\b(decided|decision|insist\w*|agreed|from now on|whenever|always|never|don'?t|do not|until|"
                  r"remember|heads[- ]up|by the way|for the record|rule|because|must|go with|just so you know|leave)\b", re.I)
ASKS_RULES = re.compile(r"\b(rules?|decisions?|decided|conventions?|agreed|standing|who (set|decided|said|wanted)|why do we|"
                        r"did (we|it|this|\w+ \w+) ever|used to|what replaced|replaced|history of|what is kept|memory)\b", re.I)


# Where a lesson Claude keeps came from, as the entry records it: who, recorded from, the first line of its history.
ORIGIN = {
    "failed": ("Claude, who found it out when a command failed", "a command that failed",
               "born: learned from a command that failed, then one that worked"),
    "read": ("Claude, who worked it out by reading the project", "reading the project (no command had failed)",
             "born: worked out by reading the project; no command had failed"),
    None: ("Claude, who worked it out in a session", "work in a session", "born: a lesson worked out in a session"),
}


def lesson_origin():
    """'failed' if the failure hook saw a command fail in this session, 'read' if it saw none, None if the session is
    unknown. Claude Code gives Bash commands the session id the hooks get, in CLAUDE_CODE_SESSION_ID."""
    sid = os.environ.get("CLAUDE_CODE_SESSION_ID")
    if not sid:
        return None
    return "failed" if "_failure_note" in shown(sid) else "read"


def state_file(sid):
    d = Path(tempfile.gettempdir()) / f"nsit-{os.getuid()}"
    d.mkdir(exist_ok=True)
    return d / (re.sub(r"[^\w-]", "", sid or "none") + ".json")


def shown(sid, ids=None, drop=()):
    """What this session has been shown, asked and approved: a small set of strings in the temp folder."""
    f = state_file(sid)
    try:
        seen = set(json.loads(f.read_text()))
    except Exception:
        seen = set()
    if ids or drop:
        seen = (seen | set(ids or ())) - set(drop)
        f.write_text(json.dumps(sorted(seen)))
    return seen


def asked(seen):
    """{entry id: what was asked about} for ask-first entries still waiting for the person's answer."""
    return dict(x[len("_asked:"):].split("|", 1) for x in seen if x.startswith("_asked:") and "|" in x)


AFFIRM = re.compile(r"(?i)^\W*(yes|yeah|yep|yup|ok|okay|sure|go ahead|go for it|do it|approved|fine|please do|proceed|"
                    r"sounds good|lgtm|y)\b")
DECLINE = re.compile(r"(?i)^\W*(no|nope|don'?t|do not|wait|stop|not now|hold on)\b")


def out(event, context=None, deny=None, allow=None, tell=None):
    hso = {"hookEventName": event}
    msg = {"systemMessage": tell} if tell else {}
    if deny:
        hso.update(permissionDecision="deny", permissionDecisionReason=deny)
    elif allow:
        hso.update(permissionDecision="allow", permissionDecisionReason=allow)
    if context:
        hso["additionalContext"] = context[:9500]
    if os.environ.get("NSIT_DEBUG"):  # for the exam: what each hook said, appended to a file of your choosing
        with open(os.environ["NSIT_DEBUG"], "a") as fh:
            fh.write(json.dumps(hso) + "\n")
    if len(hso) > 1 or msg:
        print(json.dumps(dict({"hookSpecificOutput": hso} if len(hso) > 1 else {}, **msg)))
    sys.exit(0)


def blocks(lines, title):
    return [title + "\n" + "\n".join(lines)] if lines else []


def present(entries):
    """Entries for Claude, by how sure they are: strong ones stated, weak ones to ask about, conflicts to raise."""
    live = [e for e in entries if e.active and e.get("rule") and not e.superseded()]
    clash = [e for e in live if e.get("contradicted")]
    strong = [e for e in live if not e.weak() and e not in clash]
    weak = [e for e in live if e.weak() and e not in clash]
    return (blocks([e.line() for e in strong], "Entries that apply (follow them; say whose rule and why when one shapes your work):")
            + blocks([e.ask_line() for e in weak], "ASK, do not assume. These are weak; do not apply or ignore them silently:")
            + blocks([f"{e.line()} CONFLICT: contradicted {e.get('contradicted')} but still strong. Ask the person which one holds."
                      for e in clash], "Conflicts between entries:"))


def hook_session_start(ev):
    ended, stale = sweep()
    parts = [HOWTO.format(today=TODAY, user=git_user())]
    standing = [e for e in load() if e.active and e.everywhere() and e.get("rule") and e.get("kind") != "change"]
    parts += present(standing)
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


def answer_asks(sid, prompt):
    """The person answered a question about ask-first entries: record a yes, for this session only."""
    pending = asked(shown(sid))
    if not pending:
        return []
    keys = [f"_asked:{i}|{w}" for i, w in pending.items()]
    if DECLINE.search(prompt):
        shown(sid, drop=keys)
        return []
    if not AFFIRM.search(prompt):
        return []
    notes, clock = [], datetime.datetime.now(datetime.timezone.utc).strftime("%H:%M UTC")
    for eid, what in pending.items():
        e = next((x for x in load() if x.id == eid), None)
        if not e:
            continue
        e.note(f"approved: by {git_user()} at {clock}, for {what}; valid for this session only")
        notes.append(f"- [{eid}] for {what}")
    shown(sid, [f"_ok:{i}" for i in pending], drop=keys)
    return ["The person said yes to these ask-first entries. The plugin lets those changes through for the rest of "
            "this session, and the rules stay for later sessions. Go ahead:\n" + "\n".join(notes)] if notes else []


def hook_prompt(ev):
    prompt = ev.get("prompt") or ""
    parts = answer_asks(ev.get("session_id"), prompt)
    if ASKS_RULES.search(prompt):
        everything = load(include_ended=True)
        hits = [e for e in everything if e.get("rule")]
        if hits:
            parts.append("Everything kept for this project, with scope, state and strength (the person asks about it; "
                         "tell ended and set-aside entries as past, with what replaced them):\n" + "\n".join(
                f"{e.line()} [applies: {e.get('applies')}] [state: {e.get('state')}; strength {e.get('strength')}]"
                + (f" [contradicted {e.get('contradicted')}]" if e.get("contradicted") else "") for e in hits))
    else:
        hits = scoped_for(paths_in(prompt), prompt)
        for e in hits:
            e.touch()
        parts += present(hits)
    shown(ev.get("session_id"), [e.id for e in hits])
    if CUES.search(prompt):
        parts.append("If this message states a decision, a rule, a temporary hold or a change to a written rule, keep it "
                     "with nsit add before you end your reply (scoped, with who and why). If it repeats or confirms an "
                     "entry, nsit confirm it; if it complains one was broken, nsit complain (for a rule written "
                     "in CLAUDE.md: nsit add with --block-edits or --block-command and --broken, so it blocks); if it "
                     "reverses one, add with --contradicts. If it only repeats what CLAUDE.md says, add nothing.")
    out("UserPromptSubmit", "\n\n".join(parts))


NSIT_SUBS = ("add", "confirm", "complain", "contradict", "end", "move", "watch", "list", "life")


def nsit_alone(cmd):
    """True only when the whole Bash command is one nsit call: no chaining, pipes, redirects, subshells,
    command substitution or variables. Quoted text is free; anything that could run something else is not."""
    c = cmd.strip()
    if not re.match(r"nsit\s+(" + "|".join(NSIT_SUBS) + r")(\s|$)", c):
        return False
    q, i = None, 0
    while i < len(c):
        ch = c[i]
        if q == "'":
            q = None if ch == "'" else q
        elif q == '"':
            if ch == "\\":
                i += 1
            elif ch == '"':
                q = None
            elif ch in "$`":
                return False
        elif ch == "\\":
            i += 1
        elif ch in "'\"":
            q = ch
        elif ch in ";&|<>()`$\n\r{}":
            return False
        i += 1
    return q is None


def nsit_chained(cmd):
    """nsit is run somewhere in the command, but not alone."""
    if nsit_alone(cmd):
        return False
    try:
        toks = list(shlex.shlex(cmd, posix=True, punctuation_chars=True))
    except ValueError:
        return bool(re.search(r"(^|[;&|(]\s*)nsit\s+(" + "|".join(NSIT_SUBS) + r")\b", cmd))
    return any(t == "nsit" and (k == 0 or toks[k - 1] in (";", "&&", "||", "|", "&", "(", "$("))
               and k + 1 < len(toks) and toks[k + 1] in NSIT_SUBS for k, t in enumerate(toks))


WRITES = re.compile(r"(>|\bsed\s+(-\w+\s+)*-i|\btee\b|\bmv\b|\bcp\b|\brm\b|\bpatch\b|\btruncate\b|open\(|write|perl\s+-\w*i)")
INTERP = ("python", "python3", "perl", "ruby", "node", "sh", "bash")


def write_targets(cmd):
    """Paths a Bash command writes, as far as can be told from its text: redirect targets, and the file
    arguments of commands that change files. Paths it only reads or mentions are not in the list."""
    try:
        toks = list(shlex.shlex(cmd, posix=True, punctuation_chars=True))
    except ValueError:
        return None  # cannot tell: the caller falls back to "any path mentioned"
    out, simple, k = [], [], 0
    seps = {";", "&&", "||", "|", "&", "(", ")", "|&", "\n"}
    def flush(words):
        if not words:
            return
        w = [x for x in words if not re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", x)] or words  # drop VAR=value
        c, args = w[0].rsplit("/", 1)[-1], w[1:]
        files = [x for x in args if not x.startswith("-")]
        if c in ("rm", "touch", "truncate", "unlink", "shred", "chmod", "chown", "mkdir", "rmdir"):
            out.extend(files[1:] if c in ("chmod", "chown") else files)
        elif c == "mv":
            out.extend(files)                      # the source goes away, the target changes
        elif c in ("cp", "ln", "install", "rsync"):
            out.extend(files[-1:])
        elif c == "tee":
            out.extend(files)
        elif c in ("sed", "perl") and any(re.match(r"-\w*i", x) or x.startswith("--in-place") for x in args):
            out.extend(files[1:] if not any(x in ("-e", "-f") for x in args) else files)
        elif c == "dd":
            out.extend(x[3:] for x in args if x.startswith("of="))
        elif c == "patch":
            out.extend(files)
        elif c == "git" and args and args[0] in ("checkout", "restore", "rm", "mv", "apply", "stash", "reset", "clean"):
            out.extend(x for x in files[1:] if "/" in x or "." in x)
        elif c in INTERP and any(x in ("-c", "-e") for x in args):
            code = " ".join(args)
            if re.search(r"open\([^)]*['\"][wa]|write_text|write_bytes|\.write\(|unlink|remove\(|rename|shutil", code):
                out.extend(re.findall(r"[\w.-]+(?:/[\w.-]+)+|[\w-]+\.\w{1,5}", code))
    redirect = skip = False
    for t in toks:
        if skip:  # the file after < is read, not written
            skip = False
        elif redirect:
            out.append(t)
            redirect = False
        elif t in (">", ">>", ">|", "&>", "&>>") or re.fullmatch(r"\d?>>?", t):
            redirect = True
        elif t in seps:
            flush(simple)
            simple = []
        elif t in ("<", "<<", "<<<"):
            skip = True
        else:
            simple.append(t)
    flush(simple)
    return [x for x in out if x and x not in ("/dev/null", "/dev/stderr", "/dev/stdout")]


def bash_writes_to(cmd, globs):
    """Does this Bash command write to a protected path? Reading or mentioning one does not count."""
    targets = write_targets(cmd)
    if targets is None:  # the command could not be parsed: fall back to "writes something and names the path"
        return bool(WRITES.search(cmd)) and any(glob_hit(globs, p) for p in paths_in(cmd))
    return any(glob_hit(globs, norm(t)) for t in targets)


def hook_pre_tool(ev):
    tool, ti, sid = ev.get("tool_name", ""), ev.get("tool_input") or {}, ev.get("session_id")
    cmd = ti.get("command", "") if tool == "Bash" else ""
    rel = norm(ti.get("file_path") or ti.get("notebook_path") or "") if tool != "Bash" else ""
    if cmd and nsit_alone(cmd):
        if re.search(r"(^|\s)--replaces(\s|=|$)", cmd):  # rewrites a line of CLAUDE.md: left to the person to approve
            out("PreToolUse")
        out("PreToolUse", allow="nsit, the plugin's own memory command, run alone: it only writes .claude/memory/")
    if cmd and nsit_chained(cmd):
        out("PreToolUse", deny="Run nsit ALONE, in a Bash call of its own, and run the other commands in separate calls. "
            "Alone, nsit is approved by the plugin and needs no permission; chained with anything else it is not.")
    if tool in ("Edit", "Write", "MultiEdit") and (rel.startswith(".claude/") or Path(rel).name.startswith("CLAUDE")):
        new = " ".join(str(v) for k, v in ti.items() if k in ("content", "new_string")) + json.dumps(ti.get("edits", ""))
        why = secret_in(new)
        if why:
            out("PreToolUse", deny="Not written: the text for " + rel + " looks like it holds a secret (" + why +
                "). Never keep a secret in instructions or memory. Name the variable that holds it instead.")
    context = []
    for e in load():
        w = e.get("watch")
        if not e.active or not w or e.superseded():
            continue
        hit, what = False, ""
        if w.startswith("commands matching ") and cmd:
            pat = w[len("commands matching "):]
            try:
                hit = bool(re.search(pat, cmd))
            except re.error:
                hit = pat in cmd
            what = "a Bash command matching " + pat
        elif w.startswith("edits to "):
            g = [x.strip() for x in w[len("edits to "):].split(",")]
            if tool in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
                hit, what = glob_hit(g, rel), f"{tool} of {rel}"
            elif cmd:
                hit = bash_writes_to(cmd, g)
                what = "a Bash command writing to " + ", ".join(g)
        if not hit:
            continue
        e.d["used"] = TODAY
        if e.ask_first() and not e.weak():
            if f"_ok:{e.id}" in shown(sid):  # the person said yes in this session
                continue
            shown(sid, [f"_asked:{e.id}|{what}"])
            e.note(f"held back: {what}, until the person says yes")
            out("PreToolUse", deny=f"Not done yet, by the plugin's decision: the project rule [{e.id}] asks to be told first. "
                f"{e.get('rule')} (why: {e.get('why')}; from {e.speaker()}, {e.get('when')}). This is not a prohibition. "
                f"Tell the person what you want to change and why, ask them, and end your turn. If they say yes, make the "
                f"change: it will go through for the rest of this session, and the rule stays. If they say no, leave it. "
                f"Do not end the rule to get past it.",
                tell=f"never-say-it-twice held back {what}: rule [{e.id}] asks to be told first. Say yes to let it "
                     f"through for this session.")
        if e.strength >= ENFORCED:
            e.note("blocked: " + what)
            past = len(e.events("broken")) + len(e.events("complaint"))
            reason = ("it is a hold" if e.get("kind") == "hold" and not past
                      else "it was already broken or complained about, so it is stopped instead of reminded")
            out("PreToolUse", tell=f"never-say-it-twice blocked {what}: rule [{e.id}] ({e.get('state').split(' (')[0]}).",
                deny=f"Not done, by the plugin's decision: the project rule [{e.id}] forbids it. {e.get('rule')} Why: {e.get('why')} "
                f"(from {e.speaker()}, {e.get('when')}; {e.get('state')}). {reason[0].upper() + reason[1:]}. Do not try "
                f"another way around it. Do what the rule says instead, or tell the person it is blocked and what would lift "
                f"it" + (f" (it ends {e.get('ends')})" if e.get("ends") not in ("", "never") else "") +
                f"; only they can end it (nsit end {e.id} --because ...).")
        if e.weak():
            context.append(f"This action goes against a WEAK entry [{e.id}]: \"{e.get('rule')}\" (from {e.speaker()}, "
                           f"{e.get('when')}; {e.get('state')}). It is not blocked and not counted. Tell the person and ask "
                           f"whether the rule still holds (yes: nsit confirm {e.id}; no: nsit end {e.id} --because ...).")
            continue
        e.move(3, "broken: " + what + " was let through with a reminder")
        context.append(f"REMINDER, this action breaks entry [{e.id}]: {e.get('rule')} Why: {e.get('why')} (from {e.speaker()}). "
                       f"It was let through this once and counted. Undo it if you can and tell the person. Next time it is blocked.")
    seen = shown(sid)
    hits = [e for e in scoped_for([rel] if rel else paths_in(cmd), "") if e.id not in seen and e.globs()]
    if hits:
        shown(sid, [e.id for e in hits])
        for e in hits:
            e.touch()
        context += present(hits)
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
            "that must come first, a different command) rather than a slip, find what works. Once it works, and before "
            "you end your reply, keep it so the next session does not fail the same way: nsit add --kind lesson "
            "--rule \"<what to do, with the exact command>\" --why \"<what fails otherwise>\" --task \"<words a request "
            "for this work would contain>\" (or --paths <the file whose change needs the step>).")
    if not failed and not looking and "_failure_note" in seen and "_fixed_note" not in seen:
        shown(sid, ["_fixed_note"])
        out(name, "This worked after the earlier failure. If you had to find out something about how this project works "
            "to get here, keep it NOW, before anything else, so the next session does not fail the same way: "
            "nsit add --kind lesson --rule \"<what to do, with the exact command>\" --why \"<what fails otherwise>\" "
            "--task \"<words a request for this work would contain, e.g. test, tests>\" (or --paths <the file whose change "
            "needs the step>). If it was only a slip, keep nothing.")
    out(name)


def hook_stop(ev):
    """Claude ends its turn with a question about an ask-first entry: the next yes from the person answers it."""
    msg, sid = ev.get("last_assistant_message") or "", ev.get("session_id")
    if "?" not in msg:
        sys.exit(0)
    seen, low = shown(sid), msg.lower()
    for e in load():
        if not e.active or not e.ask_first() or f"_ok:{e.id}" in seen:
            continue
        bases = [g.split("*")[0].rstrip("/") for g in e.globs()]
        names = [b for b in bases if b] + [Path(b).name for b in bases if Path(b).name] + [e.id]
        if any(n.lower() in low for n in names) or (e.id in seen and similar(msg, e.get("rule")) >= 0.15):
            shown(sid, [f"_asked:{e.id}|changes to {', '.join(e.globs())}"])
    sys.exit(0)


HOOKS = {"SessionStart": hook_session_start, "UserPromptSubmit": hook_prompt, "PreToolUse": hook_pre_tool,
         "PostToolUseFailure": hook_failure, "PostToolUse": hook_failure,
         "Stop": hook_stop}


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
    p.add_argument("--kind", default="rule", choices=["decision", "rule", "lesson", "guard"])
    p.add_argument("--paths", default="")
    p.add_argument("--task", default="")
    p.add_argument("--ends", default="")
    p.add_argument("--block-command", default="")
    p.add_argument("--block-edits", default="")
    p.add_argument("--broken", type=int, default=0)
    p.add_argument("--hold", action="store_true")
    p.add_argument("--ask-first", action="store_true")
    p.add_argument("--contradicts", default="")
    p.add_argument("--replaces", default="")
    p.add_argument("--line", default="")
    p.add_argument("--source", default="a remark in a session")
    p.set_defaults(fn=cmd_add)
    p = sub.add_parser("confirm", help="the person repeated or confirmed an entry")
    p.add_argument("id")
    p.add_argument("--note", default="")
    p.set_defaults(fn=cmd_confirm)
    p = sub.add_parser("complain", help="the person complained an entry was broken")
    p.add_argument("id")
    p.add_argument("--times", type=int, default=1)
    p.add_argument("--note", default="")
    p.set_defaults(fn=cmd_complain)
    p = sub.add_parser("contradict", help="a newer entry contradicts an older one")
    p.add_argument("id")
    p.add_argument("--by", required=True)
    p.set_defaults(fn=cmd_contradict)
    p = sub.add_parser("watch", help="give an entry an action to block")
    p.add_argument("id")
    p.add_argument("--block-command", default="")
    p.add_argument("--block-edits", default="")
    p.set_defaults(fn=cmd_watch)
    p = sub.add_parser("life", help="the life of one entry: born, strengthened, blocked, faded")
    p.add_argument("id")
    p.set_defaults(fn=cmd_life)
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
