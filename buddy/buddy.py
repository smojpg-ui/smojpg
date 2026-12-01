#!/usr/bin/env python3
"""
buddy: a lil orange terminal pal who lives in your terminal and remembers you.

    buddy              hang out (animated; keys: f feed, p pet, d dance, q quit)
    buddy hello        a quick wave (made for the top of a new terminal)
    buddy statusline   one-line buddy for the Claude Code status line
    buddy feed | pet   take care of your buddy without opening the scene
    buddy name NAME    give your buddy a name
    buddy stats        how you two are doing
    buddy stash        everything your buddy has collected
    buddy install      put buddy on your PATH, in new terminals, and in Claude Code

State lives in ~/.buddy/state.json (or $BUDDY_HOME). Python 3.8+, no extra packages.
"""

import datetime as dt
import json
import math
import os
import random
import shutil
import sys
import time
import unicodedata

VERSION = "1.0.0"
HOME = os.path.expanduser(os.environ.get("BUDDY_HOME", "~/.buddy"))
STATE_FILE = os.path.join(HOME, "state.json")
COLOR = sys.stdout.isatty() and not os.environ.get("NO_COLOR")

# ── palette (256-color) ──────────────────────────────────────────────────────
ORANGE, GOLD, PINK, CYAN, BLUE, DEEP, WHITE, GRAY, DIM, GREEN, PURPLE, RED = (
    208, 220, 213, 51, 39, 25, 255, 245, 238, 114, 141, 203)


def paint(text, color=None, bold=False):
    if not COLOR or color is None:
        return text
    return f"\033[{'1;' if bold else ''}38;5;{color}m{text}\033[0m"


def cw(ch):
    if ch == "":
        return 0
    if unicodedata.combining(ch):
        return 0
    return 2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1


def swidth(s):
    return sum(cw(c) for c in s)


# ── the collection ───────────────────────────────────────────────────────────
HATS = {
    "flower":  ("✿",   PINK,   "a lil flower"),
    "crown":   ("♛",   GOLD,   "a tiny crown"),
    "bow":     ("⋈",   RED,    "a big red bow"),
    "tophat":  ("▄█▄", GRAY,   "a dapper top hat"),
    "party":   ("▲",   PURPLE, "a party hat"),
    "star":    ("★",   GOLD,   "a lucky star"),
    "sprout":  ("⸙",   GREEN,  "a sprout (it's growing!)"),
    "halo":    ("◠◡◠", WHITE,  "a halo (suspicious)"),
}
FRIENDS = {
    "pinchy":  ("(\\/)(°,,°)(\\/)", RED,   "Pinchy the crab"),
    "quackers": ("__(·)<",          GOLD,  "Quackers the duck"),
    "mochi":   ("=^.^=",            WHITE, "Mochi the cat"),
}
TRICKS = {
    "worm":   "the worm",
    "spin":   "the spin",
    "robot":  "the robot",
}
FORTUNES = [
    "the wave you're waiting for is already forming",
    "someone is thinking about you fondly right now",
    "a small, good thing will happen before lunch",
    "you are allowed to rest. even buddies nap",
    "today's bug is tomorrow's funny story",
    "drink some water. buddy is watching",
    "your best idea this week will arrive in the shower",
    "the snack you want is the snack you deserve",
    "you're doing better than you think",
    "ride it out. the next set is bigger",
]
# Distinct days you've hung out → what shows up that day.
MILESTONES = {
    2: ("friend", "pinchy"),
    3: ("hat", "flower"),
    5: ("trick", "worm"),
    7: ("shiny", None),
    10: ("friend", "quackers"),
    14: ("hat", "crown"),
    21: ("friend", "mochi"),
}

# ── faces ────────────────────────────────────────────────────────────────────
FACE = {
    "cool":   "ᕕ(⌐■_■)ᕗ",
    "happy":  "ᕕ( ᐛ )ᕗ",
    "love":   "(づ♡ᴗ♡)づ",
    "hungry": "(｡•́︿•̀｡)",
    "sleepy": "( -_-)",
    "strong": "ᕦ(ò_óˇ)ᕤ",
    "wow":    "(ﾉ◕ヮ◕)ﾉ",
    "huh":    "( o_o)",
    "sad":    "( ._.)",
    "nom":    "( ˘ڡ˘)",
}
DANCE = {
    "basic": ["ᕕ(⌐■_■)ᕗ", "┌(⌐■_■)┘", "└(⌐■_■)┐", "ᕙ(⌐■_■)ᕗ"],
    "worm":  ["_/\\_(⌐■_■)", "__/\\(⌐■_■)", "/\\__(⌐■_■)", "\\_/\\(⌐■_■)"],
    "spin":  ["ᕕ(⌐■_■)ᕗ", "ᕕ(  ■_)ᕗ", "ᕕ(     )ᕗ", "ᕕ(_■  )ᕗ"],
    "robot": ["┌[⌐■_■]┐", "└[⌐■_■]┐", "┌[⌐■_■]┘", "└[⌐■_■]┘"],
}


# ── state ────────────────────────────────────────────────────────────────────
def today():
    forced = os.environ.get("BUDDY_DATE")  # handy for testing time travel
    return dt.date.fromisoformat(forced) if forced else dt.date.today()


def fresh_state():
    return {
        "version": VERSION, "name": "Lil Buddy", "born": None,
        "last_ts": time.time(), "last_day": None, "days": 0, "streak": 0,
        "best_streak": 0, "visits": 0, "food": 80.0, "love": 50.0,
        "hats": [], "hat": None, "friends": [], "tricks": ["basic"],
        "fortunes": [], "shiny": False, "gift_day": None, "log": [],
    }


def load():
    try:
        with open(STATE_FILE) as f:
            st = json.load(f)
        base = fresh_state()
        base.update(st)
        return base
    except (FileNotFoundError, json.JSONDecodeError):
        return fresh_state()


def save(st):
    os.makedirs(HOME, exist_ok=True)
    tmp = STATE_FILE + ".tmp"
    with open(tmp, "w") as f:
        json.dump(st, f, indent=2)
    os.replace(tmp, STATE_FILE)


def decay(st):
    """Time passes: buddy gets a bit hungry and misses you."""
    now = time.time()
    hours = max(0.0, (now - st.get("last_ts", now)) / 3600)
    st["food"] = max(0.0, st["food"] - 3.0 * hours)
    st["love"] = max(10.0, st["love"] - 0.8 * hours)
    st["last_ts"] = now


def check_in(st):
    """Register today's visit. Returns notes about what changed."""
    notes = []
    d = today()
    if st["born"] is None:
        st["born"] = d.isoformat()
        st["gift_day"] = d.isoformat()  # hatching is today's gift
        notes.append("hatch")
    last = dt.date.fromisoformat(st["last_day"]) if st["last_day"] else None
    if last != d:
        st["days"] += 1
        if last and (d - last).days == 1:
            st["streak"] += 1
        else:
            st["streak"] = 1
            if last and (d - last).days > 2:
                notes.append("missed")
        st["best_streak"] = max(st["best_streak"], st["streak"])
        st["last_day"] = d.isoformat()
    st["visits"] += 1
    return notes


def gift_waiting(st):
    return st["born"] is not None and st.get("gift_day") != today().isoformat()


def open_gift(st):
    """Pick (and grant) today's gift. Deterministic per buddy per day."""
    d = today().isoformat()
    st["gift_day"] = d
    day_num = st["days"] if st["last_day"] == d else st["days"] + 1
    rng = random.Random(f"{st['born']}|{d}")
    kind, item = MILESTONES.get(day_num, (None, None))
    if kind == "friend" and item in st["friends"]:
        kind = None
    if kind == "hat" and item in st["hats"]:
        kind = None
    if kind == "trick" and item in st["tricks"]:
        kind = None
    if kind is None:
        options = []
        hats_left = [h for h in HATS if h not in st["hats"]]
        tricks_left = [t for t in TRICKS if t not in st["tricks"]]
        if hats_left:
            options += [("hat", rng.choice(hats_left))] * 3
        if tricks_left:
            options += [("trick", rng.choice(tricks_left))]
        options += [("fortune", rng.choice(FORTUNES))] * 2
        options += [("snack", None)]
        kind, item = rng.choice(options)

    if kind == "hat":
        st["hats"].append(item)
        st["hat"] = item
        g, col, desc = HATS[item]
        text = f"{st['name']} found {desc}!  (now wearing it)"
    elif kind == "friend":
        st["friends"].append(item)
        art, col, desc = FRIENDS[item]
        text = f"{desc} moved in! say hi :)"
    elif kind == "trick":
        st["tricks"].append(item)
        text = f"{st['name']} learned a new dance: {TRICKS[item]}!  (press d)"
    elif kind == "shiny":
        st["shiny"] = True
        text = f"one whole week!! {st['name']} went ✨golden✨ for you"
    elif kind == "fortune":
        st["fortunes"].append([d, item])
        text = f"a fortune: “{item}”"
    else:
        st["food"] = min(100.0, st["food"] + 40)
        text = f"{st['name']} found a snack stash. belly: full!"
    st["log"].append([d, text])
    st["log"] = st["log"][-50:]
    return kind, item, text


def mood(st, hour=None):
    hour = dt.datetime.now().hour if hour is None else hour
    if st["food"] < 20:
        return "hungry"
    if hour >= 23 or hour < 6:
        return "sleepy"
    if st["love"] > 80:
        return "love"
    if 6 <= hour < 10:
        return "strong"
    return "cool"


def activity(hour=None):
    hour = dt.datetime.now().hour if hour is None else hour
    if 6 <= hour < 10:
        return "morning"
    if 10 <= hour < 17:
        return "surf"
    if 17 <= hour < 23:
        return "dance"
    return "sleep"


def weather(d=None):
    d = d or today()
    rng = random.Random(f"wx|{d.isoformat()}")
    if d.month in (12, 1, 2):
        return rng.choice(["snow", "snow", "clear", "clear", "clouds"])
    if d.month in (3, 4, 5):
        return rng.choice(["clear", "clear", "rain", "petals", "clouds"])
    if d.month in (9, 10, 11):
        return rng.choice(["clear", "clear", "leaves", "rain", "clouds"])
    return rng.choice(["clear", "clear", "clear", "clouds", "rain"])


def hearts(v, n=5):
    full = int(round(v / 100 * n))
    return "♥" * full + "♡" * (n - full)


def buddy_color(st):
    return GOLD if st.get("shiny") else ORANGE


# ── tiny canvas ──────────────────────────────────────────────────────────────
class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.cells = [[(" ", None) for _ in range(w)] for _ in range(h)]

    def _set(self, x, y, ch, col):
        row = self.cells[y]
        if row[x][0] == "" and x > 0:
            row[x - 1] = (" ", None)
        if cw(row[x][0]) == 2 and x + 1 < self.w:
            row[x + 1] = (" ", None)
        row[x] = (ch, col)

    def put(self, x, y, text, col=None, clear=False):
        """Draw text; spaces are see-through unless clear=True."""
        if not 0 <= y < self.h:
            return
        x = int(x)
        for ch in text:
            w = cw(ch)
            if w == 0:
                continue
            if 0 <= x and x + w <= self.w and (ch != " " or clear):
                self._set(x, y, ch, col)
                if w == 2:
                    if x + 2 < self.w and self.cells[y][x + 2][0] == "":
                        self.cells[y][x + 2] = (" ", None)
                    self.cells[y][x + 1] = ("", col)
            x += w

    def center(self, y, text, col=None, dx=0):
        self.put((self.w - swidth(text)) // 2 + dx, y, text, col)

    def lines(self):
        out = []
        for row in self.cells:
            s, cur = [], None
            for ch, col in row:
                if ch == "":
                    continue
                if COLOR and col != cur:
                    s.append("\033[0m" if col is None else f"\033[38;5;{col}m")
                    cur = col
                s.append(ch)
            if COLOR:
                s.append("\033[0m")
            out.append("".join(s))
        return out


# ── scene pieces ─────────────────────────────────────────────────────────────
W, H = 50, 13


def draw_weather(c, t, kind, rng_seed):
    rng = random.Random(rng_seed)
    if kind == "snow":
        for i in range(22):
            x0, y0, sp = rng.randrange(c.w), rng.randrange(40), rng.choice([1, 1, 2])
            y = (y0 + t // (3 - sp)) % (c.h + 4) - 2
            x = x0 + int(math.sin((t + i * 7) / 6) * 1.5)
            c.put(x % c.w, y, rng.choice("*·•❄"[:3] if i % 4 else "❄"), WHITE if i % 3 else GRAY)
    elif kind == "rain":
        for i in range(18):
            x0, y0 = rng.randrange(c.w), rng.randrange(40)
            y = (y0 + t) % (c.h + 4) - 2
            c.put((x0 - y // 3) % c.w, y, "/", BLUE)
    elif kind in ("petals", "leaves"):
        col = PINK if kind == "petals" else ORANGE
        for i in range(8):
            x0, y0 = rng.randrange(c.w), rng.randrange(30)
            y = (y0 + t // 3) % (c.h + 2) - 1
            x = x0 + int(math.sin((t + i * 11) / 5) * 3)
            c.put(x % c.w, y, "❀" if kind == "petals" else "❧", col)
    elif kind == "clouds":
        for i, (x0, y) in enumerate([(3, 1), (30, 0), (18, 2)]):
            x = (x0 + t // (6 + i * 2)) % (c.w + 12) - 10
            c.put(x, y, ".--.  " if i % 2 else " .-~~-.", GRAY)
            c.put(x, y + 1, "(____)" if i % 2 else "(______)", GRAY)


def draw_buddy(c, x, y, st, body, show_hat=True):
    col = buddy_color(st)
    c.put(x, y, body, col)
    if show_hat and st.get("hat") in HATS:
        g, hc, _ = HATS[st["hat"]]
        c.put(x + (swidth(body) - swidth(g)) // 2, y - 1, g, hc)
    if st.get("shiny"):
        c.put(x - 2, y - 1, "✧", GOLD)
        c.put(x + swidth(body) + 1, y, "✦", GOLD)


def draw_friends(c, t, st, ground):
    for i, f in enumerate(st.get("friends", [])):
        art, col, _ = FRIENDS[f]
        span = c.w - swidth(art) - 2
        phase = (t // 3 + i * 17) % (2 * span)
        x = phase if phase < span else 2 * span - phase
        y = ground - (1 if (t // 2 + i) % 6 == 0 and f == "quackers" else 0)
        c.put(1 + x, y, art, col)


def speech(c, x, y, text, col=WHITE):
    if not text:
        return
    bx = max(0, min(c.w - swidth(text) - 4, x))
    c.put(bx, y, f"( {text} )", col)
    c.put(bx + 3, y + 1, "o", col)


def scene_surf(c, t, st):
    sea_y = 9
    for y in range(sea_y, H):
        row = []
        for x in range(W):
            v = math.sin((x + t * (1.2 if y == sea_y else 0.7)) / 3 + y * 1.3)
            row.append("~" if v > 0.2 else ("^" if v > -0.4 else " "))
        c.put(0, y, "".join(row), CYAN if y == sea_y else (BLUE if y < H - 1 else DEEP), clear=True)
    sun_y = 1
    c.put(W - 8, sun_y, "\\ | /", GOLD)
    c.put(W - 8, sun_y + 1, "- ◯ -", GOLD)
    c.put(W - 8, sun_y + 2, "/ | \\", GOLD)
    bob = int(round(math.sin(t / 4) * 1))
    bx = 14 + int(math.sin(t / 15) * 8)
    body = FACE["hungry"] if mood(st) == "hungry" else FACE["cool"]
    draw_buddy(c, bx, sea_y - 3 + bob, st, body)
    c.put(bx - 2, sea_y - 2 + bob, "═" * (swidth(body) + 3) + ">", WHITE)
    c.put(bx - 4, sea_y - 1 + bob, "〰", CYAN)
    for i, f in enumerate(st.get("friends", [])):
        art, col, _ = FRIENDS[f]
        c.put(2 + i * 16 + int(math.sin((t + i * 9) / 5) * 2), sea_y + 1, art, col)
    return bx, sea_y - 6 + bob


def scene_dance(c, t, st):
    ground = H - 2
    c.put(0, ground + 1, "▔" * W, PURPLE)
    lights = [PINK, CYAN, GOLD, PURPLE, GREEN]
    for i in range(5):
        x = 4 + i * 10
        col = lights[(i + t // 3) % 5]
        c.put(x, 0, "⌄", col)
        beam = (i + t // 3) % 2
        c.put(x - 1 + beam * 2, 1, "/" if beam == 0 else "\\", col)
    moves = [m for m in st.get("tricks", ["basic"]) if m in DANCE] or ["basic"]
    move = moves[(t // 24) % len(moves)]
    frames = DANCE[move]
    body = frames[(t // 3) % len(frames)]
    bx = (W - swidth(body)) // 2
    by = ground - 2 - (1 if (t // 3) % 2 == 0 else 0)
    draw_buddy(c, bx, by, st, body)
    for i in range(4):
        ny = by - 1 - ((t + i * 5) % 12) // 2
        nx = bx - 4 + i * 5 + int(math.sin((t + i * 3) / 3) * 2)
        c.put(nx, ny, "♪♬♫♩"[i], [PINK, CYAN, GOLD, GREEN][i])
    draw_friends(c, t, st, ground)
    return bx, by - 4


def scene_sleep(c, t, st):
    ground = H - 2
    rng = random.Random("stars")
    for i in range(16):
        x, y = rng.randrange(W), rng.randrange(6)
        tw = (t // 4 + i) % 7
        c.put(x, y, "✦" if tw == 0 else ("·" if tw < 5 else " "), WHITE if tw == 0 else GRAY)
    c.put(W - 9, 1, "☾", GOLD)
    c.put(0, ground + 1, "▁" * W, DIM)
    bx = (W - 14) // 2
    c.put(bx - 2, ground, "(_________)", GRAY)
    draw_buddy(c, bx, ground - 1, st, FACE["sleepy"])
    for i in range(3):
        k = (t // 4 + i * 3) % 9
        c.put(bx + 7 + k, ground - 2 - k // 2, "zZz"[i], CYAN)
    draw_friends(c, t // 4, st, ground)
    return bx, ground - 5


def scene_morning(c, t, st):
    ground = H - 2
    c.put(0, ground + 1, "▔" * W, GREEN)
    rise = min(4, t // 10)
    c.put(4, 5 - rise, "\\ | /", GOLD)
    c.put(4, 6 - rise, "- ◯ -", GOLD)
    body = FACE["strong"] if (t // 8) % 2 == 0 else FACE["happy"]
    bx = (W - swidth(body)) // 2
    draw_buddy(c, bx, ground - 1, st, body)
    c.put(bx + swidth(body) + 2, ground - 1, "c[_]", WHITE)
    c.put(bx + swidth(body) + 3, ground - 2 - (t // 3) % 2, "~", GRAY)
    draw_friends(c, t, st, ground)
    return bx, ground - 4


SCENES = {"surf": scene_surf, "dance": scene_dance, "sleep": scene_sleep, "morning": scene_morning}

QUIPS = {
    "surf":    ["cowabunga!!", "surf's up", "hang ten ~", "wheee", "radical", "gnarly"],
    "dance":   ["♪ dance break ♪", "feel the beat", "watch this", "ᕕ moves ᕗ", "boogie time"],
    "sleep":   ["zzz...", "mm... five more min", "*snore*", "dreaming of waves"],
    "morning": ["good morning!!", "stretch time", "coffee first", "rise n shine"],
    "hungry":  ["so... hungry...", "snack? (press f)", "tummy rumble"],
}


# ── terminal plumbing ────────────────────────────────────────────────────────
class Term:
    def __enter__(self):
        self.old = None
        try:
            import termios
            import tty
            self.fd = sys.stdin.fileno()
            self.old = termios.tcgetattr(self.fd)
            tty.setcbreak(self.fd)
        except Exception:
            pass
        sys.stdout.write("\033[?25l\033[2J")
        return self

    def key(self):
        try:
            import select
            if select.select([sys.stdin], [], [], 0)[0]:
                return sys.stdin.read(1)
        except Exception:
            pass
        return None

    def __exit__(self, *a):
        if self.old is not None:
            import termios
            termios.tcsetattr(self.fd, termios.TCSADRAIN, self.old)
        sys.stdout.write("\033[0m\033[?25h\n")
        sys.stdout.flush()


def blit(lines, footer=()):
    cols = shutil.get_terminal_size((80, 24)).columns
    pad = " " * max(0, (cols - W) // 2)
    out = ["\033[H"]
    out.append(pad + paint("╭" + "─" * W + "╮", DIM) + "\033[K\n")
    for ln in lines:
        out.append(pad + paint("│", DIM) + ln + paint("│", DIM) + "\033[K\n")
    out.append(pad + paint("╰" + "─" * W + "╯", DIM) + "\033[K\n")
    for f in footer:
        out.append(pad + " " + f + "\033[K\n")
    out.append("\033[J")
    sys.stdout.write("".join(out))
    sys.stdout.flush()


def footer_lines(st, msg=""):
    age = (today() - dt.date.fromisoformat(st["born"])).days + 1 if st["born"] else 1
    name = paint(st["name"], buddy_color(st), bold=True)
    l1 = (f"{name}  {paint('love', GRAY)} {paint(hearts(st['love']), PINK)}"
          f"  {paint('belly', GRAY)} {paint(hearts(st['food']), GOLD)}"
          f"  {paint(f'day {age}', GRAY)}")
    l2 = paint("[f] feed  [p] pet  [d] dance  [q] bye", DIM)
    return [l1, paint(msg, WHITE) if msg else "", l2]


def play_intro(term, st, kind):
    """Hatching (first day) or unwrapping today's gift."""
    if kind == "hatch":
        egg = [" .-. ", "(   )", " '-' "]
        for t in range(60):
            c = Canvas(W, H)
            wob = int(round(math.sin(t / 2) * (1 if t > 15 else 0)))
            x = (W - 5) // 2 + wob
            for i, row in enumerate(egg):
                c.put(x, 5 + i, row, WHITE)
            if t > 30:
                c.put(x + 1, 6, "\\/" if t < 45 else "\\/\\", GRAY)
            if t > 45:
                c.center(3, "* crack *", GOLD)
            blit(c.lines(), ["", paint("something is happening...", GRAY), ""])
            time.sleep(0.07)
            if term.key() == "q":
                return
        for t in range(30):
            c = Canvas(W, H)
            body = FACE["wow"] if t < 18 else FACE["happy"]
            c.center(6, body, buddy_color(st))
            c.center(8, "_/‾\\_   _/‾\\_", WHITE)
            for i in range(6):
                a = t / 3 + i
                c.put(W // 2 + int(math.cos(a) * (6 + t / 3)), 6 + int(math.sin(a) * 3), "✧", GOLD)
            blit(c.lines(), ["", paint(f"{st['name']} hatched!! hi hi hi", buddy_color(st), True), ""])
            time.sleep(0.07)
        time.sleep(0.8)
        return

    gift_kind, item, text = open_gift(st)
    save(st)
    box = ["  _\\/_  ", " |____| ", " |    | ", " |____| "]
    for t in range(45):
        c = Canvas(W, H)
        shake = int(round(math.sin(t * 1.7))) if t > 12 else 0
        for i, row in enumerate(box):
            c.put((W - 8) // 2 + shake, 4 + i, row, PINK if i == 0 else RED)
        c.center(10, FACE["wow"], buddy_color(st), dx=-12)
        blit(c.lines(), ["", paint("psst. a present showed up overnight...", GRAY), ""])
        time.sleep(0.07)
    for t in range(18):
        c = Canvas(W, H)
        for i in range(10):
            a = i / 10 * math.tau + t / 6
            r = t / 1.5
            c.put(W // 2 + int(math.cos(a) * r * 2), 6 + int(math.sin(a) * r * 0.8), "✦✧*·"[i % 4], [GOLD, PINK, CYAN, WHITE][i % 4])
        blit(c.lines(), ["", paint("✨ poof ✨", GOLD, True), ""])
        time.sleep(0.05)
    for t in range(70):
        c = Canvas(W, H)
        if gift_kind == "friend":
            art, col, _ = FRIENDS[item]
            c.center(5, art, col)
            c.center(8, FACE["love"], buddy_color(st))
            c.center(3, "hi!!", col, dx=4)
        elif gift_kind == "hat":
            c.center(8, FACE["happy"], buddy_color(st))
            g, hc, _ = HATS[item]
            y = min(7, 1 + t // 3)
            c.center(y, g, hc)
        elif gift_kind == "trick":
            frames = DANCE.get(item, DANCE["basic"])
            c.center(7, frames[(t // 3) % len(frames)], buddy_color(st))
        elif gift_kind == "shiny":
            c.center(7, FACE["cool"], GOLD if (t // 3) % 2 else ORANGE)
            for i in range(8):
                a = i / 8 * math.tau + t / 8
                c.put(W // 2 + int(math.cos(a) * 12), 7 + int(math.sin(a) * 4), "✦", GOLD)
        else:
            c.center(5, "(  ✉  )" if gift_kind == "fortune" else "( ◕‿◕ )🍙", WHITE)
            c.center(8, FACE["wow"], buddy_color(st))
        blit(c.lines(), ["", paint(text, WHITE, True), paint("(any key)", DIM) if t > 30 else ""])
        time.sleep(0.07)
        if t > 30 and term.key():
            break


def hang_out():
    st = load()
    decay(st)
    notes = check_in(st)
    save(st)

    if not sys.stdout.isatty():
        print(statusline_text(st))
        return

    with Term() as term:
        if "hatch" in notes:
            play_intro(term, st, "hatch")
        elif gift_waiting(st):
            play_intro(term, st, "gift")
        save(st)

        act = activity()
        forced, forced_until = None, 0
        effect, effect_until = None, 0
        msg = ""
        if "missed" in notes:
            msg = f"{st['name']} missed you SO much (づ｡◕‿‿◕｡)づ"
            st["love"] = min(100, st["love"] + 10)
        quip, quip_until = None, 0
        rng = random.Random()
        t = 0
        while True:
            now = time.time()
            k = term.key()
            if k in ("q", "Q", "\x1b"):
                break
            if k in ("f", "F"):
                st["food"] = min(100.0, st["food"] + 25)
                effect, effect_until = "feed", now + 2.2
                msg = rng.choice(["nom nom nom", "*crunch*", "delicious!!", "mmmm"])
            elif k in ("p", "P"):
                st["love"] = min(100.0, st["love"] + 8)
                effect, effect_until = "pet", now + 2.0
                msg = rng.choice([f"{st['name']} leans into it", "purrr (buddies purr)", "♥ ♥ ♥", "hehe that tickles"])
            elif k in ("d", "D"):
                forced, forced_until = "dance", now + 8
                msg = "DANCE BREAK"
            if k:
                save(st)

            cur = forced if now < forced_until else act
            if cur == "sleep" and now < effect_until:
                cur = "morning"
            c = Canvas(W, H)
            draw_weather(c, t, weather(), today().isoformat())
            hx, hy = SCENES[cur](c, t, st)

            if now < effect_until and effect == "pet":
                for i in range(4):
                    k2 = (t + i * 4) % 14
                    c.put(hx + i * 3, hy + 2 - k2 // 3, "♥", PINK)
            if now < effect_until and effect == "feed":
                elapsed = 2.2 - (effect_until - now)
                if elapsed < 1.2:
                    c.put(hx + 3, min(hy + 3, max(0, hy - 4) + int(elapsed * 8)), "🍙", WHITE)
                else:
                    c.put(hx + 10, hy + 3, "nom", GOLD)

            if now > quip_until and rng.random() < 0.02:
                pool = QUIPS["hungry"] if mood(st) == "hungry" else QUIPS[cur]
                quip, quip_until = rng.choice(pool), now + 3
            if now < quip_until:
                speech(c, hx - 2, max(0, hy), quip)

            blit(c.lines(), footer_lines(st, msg))
            t += 1
            time.sleep(0.08)
        save(st)


# ── one-liners ───────────────────────────────────────────────────────────────
def statusline_text(st, info=None):
    act = activity()
    t = int(time.time())
    m = mood(st)
    if act == "dance" and m not in ("hungry",):
        moves = [x for x in st.get("tricks", ["basic"]) if x in DANCE] or ["basic"]
        frames = DANCE[moves[t // 30 % len(moves)]]
        face = frames[t % len(frames)]
    else:
        face = FACE[m]
    deco = {
        "surf": ["〰〰", "~〰~", "〰~〰"][t % 3],
        "dance": ["♪♬", "♬♪", "♫♩"][t % 3],
        "sleep": ["zZ", "Zz", "z.."][t % 3],
        "morning": "c[_]~",
    }[act]
    hat = ""
    if st.get("hat") in HATS:
        g, hc, _ = HATS[st["hat"]]
        hat = paint(g, hc) + " "
    parts = [hat + paint(face, buddy_color(st), bold=True) + " " + paint(deco, CYAN)]
    friends = "".join(" " + paint(FRIENDS[f][0], FRIENDS[f][1]) for f in st.get("friends", [])[:1])
    parts[0] += friends
    parts.append(paint(st["name"], GRAY) + " " + paint(hearts(st["love"], 3), PINK))
    if st["food"] < 20:
        parts.append(paint("hungry! `buddy feed`", GOLD))
    if gift_waiting(st):
        parts.append(paint("🎁 psst… run `buddy`", GOLD, bold=True))
    if info:
        model = (info.get("model") or {}).get("display_name")
        cwd = (info.get("workspace") or {}).get("current_dir") or info.get("cwd")
        extra = " · ".join(x for x in [model, os.path.basename(cwd) if cwd else None] if x)
        if extra:
            parts.append(paint(extra, DIM))
    return paint(" · ", DIM).join(parts)


def statusline():
    info = None
    if not sys.stdin.isatty():
        try:
            raw = sys.stdin.read()
            info = json.loads(raw) if raw.strip() else None
        except Exception:
            info = None
    global COLOR
    COLOR = not os.environ.get("NO_COLOR")
    st = load()
    if st["born"] is None:
        print(paint("( . )", WHITE) + paint("  an egg is waiting… run `buddy`", GRAY))
        return
    decay(st)
    save(st)
    print(statusline_text(st, info))


def hello():
    st = load()
    if st["born"] is None:
        print(paint("( . )", WHITE), paint("an egg appeared. run `buddy` to see what's inside", GRAY))
        return
    decay(st)
    save(st)
    hat = ""
    if st.get("hat") in HATS:
        hat = paint(HATS[st["hat"]][0], HATS[st["hat"]][1]) + " "
    col = buddy_color(st)
    frames = ["ᕕ(⌐■_■)ᕗ", "ᕕ(⌐■_■)ᕗ ♪", "┌(⌐■_■)┘ ♪♬", "└(⌐■_■)┐ ♬", "ᕕ( ᐛ )ᕗ hi!!"]
    if mood(st) == "sleepy":
        frames = ["( -_-) zz", "( -_-) zZ", "( o_o) huh?", "( ᐛ )ノ oh hi"]
    if mood(st) == "hungry":
        frames = ["(｡•́︿•̀｡)", "(｡•́︿•̀｡) snack?", "(｡•́︿•̀｡) `buddy feed` pls"]
    if sys.stdout.isatty():
        for f in frames[:-1]:
            sys.stdout.write("\r\033[K  " + hat + paint(f, col, True))
            sys.stdout.flush()
            time.sleep(0.22)
        sys.stdout.write("\r\033[K")
    line = "  " + hat + paint(frames[-1], col, True)
    if gift_waiting(st):
        line += "   " + paint("🎁 something showed up. run `buddy`", GOLD, True)
    print(line)


def care(what):
    st = load()
    decay(st)
    col = buddy_color(st)
    if what == "feed":
        st["food"] = min(100.0, st["food"] + 30)
        print(paint(FACE["nom"], col, True), paint("nom nom.  belly " + hearts(st["food"]), GOLD))
    else:
        st["love"] = min(100.0, st["love"] + 10)
        print(paint(FACE["love"], col, True), paint("♥  love " + hearts(st["love"]), PINK))
    save(st)


def stats():
    st = load()
    if st["born"] is None:
        print("no buddy yet! run `buddy`")
        return
    decay(st)
    save(st)
    col = buddy_color(st)
    print(paint(f"  {FACE[mood(st)]}  {st['name']}", col, True) + (paint("  ✨golden✨", GOLD) if st["shiny"] else ""))
    print(f"  born        {st['born']}")
    print(f"  days w/ you {st['days']}   streak {st['streak']} (best {st['best_streak']})   visits {st['visits']}")
    print(f"  love        {paint(hearts(st['love']), PINK)}")
    print(f"  belly       {paint(hearts(st['food']), GOLD)}")
    print(f"  up to       {activity()}   weather: {weather()}")
    nxt = [d for d in sorted(MILESTONES) if d > st["days"]]
    if nxt:
        print(paint(f"  something special happens on day {nxt[0]}…", DIM))


def stash():
    st = load()
    print(paint("  hats", GRAY))
    for h in st["hats"]:
        g, c, d = HATS[h]
        print("   ", paint(g, c), d, paint("(wearing)", DIM) if st["hat"] == h else "")
    if not st["hats"]:
        print(paint("    none yet", DIM))
    print(paint("  friends", GRAY))
    for f in st["friends"]:
        a, c, d = FRIENDS[f]
        print("   ", paint(a, c), d)
    if not st["friends"]:
        print(paint("    none yet", DIM))
    print(paint("  dances", GRAY))
    for tr in st["tricks"]:
        print("   ", TRICKS.get(tr, "the classic ᕕ ᕗ"))
    if st["fortunes"]:
        print(paint("  fortunes", GRAY))
        for d, f in st["fortunes"]:
            print("   ", paint(d, DIM), f)
    hidden = len(HATS) - len(st["hats"]) + len(FRIENDS) - len(st["friends"]) + len(TRICKS) - (len(st["tricks"]) - 1)
    print(paint(f"\n  {hidden} things still hidden…", DIM))


def wear(name):
    st = load()
    if name in ("none", "off"):
        st["hat"] = None
    elif name in st["hats"]:
        st["hat"] = name
    else:
        print(f"{st['name']} doesn't have that one yet. owned: {', '.join(st['hats']) or 'nothing yet'}")
        return
    save(st)
    print(paint("✓", GREEN), "looking good")


# ── install ──────────────────────────────────────────────────────────────────
def ask(q):
    try:
        return input(q + " [Y/n] ").strip().lower() in ("", "y", "yes")
    except EOFError:
        return False


def install():
    src = os.path.abspath(__file__)
    bindir = os.path.expanduser("~/.local/bin")
    dest = os.path.join(bindir, "buddy")
    os.makedirs(bindir, exist_ok=True)
    if src != dest:
        shutil.copyfile(src, dest)
    os.chmod(dest, 0o755)
    print(paint("✓", GREEN), f"installed to {dest}")

    shell = os.path.basename(os.environ.get("SHELL", ""))
    rc = {"zsh": "~/.zshrc", "bash": "~/.bashrc", "fish": "~/.config/fish/config.fish"}.get(shell)
    if rc:
        rc = os.path.expanduser(rc)
        existing = open(rc).read() if os.path.exists(rc) else ""
        lines = []
        on_path = bindir in os.environ.get("PATH", "").split(os.pathsep)
        if not on_path and ".local/bin" not in existing:
            lines.append('set -gx PATH $HOME/.local/bin $PATH' if shell == "fish" else 'export PATH="$HOME/.local/bin:$PATH"')
        if "buddy hello" not in existing and ask(f"say hi from buddy every time you open a terminal? (adds a line to {rc})"):
            lines.append("status is-interactive; and buddy hello" if shell == "fish" else "[ -t 1 ] && command -v buddy >/dev/null && buddy hello")
        if lines:
            os.makedirs(os.path.dirname(rc), exist_ok=True)
            with open(rc, "a") as f:
                f.write("\n# buddy ᕕ(⌐■_■)ᕗ\n" + "\n".join(lines) + "\n")
            print(paint("✓", GREEN), f"updated {rc}")

    settings = os.path.expanduser("~/.claude/settings.json")
    if ask("put buddy in your Claude Code status line?"):
        data = {}
        if os.path.exists(settings):
            try:
                data = json.load(open(settings))
            except json.JSONDecodeError:
                print(paint("!", RED), f"couldn't read {settings}; left it alone")
                data = None
        if data is not None:
            old = data.get("statusLine")
            if old and "buddy" not in json.dumps(old) and not ask(f"you already have a status line ({old.get('command', old)}). replace it?"):
                pass
            else:
                data["statusLine"] = {"type": "command", "command": f"{dest} statusline", "padding": 0}
                os.makedirs(os.path.dirname(settings), exist_ok=True)
                if os.path.exists(settings):
                    shutil.copyfile(settings, settings + ".before-buddy")
                with open(settings, "w") as f:
                    json.dump(data, f, indent=2)
                print(paint("✓", GREEN), f"Claude Code status line set (backup at {settings}.before-buddy)")

    print()
    print(paint("  ᕕ(⌐■_■)ᕗ ♪♬  all set! open a new terminal, then run: buddy", ORANGE, True))


def main(argv):
    cmd = argv[1] if len(argv) > 1 else ""
    if cmd in ("", "play", "hang"):
        hang_out()
    elif cmd == "hello":
        hello()
    elif cmd == "statusline":
        statusline()
    elif cmd in ("feed", "pet"):
        care(cmd)
    elif cmd == "name" and len(argv) > 2:
        st = load()
        st["name"] = " ".join(argv[2:])[:20]
        save(st)
        print(paint(FACE["wow"], ORANGE, True), f"{st['name']}! i love it")
    elif cmd == "stats":
        stats()
    elif cmd in ("stash", "collection"):
        stash()
    elif cmd == "wear" and len(argv) > 2:
        wear(argv[2])
    elif cmd == "install":
        install()
    elif cmd in ("-v", "--version", "version"):
        print("buddy", VERSION)
    else:
        print(__doc__.strip())


if __name__ == "__main__":
    try:
        main(sys.argv)
    except KeyboardInterrupt:
        sys.stdout.write("\033[0m\033[?25h\n")
