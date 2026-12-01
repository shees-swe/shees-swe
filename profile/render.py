#!/usr/bin/env python3
"""
Animated GitHub profile README renderer for Muhammad Shees (shees-swe).

Generates every SVG card in profile/cards/ from live GitHub data
(GraphQL when GITHUB_TOKEN is set) or the baked snapshot in
profile/data.json. All cards are self-contained: fonts subset with
fontTools and embedded as base64 WOFF, brand logos from
profile/icons.json (simple-icons path data), no JavaScript, CSS
keyframes + SMIL only, animations off under prefers-reduced-motion.
Set STATIC=1 to render final frames (used for visual QA screenshots).
"""
import base64
import io
import json
import math
import os
import re
import sys
import urllib.request
from datetime import date, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROFILE = os.path.join(ROOT, "profile")
CARDS = os.path.join(PROFILE, "cards")
STATIC = os.environ.get("STATIC") == "1"

# ---------------------------------------------------------------- config
USERNAME = "shees-swe"
NAME = "Muhammad Shees"
LOCATION = "Karachi, Pakistan"
COLLEGE = "Aptech ADSE '23–'26 · Virtual University BSSE '25–"
LEARNING = "Learning: QA automation with Playwright + system design"
TAGLINE = "Built end to end. Owned end to end."
ROLES = [
    "Full-Stack Developer",
    "React + Node.js Developer",
    "Building EduPredict & EventSphere",
    "Open to Junior Dev Roles",
]
CHAT = [
    ("q", "What do you build?"),
    ("a", "Full-stack web apps — React frontends, Node and Flask backends."),
    ("q", "Your best project?"),
    ("a", "EduPredict — predicts student dropout risk with ML."),
    ("q", "What else?"),
    ("a", "EventSphere, an expo platform with atomic booth booking."),
    ("q", "Your edge?"),
    ("a", "I verify everything live before I ship it."),
]
# (label, simple-icons slug or None for a hand-drawn glyph)
RING_FRONTEND = [
    ("React", "react"), ("TypeScript", "typescript"), ("JavaScript", "javascript"),
    ("HTML5", "html5"), ("CSS3", "css3"), ("Tailwind CSS", "tailwindcss"),
    ("Vite", "vite"), ("Three.js", "threedotjs"), ("Flutter", "flutter"),
    ("Dart", "dart"), ("React Router", "reactrouter"), ("Axios", "axios"),
]
RING_BACKEND = [
    ("Node.js", "nodedotjs"), ("Express", "express"), ("Python", "python"),
    ("Flask", "flask"), ("MongoDB", "mongodb"), ("Mongoose", "mongoose"),
    ("MySQL", "mysql"), ("SQLite", "sqlite"), ("JWT", "jsonwebtokens"),
    ("PySpark", "apachespark"), ("REST APIs", None), ("Socket.io", "socketdotio"),
]
RING_TOOLS = [
    ("Git", "git"), ("GitHub", "github"), ("GitHub Actions", "githubactions"),
    ("VS Code", "visualstudiocode"), ("npm", "npm"), ("Postman", "postman"),
    ("Vercel", "vercel"), ("Render", "render"), ("Linux", "linux"),
    ("Claude Code", "claude"), ("Cursor", "cursor"), ("Canva", "canva"),
]
ORBIT = ["react", "nodedotjs", "typescript", "python", "mongodb", "flutter", "github", "threedotjs"]
PROJECTS = [
    {
        "name": "edupredict", "color": "tangerine",
        "desc": "Student dropout-risk prediction and academic analytics for teachers and admins.",
        "lang": "JavaScript", "lang_color": "#F1E05A", "stars": 6,
        "tech": [("React", "react"), ("Flask", "flask"), ("MongoDB", "mongodb"), ("PySpark", "apachespark")],
        "url": "https://github.com/shees-swe/edupredict",
    },
    {
        "name": "eventsphere", "color": "sage",
        "desc": "Expo and trade-show platform with atomic booth booking and approvals.",
        "lang": "JavaScript", "lang_color": "#F1E05A", "stars": 3,
        "tech": [("React", "react"), ("Node.js", "nodedotjs"), ("Express", "express"), ("MongoDB", "mongodb")],
        "url": "https://github.com/shees-swe/eventsphere",
    },
    {
        "name": "sustainable-living-app", "color": "blush",
        "desc": "Offline-first eco habit tracker with 41 screens, built in Flutter.",
        "lang": "Dart", "lang_color": "#00B4AB", "stars": 1,
        "tech": [("Flutter", "flutter"), ("Dart", "dart"), ("SQLite", "sqlite")],
        "url": "https://github.com/shees-swe/sustainable-living-app",
    },
    {
        "name": "shees-swe.github.io", "color": "butter",
        "desc": "3D portfolio with a WebGPU hero and an orange concave navbar.",
        "lang": "TypeScript", "lang_color": "#3178C6", "stars": 6,
        "tech": [("React", "react"), ("Vite", "vite"), ("WebGPU", "webgpu")],
        "url": "https://shees-swe.github.io",
    },
]
LINKS = [
    ("GitHub", "github", "https://github.com/shees-swe", "#F3EEE6"),
    ("LinkedIn", "linkedin", "https://www.linkedin.com/in/muhammad-shees-dev", "#4DA3E8"),
    ("Portfolio", None, "https://shees-swe.github.io", "#FF8A3D"),          # globe glyph
    ("Instagram", "instagram", "https://www.instagram.com/shees.swe", "#FF6FA5"),
    ("Email", "gmail", "mailto:shees.swe@gmail.com", "#FF8A3D"),
    ("EduPredict", None, "https://edupredict-blue.vercel.app", "#FFD45C"),  # grad-cap glyph
    ("EventSphere", None, "https://eventsphere-frontend-eight.vercel.app", "#8FD694"),  # calendar glyph
]
# SAMPLE competitive-programming numbers — PLACEHOLDERS ONLY.
# Muhammad's real counts are unknown; replace these with real values.
CP_SAMPLE = [
    {"platform": "LeetCode", "slug": "leetcode", "color": "tangerine",
     "big": "120", "big_label": "problems solved", "sub": "Rating 1450 · E 60 · M 45 · H 15",
     "bar_pct": 0.40, "bar_label": "120 / 300 goal"},
    {"platform": "CodeChef", "slug": "codechef", "color": "blush",
     "big": "1520", "big_label": "rating", "sub": "85 problems · 2-star coder",
     "bar_pct": 0.55, "bar_label": "1520 / 1800 goal"},
    {"platform": "GeeksforGeeks", "slug": "geeksforgeeks", "color": "sage",
     "big": "95", "big_label": "problems solved", "sub": "Coding score 320 · POTD streak 12",
     "bar_pct": 0.32, "bar_label": "95 / 300 goal"},
    {"platform": "HackerRank", "slug": "hackerrank", "color": "butter",
     "big": "6", "big_label": "badges earned", "sub": "Problem Solving 5★ · Python 4★",
     "bar_pct": 0.60, "bar_label": "6 / 10 goal"},
]
FOOTER_LINE = "Thanks for stopping by — let's build something that scales."

# ---------------------------------------------------------------- palette
BG = "#0F1012"
BORDER = "#26292E"
INK = "#F3EEE6"
MUTED = "#A29C94"
TANGERINE = "#FF8A3D"
BUTTER = "#FFD45C"
SAGE = "#8FD694"
BLUSH = "#FF9EB1"
ACCENTS = {"tangerine": TANGERINE, "butter": BUTTER, "sage": SAGE, "blush": BLUSH}
HEAT = ["#1C1E22", "#2E4429", "#4C7A38", "#8FD694", "#FFD45C", "#FF8A3D"]
DARK_TEXT = "#1C130A"
W = 1280
W2 = 630
RADIUS = 18

# ---------------------------------------------------------------- fonts
from fontTools.ttLib import TTFont
from fontTools import subset as ft_subset

FONT_FILES = {
    ("BG", 500): "bricolage-grotesque-latin-500-normal.woff2",
    ("BG", 700): "bricolage-grotesque-latin-700-normal.woff2",
    ("BG", 800): "bricolage-grotesque-latin-800-normal.woff2",
    ("FM", 400): "fragment-mono-latin-400-normal.woff2",
}
_fonts = {}
for key, fname in FONT_FILES.items():
    path = os.path.join(PROFILE, "fonts", fname)
    if os.path.exists(path):
        _fonts[key] = TTFont(path)
    else:
        # Binary woff2 cannot be pushed through every git route; the repo
        # carries base64 text copies instead, decoded here.
        with open(path + ".b64", "rb") as fh:
            _fonts[key] = TTFont(io.BytesIO(base64.b64decode(fh.read())))

def _advance(font, ch):
    cmap = font.getBestCmap()
    glyf = cmap.get(ord(ch))
    if glyf is None:
        glyf = cmap.get(ord("?"), ".notdef")
    return font["hmtx"][glyf][0]

def text_width(s, fam="BG", weight=500, size=16):
    f = _fonts[(fam, weight)]
    upem = f["head"].unitsPerEm
    return sum(_advance(f, c) for c in s) / upem * size

def mono_char_width(size):
    return text_width("M", "FM", 400, size)

def font_css(chars_by_font):
    """Subset each used font to the card's characters; return @font-face CSS."""
    out = []
    for (fam, weight), chars in sorted(chars_by_font.items()):
        if not chars:
            continue
        src = _fonts[(fam, weight)]
        opts = ft_subset.Options(flavor="woff")
        opts.with_zopfli = False
        sub = ft_subset.Subsetter(options=opts)
        sub.populate(text="".join(sorted(chars)))
        font_copy = TTFont(io.BytesIO(_font_bytes(src)))
        sub.subset(font_copy)
        buf = io.BytesIO()
        font_copy.flavor = "woff"
        font_copy.save(buf)
        b64 = base64.b64encode(buf.getvalue()).decode()
        name = "Bricolage Grotesque" if fam == "BG" else "Fragment Mono"
        out.append(
            f"@font-face{{font-family:'{name}';font-weight:{weight};"
            f"src:url(data:font/woff;base64,{b64}) format('woff');}}"
        )
    return "".join(out)

_font_bytes_cache = {}
def _font_bytes(font):
    key = id(font)
    if key not in _font_bytes_cache:
        buf = io.BytesIO()
        font.save(buf)
        _font_bytes_cache[key] = buf.getvalue()
    return _font_bytes_cache[key]

# ---------------------------------------------------------------- helpers
def esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))

def fnum(v):
    return f"{v:.1f}".rstrip("0").rstrip(".") if isinstance(v, float) else str(v)

def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))

def shade(h, factor):
    """factor <1 darkens, >1 lightens toward white."""
    r, g, b = hex_rgb(h)
    if factor < 1:
        r, g, b = int(r*factor), int(g*factor), int(b*factor)
    else:
        t = factor - 1
        r = int(r + (255-r)*t); g = int(g + (255-g)*t); b = int(b + (255-b)*t)
    return f"#{r:02X}{g:02X}{b:02X}"

def luminance(h):
    r, g, b = [c/255 for c in hex_rgb(h)]
    return 0.2126*r + 0.7152*g + 0.0722*b

def brand_color_for_ball(hexcolor):
    """Darken very light brand colours so they read on the cream ball."""
    if luminance(hexcolor) > 0.62:
        return shade(hexcolor, 0.55)
    return hexcolor

ICONS = json.load(open(os.path.join(PROFILE, "icons.json")))

def icon_path(slug, x, y, size, fill, opacity=1.0, extra=""):
    """Place a simple-icons path (24x24 viewBox) at x,y scaled to size."""
    d = ICONS[slug]["path"]
    s = size / 24.0
    return (f'<path d="{d}" fill="{fill}" opacity="{opacity}" '
            f'transform="translate({fnum(x)} {fnum(y)}) scale({fnum(s)})" {extra}/>')

def icon_centered(slug, cx, cy, size, fill, opacity=1.0, extra=""):
    return icon_path(slug, cx - size/2, cy - size/2, size, fill, opacity, extra)

class Card:
    """Collects body + used font chars, then assembles the SVG."""
    def __init__(self, width, height, title):
        self.w, self.h, self.title = width, height, title
        self.body = []
        self.defs = []
        self.css = []
        self.chars = {}  # (fam, weight) -> set of chars

    def add(self, s):
        self.body.append(s)

    def defn(self, s):
        self.defs.append(s)

    def style(self, s):
        self.css.append(s)

    def text(self, x, y, s, fam="BG", weight=500, size=16, fill=INK,
             anchor="start", ls=None, cls=None, opacity=None, extra=""):
        self.chars.setdefault((fam, weight), set()).update(s)
        name = "Bricolage Grotesque" if fam == "BG" else "Fragment Mono"
        a = f' x="{fnum(x)}" y="{fnum(y)}" font-family="{name}" font-weight="{weight}" font-size="{fnum(size)}" fill="{fill}" text-anchor="{anchor}"'
        if ls is not None:
            a += f' letter-spacing="{fnum(ls)}"'
        if cls:
            a += f' class="{cls}"'
        if opacity is not None:
            a += f' opacity="{opacity}"'
        self.body.append(f"<text{a} {extra}>{esc(s)}</text>")

    def render(self):
        css = font_css(self.chars)
        css += "".join(self.css)
        css += "@media (prefers-reduced-motion: reduce){*{animation:none!important}}"
        if STATIC:
            css += "*{animation:none!important}"
        defs = "".join(self.defs)
        body = "".join(self.body)
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
            f'viewBox="0 0 {self.w} {self.h}" role="img" aria-label="{esc(self.title)}">'
            f"<title>{esc(self.title)}</title>"
            f"<style>{css}</style>"
            f"<defs>{defs}</defs>"
            f'<rect x="0.5" y="0.5" width="{self.w-1}" height="{self.h-1}" rx="{RADIUS}" '
            f'fill="{BG}" stroke="{BORDER}"/>'
            f"{body}</svg>"
        )

def wrap_text(s, fam, weight, size, max_w):
    words = s.split()
    lines, cur = [], ""
    for wd in words:
        trial = (cur + " " + wd).strip()
        if text_width(trial, fam, weight, size) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = wd
    if cur:
        lines.append(cur)
    return lines

def card_title(card, x, y, title, subtitle=None, accent=TANGERINE):
    card.add(f'<rect x="{fnum(x)}" y="{fnum(y-16)}" width="5" height="26" rx="2.5" fill="{accent}"/>')
    card.text(x+16, y+4, title, "BG", 800, 27, INK)
    if subtitle:
        card.text(x+16, y+30, subtitle, "FM", 400, 13.5, MUTED)

# ---------------------------------------------------------------- data
def load_snapshot():
    return json.load(open(os.path.join(PROFILE, "data.json")))

def graphql(query, token):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json",
                 "User-Agent": "shees-readme-renderer"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

def fetch_live(token):
    """Fetch fresh data via GraphQL; returns snapshot-shaped dict or None."""
    q = """
    query {
      viewer {
        login name avatarUrl createdAt
        followers { totalCount }
        repositories(ownerAffiliations: OWNER, first: 100, isFork: false) {
          totalCount
          nodes {
            stargazerCount forkCount
            languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
              edges { size node { name } }
            }
          }
        }
        repositoriesContributedTo(first: 1, contributionTypes: [COMMIT, PULL_REQUEST, ISSUE]) { totalCount }
        contributionsCollection {
          totalCommitContributions
          totalPullRequestContributions
          totalIssueContributions
          totalPullRequestReviewContributions
          restrictedContributionsCount
          contributionCalendar {
            totalContributions
            weeks { contributionDays { date contributionCount contributionLevel } }
          }
        }
      }
    }"""
    try:
        d = graphql(q, token)["data"]["viewer"]
    except Exception as e:
        print(f"GraphQL fetch failed ({e}); falling back to snapshot", file=sys.stderr)
        return None
    repos = d["repositories"]["nodes"]
    langs = {}
    for r in repos:
        for e in r["languages"]["edges"]:
            langs[e["node"]["name"]] = langs.get(e["node"]["name"], 0) + e["size"]
    cc = d["contributionsCollection"]
    cal = cc["contributionCalendar"]
    weeks, weekly = [], []
    lvl_map = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2,
               "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}
    flat = []
    for w in cal["weeks"]:
        col = []
        for day in w["contributionDays"]:
            c = {"date": day["date"], "count": day["contributionCount"],
                 "level": lvl_map.get(day["contributionLevel"], 0)}
            col.append(c)
            flat.append(c)
        weeks.append(col)
        weekly.append(sum(c["count"] for c in col))
    # streaks
    def parse(s):
        y, m, dd = map(int, s.split("-"))
        return date(y, m, dd)
    active = {parse(c["date"]) for c in flat if c["count"] > 0}
    best = (0, None, None)
    run, run_start = 0, None
    d0, d1 = parse(flat[0]["date"]), parse(flat[-1]["date"])
    dd = d0
    while dd <= d1:
        if dd in active:
            if run == 0:
                run_start = dd
            run += 1
            if run > best[0]:
                best = (run, run_start, dd)
        else:
            run = 0
        dd += timedelta(days=1)
    cs, dd = 0, d1
    if dd not in active:
        dd -= timedelta(days=1)
    cs_end = dd
    while dd in active:
        cs += 1
        dd -= timedelta(days=1)
    busiest = max(flat, key=lambda c: c["count"])
    created = parse(d["createdAt"][:10])
    snap = {
        "fetched_at": date.today().isoformat(),
        "source": "GitHub GraphQL API (live)",
        "login": d["login"], "name": d["name"] or NAME,
        "avatar_url": d["avatarUrl"],
        "followers": d["followers"]["totalCount"],
        "public_repos": d["repositories"]["totalCount"],
        "created_at": d["createdAt"],
        "account_age_days": (date.today() - created).days,
        "total_stars": sum(r["stargazerCount"] for r in repos),
        "total_forks": sum(r["forkCount"] for r in repos),
        "total_commits": cc["totalCommitContributions"] + cc["restrictedContributionsCount"],
        "total_prs": cc["totalPullRequestContributions"],
        "merged_prs": cc["totalPullRequestContributions"],
        "total_issues": cc["totalIssueContributions"],
        "contributed_to": d["repositoriesContributedTo"]["totalCount"],
        "languages_bytes": langs,
        "contributions": {
            "total_last_year": cal["totalContributions"],
            "weeks": weeks, "weekly_totals": weekly,
            "longest_streak": {"n": best[0], "start": str(best[1]), "end": str(best[2])},
            "current_streak": {"n": cs, "start": str(cs_end - timedelta(days=max(cs-1, 0))), "end": str(cs_end)},
            "busiest_day": {"date": busiest["date"], "count": busiest["count"]},
            "first_date": flat[0]["date"], "last_date": flat[-1]["date"],
            "last60": [[c["date"], c["count"]] for c in flat[-60:]],
        },
        "achievements": scrape_achievements(),
    }
    return snap

def scrape_achievements():
    try:
        req = urllib.request.Request(
            f"https://github.com/{USERNAME}?tab=achievements",
            headers={"User-Agent": "Mozilla/5.0"})
        h = urllib.request.urlopen(req, timeout=20).read().decode("utf-8", "ignore")
        blocks = re.findall(r'alt="Achievement: ([^"]+)"[^>]*>(.*?)</a>', h, re.S)
        seen = {}
        for name, rest in blocks:
            tm = re.search(r">\s*(x\d)\s*<", rest)
            seen[name] = tm.group(1) if tm else None
        if seen:
            return [{"name": k, "tier": v} for k, v in seen.items()]
    except Exception:
        pass
    return load_snapshot().get("achievements", [])

def load_data():
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        live = fetch_live(token)
        if live:
            return live
    return load_snapshot()

# ---------------------------------------------------------------- avatar
def load_avatar(data):
    """Return (PIL image, base64 jpeg data-uri at display size)."""
    from PIL import Image, ImageFilter
    local = os.path.join(ROOT, "data", "avatar.png")
    img = None
    if os.path.exists(local):
        img = Image.open(local).convert("RGB")
    else:
        try:
            req = urllib.request.Request(data["avatar_url"],
                                         headers={"User-Agent": "shees-readme-renderer"})
            raw = urllib.request.urlopen(req, timeout=20).read()
            img = Image.open(io.BytesIO(raw)).convert("RGB")
        except Exception:
            img = Image.new("RGB", (300, 300), (38, 41, 46))
    # square crop + upscale for crisp embed
    side = min(img.size)
    img = img.crop(((img.size[0]-side)//2, (img.size[1]-side)//2,
                    (img.size[0]+side)//2, (img.size[1]+side)//2))
    big = img.resize((320, 320), Image.LANCZOS).filter(ImageFilter.UnsharpMask(2, 60, 3))
    buf = io.BytesIO()
    big.save(buf, "JPEG", quality=86)
    uri = "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()
    return img, uri

# ---------------------------------------------------------------- glyphs
def glyph(name, cx, cy, size, color):
    """Small hand-drawn icons, drawn in a 24x24 box centred at cx,cy."""
    s = size / 24.0
    g = []
    if name == "pin":
        g.append('<path d="M12 2.5c-3.6 0-6.5 2.9-6.5 6.4 0 4.8 6.5 12.6 6.5 12.6s6.5-7.8 6.5-12.6C18.5 5.4 15.6 2.5 12 2.5zm0 8.9a2.5 2.5 0 1 1 0-5 2.5 2.5 0 0 1 0 5z"/>')
    elif name == "cap":
        g.append('<path d="M12 4 1.5 9.2 12 14.4l8.5-4.2v5.1h2V9.2L12 4zM5.5 12.3v4.4c0 1.7 2.9 3 6.5 3s6.5-1.3 6.5-3v-4.4L12 15.5 5.5 12.3z"/>')
    elif name == "book":
        g.append('<path d="M4 3.5h13.5A2.5 2.5 0 0 1 20 6v14.5H6.5A2.5 2.5 0 0 1 4 18V3.5zm2.5 14h11V6h-11v11.5z" fill-rule="evenodd"/>')
        g.append('<path d="M8 9h7v1.8H8zM8 12.4h5V14H8z"/>')
    elif name == "globe":
        g.append('<path d="M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20zm6.9 6h-3.2a15.6 15.6 0 0 0-1.4-3.4A8 8 0 0 1 18.9 8zM12 4.1c.9 1 1.8 2.4 2.4 3.9H9.6C10.2 6.5 11.1 5.1 12 4.1zM4.6 13a8.2 8.2 0 0 1-.1-2h3.3c.1.7.2 1.3.4 2H4.6zm.5-4h3.1c-.1-.6-.2-1.3-.2-2H4.7c0 .7.1 1.4.4 2zm5.1 10.9c-.9-1-1.8-2.4-2.4-3.9h4.8c-.6 1.5-1.5 2.9-2.4 3.9zm-2.9-5.9a13.8 13.8 0 0 1-.6-3h11.6c-.1 1-.3 2-.6 3H7.3zm7 5.3c.6-1 1.1-2.1 1.4-3.3h3.2a8 8 0 0 1-4.6 3.3zm3.3-5.3c.2-.7.3-1.3.4-2h3.3c0 .7-.1 1.3-.3 2h-3.4z" fill-rule="evenodd"/>')
    elif name == "calendar":
        g.append('<path d="M5 3h2v2h10V3h2v2h3v16H2V5h3V3zm15 6H4v10h16V9zM7 12h3v3H7zm5 0h3v3h-3z"/>')
    elif name == "rest":
        g.append('<path d="M8.6 3.4C6.4 3.4 5 5 5 7.3v3.2c0 1-.5 1.5-1.5 1.5H3v2h.5c1 0 1.5.5 1.5 1.5v3.2c0 2.3 1.4 3.9 3.6 3.9h1.1v-2.1H8.4c-1 0-1.4-.7-1.4-1.8v-3.1c0-1.4-.7-2.4-2-2.6 1.3-.2 2-1.2 2-2.6V7.3c0-1.1.4-1.8 1.4-1.8h1.3V3.4H8.6zm6.8 0h-1.1v2.1h1.3c1 0 1.4.7 1.4 1.8v3.1c0 1.4.7 2.4 2 2.6-1.3.2-2 1.2-2 2.6v3.1c0 1.1-.4 1.8-1.4 1.8h-1.3v2.1h1.1c2.2 0 3.6-1.6 3.6-3.9v-3.2c0-1 .5-1.5 1.5-1.5h.5v-2h-.5c-1 0-1.5-.5-1.5-1.5V7.3c0-2.3-1.4-3.9-3.6-3.9z"/>')
    elif name == "star":
        g.append('<path d="M12 2.6l2.9 6 6.6.9-4.8 4.6 1.2 6.5L12 17.5l-5.9 3.1 1.2-6.5L2.5 9.5l6.6-.9z"/>')
    elif name == "flame":
        g.append('<path d="M12 1.8c.6 3.2-.8 5-2.2 6.7C8.4 10.2 7 11.9 7 14.2A5.2 5.2 0 0 0 12.2 19.4 5.3 5.3 0 0 0 17.4 14c0-1.6-.6-2.9-1.4-4.1-.5 1-1.1 1.7-2 2.2.4-3.4-.6-7.3-2-10.3zM12.2 21.4A7.2 7.2 0 0 1 5 14.2c0-3.1 1.8-5.4 3.3-7.2C9.8 5.2 11 3.6 10.6.8c3.9 3.4 5.2 7 4.9 10.1.9-.6 1.6-1.6 2.1-2.9 1.2 1.6 1.8 3.6 1.8 6a7.2 7.2 0 0 1-7.2 7.4z"/>')
    inner = "".join(g)
    return (f'<g transform="translate({fnum(cx-size/2)} {fnum(cy-size/2)}) scale({fnum(s)})" '
            f'fill="{color}">{inner}</g>')

def glyph_rest_ball(cx, cy, size, color):
    return glyph("rest", cx, cy, size, color)

# ---------------------------------------------------------------- header
def heat_for_weekly(total, wmax):
    if total <= 0:
        return HEAT[0]
    r = total / max(wmax, 1)
    if r < 0.08:
        return HEAT[1]
    if r < 0.3:
        return HEAT[2]
    if r < 0.6:
        return HEAT[3]
    if r < 0.85:
        return HEAT[4]
    return HEAT[5]

def card_header(data, avatar_img, avatar_uri):
    H = 560
    card = Card(W, H, f"{NAME} — GitHub profile header")
    cx, cy = 262, 272
    R = 104          # photo radius
    contrib = data["contributions"]
    weekly = contrib["weekly_totals"][-52:]
    wmax = max(weekly) if weekly else 1

    # defs: circle clip, gradients
    card.defn(f'<clipPath id="avclip"><circle cx="{cx}" cy="{cy}" r="{R}"/></clipPath>')
    card.defn(f'<linearGradient id="scan" x1="0" y1="0" x2="1" y2="0">'
              f'<stop offset="0" stop-color="#FFFFFF" stop-opacity="0"/>'
              f'<stop offset="0.5" stop-color="#FFFFFF" stop-opacity="0.35"/>'
              f'<stop offset="1" stop-color="#FFFFFF" stop-opacity="0"/></linearGradient>')
    card.defn(f'<radialGradient id="haloglow" cx="0.5" cy="0.5" r="0.5">'
              f'<stop offset="0.62" stop-color="{TANGERINE}" stop-opacity="0.10"/>'
              f'<stop offset="1" stop-color="{TANGERINE}" stop-opacity="0"/></radialGradient>')

    card.add(f'<circle cx="{cx}" cy="{cy}" r="215" fill="url(#haloglow)"/>')

    # ---- halo: 52 radial bars of weekly contributions
    bars = []
    for i, tot in enumerate(weekly):
        ang = -90 + i * (360 / 52)
        rad = math.radians(ang)
        r1 = 128
        r2 = r1 + 6 + 34 * (tot / wmax if wmax else 0)
        x1, y1 = cx + r1*math.cos(rad), cy + r1*math.sin(rad)
        x2, y2 = cx + r2*math.cos(rad), cy + r2*math.sin(rad)
        col = heat_for_weekly(tot, wmax)
        delay = -(i * 0.09)
        bars.append(f'<line x1="{fnum(x1)}" y1="{fnum(y1)}" x2="{fnum(x2)}" y2="{fnum(y2)}" '
                    f'stroke="{col}" stroke-width="4.5" stroke-linecap="round" class="halobar" '
                    f'style="animation-delay:{fnum(delay)}s"/>')
    card.add("".join(bars))
    card.style(".halobar{animation:haloPulse 3.6s ease-in-out infinite}"
               "@keyframes haloPulse{0%,100%{opacity:.55}50%{opacity:1}}")

    # ---- orbit: dashed circle + 8 logos
    orbit_r = 196
    card.add(f'<circle cx="{cx}" cy="{cy}" r="{orbit_r}" fill="none" stroke="{BORDER}" '
             f'stroke-width="1.5" stroke-dasharray="3 7"/>')
    orb = []
    for i, slug in enumerate(ORBIT):
        ang = math.radians(i * 45)
        ox, oy = cx + orbit_r*math.cos(ang), cy + orbit_r*math.sin(ang)
        hexcol = ICONS[slug]["hex"]
        if luminance(hexcol) < 0.12:
            hexcol = "#E8E2D6"
        orb.append(f'<g transform="translate({fnum(ox)} {fnum(oy)})">'
                   f'<g class="orbitCounter"><circle r="21" fill="#17181C" stroke="{BORDER}"/>'
                   f'{icon_centered(slug, 0, 0, 24, hexcol)}</g></g>')
    card.add(f'<g class="orbitSpin" style="transform-origin:{cx}px {cy}px">{"".join(orb)}</g>')
    card.style(".orbitSpin{animation:spin 46s linear infinite}"
               ".orbitCounter{animation:spinRev 46s linear infinite}"
               "@keyframes spin{to{transform:rotate(360deg)}}"
               "@keyframes spinRev{to{transform:rotate(-360deg)}}")

    # ---- spinning gradient ring (3 arcs)
    ring_r = R + 9
    circ = 2 * math.pi * ring_r
    seg = circ / 3
    arcs = []
    for i, col in enumerate([TANGERINE, BUTTER, SAGE]):
        arcs.append(f'<circle cx="{cx}" cy="{cy}" r="{ring_r}" fill="none" stroke="{col}" '
                    f'stroke-width="3.5" stroke-linecap="round" '
                    f'stroke-dasharray="{fnum(seg-14)} {fnum(circ-seg+14)}" '
                    f'stroke-dashoffset="{fnum(-i*seg)}"/>')
    card.add(f'<circle cx="{cx}" cy="{cy}" r="{ring_r}" fill="none" stroke="{BORDER}" stroke-width="3.5"/>')
    card.add(f'<g class="ringSpin" style="transform-origin:{cx}px {cy}px">{"".join(arcs)}</g>')
    card.style(".ringSpin{animation:spin 26s linear infinite}")

    # ---- avatar tiles + photo
    from PIL import Image
    grid = 26
    tile = (2 * R) / grid
    small = avatar_img.resize((grid, grid), Image.BOX)
    px = small.load()
    tiles = []
    import random
    rng = random.Random(42)
    for gy in range(grid):
        for gx in range(grid):
            tx = cx - R + gx * tile
            ty = cy - R + gy * tile
            ccx, ccy = tx + tile/2, ty + tile/2
            if math.hypot(ccx-cx, ccy-cy) > R - tile*0.28:
                continue
            r, g, b = px[gx, gy]
            col = f"#{r:02X}{g:02X}{b:02X}"
            dist = math.hypot(ccx-cx, ccy-cy) / R
            bucket = min(11, int(dist * 12))
            dx = rng.uniform(-190, 190)
            dy = rng.uniform(-190, 190)
            rot = rng.uniform(-160, 160)
            tiles.append(
                f'<rect x="{fnum(tx)}" y="{fnum(ty)}" width="{fnum(tile+0.6)}" height="{fnum(tile+0.6)}" '
                f'fill="{col}" class="tile tb{bucket}" '
                f'style="--dx:{fnum(dx)}px;--dy:{fnum(dy)}px;--r:{fnum(rot)}deg;transform-origin:{fnum(ccx)}px {fnum(ccy)}px"/>')
    # bucket keyframes: assemble -> hold -> crossfade out -> back -> scatter -> hold
    kf = []
    for b in range(12):
        a0 = b * 0.85
        a1 = 9 + b * 0.85
        s0 = 79 + b * 0.85
        s1 = 88 + b * 0.85
        kf.append(
            f"@keyframes tileLife{b}{{"
            f"0%{{transform:translate(var(--dx),var(--dy)) rotate(var(--r)) scale(.35);opacity:0}}"
            f"{a0:.1f}%{{transform:translate(var(--dx),var(--dy)) rotate(var(--r)) scale(.35);opacity:0}}"
            f"{a1:.1f}%{{transform:none;opacity:1}}"
            f"27%{{transform:none;opacity:1}}"
            f"35%{{transform:none;opacity:0}}"
            f"72%{{transform:none;opacity:0}}"
            f"78%{{transform:none;opacity:1}}"
            f"{s0:.1f}%{{transform:none;opacity:1}}"
            f"{s1:.1f}%{{transform:translate(var(--dx),var(--dy)) rotate(var(--r)) scale(.35);opacity:0}}"
            f"100%{{transform:translate(var(--dx),var(--dy)) rotate(var(--r)) scale(.35);opacity:0}}}}"
            f".tb{b}{{animation:tileLife{b} 14s ease-in-out infinite}}")
    card.style("".join(kf))
    card.style("@keyframes photoLife{0%,27%{opacity:0}35%,72%{opacity:1}78%,100%{opacity:0}}"
               ".photo{animation:photoLife 14s ease-in-out infinite}"
               "@keyframes scanSweep{0%,36%{transform:translateX(-330px) skewX(-14deg);opacity:0}"
               "42%{opacity:1}56%{transform:translateX(330px) skewX(-14deg);opacity:1}"
               "60%,100%{transform:translateX(330px) skewX(-14deg);opacity:0}}"
               ".scan{animation:scanSweep 14s ease-in-out infinite}")
    card.add(f'<g clip-path="url(#avclip)">{"".join(tiles)}'
             f'<image href="{avatar_uri}" x="{cx-R}" y="{cy-R}" width="{2*R}" height="{2*R}" class="photo"/>'
             f'<rect x="{cx-70}" y="{cy-R-6}" width="140" height="{2*R+12}" fill="url(#scan)" class="scan"/>'
             f'</g>')
    card.add(f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="none" stroke="{BORDER}" stroke-width="1.5"/>')

    # ---- status bubble
    bx, by = cx + 66, cy + 84
    bw = text_width("Open to work", "FM", 400, 12.5) + 34
    card.add(f'<g class="statusBob"><rect x="{fnum(bx)}" y="{fnum(by)}" width="{fnum(bw)}" height="27" rx="13.5" '
             f'fill="#17181C" stroke="{BORDER}"/>'
             f'<circle cx="{fnum(bx+15)}" cy="{fnum(by+13.5)}" r="4.5" fill="{SAGE}" class="pulseDot"/></g>')
    card.text(bx+26, by+18, "Open to work", "FM", 400, 12.5, INK)
    card.style(".statusBob{animation:bob 3.2s ease-in-out infinite}"
               "@keyframes bob{0%,100%{transform:translateY(0)}50%{transform:translateY(-4px)}}"
               ".pulseDot{animation:pdot 1.8s ease-in-out infinite}"
               "@keyframes pdot{0%,100%{opacity:1}50%{opacity:.35}}")

    # ---- right side
    x0 = 560
    card.text(x0, 108, "~/github $ whoami", "FM", 400, 17, MUTED)
    # name
    card.text(x0, 176, NAME, "BG", 800, 70, INK)
    # typewriter
    tw_y = 224
    tw_size = 23
    cw = mono_char_width(tw_size)
    # build SMIL timeline
    total_ms = 0
    segments = []  # (role, start_ms, type_ms, hold_ms, del_ms)
    for role in ROLES:
        n = len(role)
        type_ms = n * 55
        hold_ms = 1400
        del_ms = n * 25
        pause_ms = 350
        segments.append((role, total_ms, type_ms, hold_ms, del_ms, pause_ms))
        total_ms += type_ms + hold_ms + del_ms + pause_ms
    dur = total_ms / 1000.0
    def frac(ms):
        return f"{ms/total_ms:.4f}"
    if STATIC:
        card.text(x0, tw_y, ROLES[0], "FM", 400, tw_size, TANGERINE)
        card.add(f'<rect x="{fnum(x0 + len(ROLES[0])*cw + 3)}" y="{tw_y-19}" width="{fnum(cw*0.92)}" height="24" fill="{TANGERINE}"/>')
    else:
        cursor_vals, cursor_times = [], []
        for role, start, type_ms, hold_ms, del_ms, pause_ms in segments:
            n = len(role)
            full = n * cw
            # role text with clip
            cid = f"tw{segments.index((role, start, type_ms, hold_ms, del_ms, pause_ms))}"
            vals, times = [], []
            # before start: width 0
            if start > 0:
                vals.append("0"); times.append(frac(0))
            vals.append("0"); times.append(frac(start))
            for i in range(1, n+1):
                vals.append(fnum(i*cw)); times.append(frac(start + i*55))
            vals.append(fnum(full)); times.append(frac(start + type_ms + hold_ms))
            for i in range(n-1, -1, -1):
                vals.append(fnum(i*cw)); times.append(frac(start + type_ms + hold_ms + (n-i)*25))
            vals.append("0"); times.append("1")
            # dedupe times (SMIL needs strictly increasing keyTimes)
            clean_v, clean_t = [], []
            for v, t in zip(vals, times):
                if clean_t and float(t) <= float(clean_t[-1]):
                    continue
                clean_v.append(v); clean_t.append(t)
            card.defn(f'<clipPath id="{cid}"><rect x="{x0}" y="{tw_y-26}" width="0" height="38">'
                      f'<animate attributeName="width" dur="{fnum(dur)}s" repeatCount="indefinite" '
                      f'calcMode="discrete" values="{";".join(clean_v)}" keyTimes="{";".join(clean_t)}"/>'
                      f'</rect></clipPath>')
            card.add(f'<g clip-path="url(#{cid})">')
            card.text(x0, tw_y, role, "FM", 400, tw_size, TANGERINE)
            card.add("</g>")
            # cursor timeline (x offset = visible width)
            if start > 0 and not cursor_vals:
                cursor_vals.append(fnum(x0+3)); cursor_times.append("0")
            cursor_vals.append(fnum(x0+3)); cursor_times.append(frac(start))
            for i in range(1, n+1):
                cursor_vals.append(fnum(x0+3+i*cw)); cursor_times.append(frac(start + i*55))
            cursor_vals.append(fnum(x0+3+full)); cursor_times.append(frac(start + type_ms + hold_ms))
            for i in range(n-1, -1, -1):
                cursor_vals.append(fnum(x0+3+i*cw)); cursor_times.append(frac(start + type_ms + hold_ms + (n-i)*25))
        cursor_vals.append(fnum(x0+3)); cursor_times.append("1")
        cv, ct = [], []
        for v, t in zip(cursor_vals, cursor_times):
            if ct and float(t) <= float(ct[-1]):
                continue
            cv.append(v); ct.append(t)
        card.add(f'<rect x="{fnum(x0+3)}" y="{tw_y-19}" width="{fnum(cw*0.92)}" height="24" fill="{TANGERINE}">'
                 f'<animate attributeName="x" dur="{fnum(dur)}s" repeatCount="indefinite" calcMode="discrete" '
                 f'values="{";".join(cv)}" keyTimes="{";".join(ct)}"/>'
                 f'<animate attributeName="opacity" dur="1.06s" repeatCount="indefinite" values="1;1;0;0" keyTimes="0;0.5;0.52;1"/>'
                 f'</rect>')
    # tagline
    card.text(x0, 262, TAGLINE, "BG", 500, 19, BUTTER)
    # info lines
    ly = 306
    card.add(glyph("pin", x0+9, ly-5, 17, TANGERINE))
    card.text(x0+28, ly, LOCATION, "BG", 500, 16.5, INK)
    ly += 34
    card.add(glyph("cap", x0+9, ly-5, 18, SAGE))
    card.text(x0+28, ly, COLLEGE, "BG", 500, 16.5, INK)
    ly += 34
    card.add(glyph("book", x0+9, ly-5, 17, BLUSH))
    card.text(x0+28, ly, LEARNING, "BG", 500, 16.5, INK)
    # stats row
    stats = [
        (str(data["followers"]), "followers"),
        (str(data["total_stars"]), "stars"),
        (str(data["public_repos"]), "repos"),
        (str(contrib["total_last_year"]), "contributions / yr"),
    ]
    sx = x0
    sy = 452
    card.add(f'<line x1="{x0}" y1="{sy-34}" x2="{W-40}" y2="{sy-34}" stroke="{BORDER}"/>')
    for i, (val, label) in enumerate(stats):
        card.text(sx, sy, val, "BG", 800, 34, INK, cls="fadeUp")
        card.text(sx, sy+24, label, "FM", 400, 12, MUTED)
        sx += 168
    card.style(".fadeUp{animation:fadeUp .9s ease both}"
               "@keyframes fadeUp{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}")
    return card.render()

# ---------------------------------------------------------------- about
def card_about(avatar_uri):
    # measure bubbles first
    pad = 44
    max_bw = 560
    fs = 17
    lh = 24
    bubbles = []
    for kind, txt in CHAT:
        lines = wrap_text(txt, "BG", 500, fs, max_bw - 36)
        bw = max(text_width(l, "BG", 500, fs) for l in lines) + 36
        bh = len(lines) * lh + 24
        bubbles.append((kind, lines, bw, bh))
    total_h = sum(b[3] + 14 for b in bubbles)
    H = int(96 + total_h + 30)
    card = Card(W, H, f"About {NAME}")
    # header
    card.add(f'<clipPath id="miniav"><circle cx="76" cy="52" r="22"/></clipPath>')
    card.add(f'<image href="{avatar_uri}" x="54" y="30" width="44" height="44" clip-path="url(#miniav)"/>')
    card.add(f'<circle cx="76" cy="52" r="22" fill="none" stroke="{BORDER}"/>')
    card.text(112, 50, NAME, "BG", 700, 19, INK)
    card.add(f'<circle cx="116" cy="66" r="4" fill="{SAGE}"/>')
    card.text(128, 70, "online · usually replies in a commit", "FM", 400, 12.5, MUTED)
    card.add(f'<line x1="40" y1="92" x2="{W-40}" y2="92" stroke="{BORDER}"/>')
    # bubbles
    y = 112
    kf = []
    cycle = 22.0
    for i, (kind, lines, bw, bh) in enumerate(bubbles):
        is_a = kind == "a"
        x = (W - pad - bw) if is_a else pad
        fill = TANGERINE if is_a else "#24262B"
        tcol = DARK_TEXT if is_a else INK
        t0 = i * 2.3 / cycle * 100          # typing starts
        t1 = t0 + 4.5                        # bubble appears
        t2 = 96.0
        kf.append(
            f"@keyframes bub{i}{{0%,{t0:.1f}%{{opacity:0;transform:translateY(10px) scale(.96)}}"
            f"{t1:.1f}%{{opacity:1;transform:none}}{t2}%{{opacity:1;transform:none}}"
            f"100%{{opacity:0;transform:translateY(6px)}}}}"
            f".bub{i}{{animation:bub{i} {cycle}s ease-in-out infinite;transform-origin:{fnum(x+bw/2)}px {fnum(y+bh/2)}px}}"
            f"@keyframes typ{i}{{0%,{t0:.1f}%{{opacity:0}}{t0+0.6:.1f}%{{opacity:1}}{t1:.1f}%{{opacity:1}}"
            f"{t1+0.8:.1f}%,100%{{opacity:0}}}}"
            f".typ{i}{{animation:typ{i} {cycle}s ease-in-out infinite}}")
        # typing indicator (3 dots) at bubble's leading edge
        tx = (x + bw - 52) if is_a else (x + 8)
        dots = "".join(
            f'<circle cx="{fnum(tx+10+j*13)}" cy="{fnum(y+bh/2)}" r="4" fill="{MUTED}" class="dot" '
            f'style="animation-delay:{j*0.16}s"/>' for j in range(3))
        card.add(f'<g class="typ{i}"><rect x="{fnum(tx-2)}" y="{fnum(y+bh/2-13)}" width="52" height="26" rx="13" '
                 f'fill="#24262B"/>{dots}</g>')
        # bubble
        r = 16
        tail = (f'<path d="M{fnum(x+bw-14)} {fnum(y+bh-2)} l10 8 l-16 -2 z" fill="{fill}"/>' if is_a
                else f'<path d="M{fnum(x+14)} {fnum(y+bh-2)} l-10 8 l16 -2 z" fill="{fill}"/>')
        card.add(f'<g class="bub{i}"><rect x="{fnum(x)}" y="{fnum(y)}" width="{fnum(bw)}" height="{fnum(bh)}" '
                 f'rx="{r}" fill="{fill}"/>{tail}</g>')
        # text (inside same animated group would be better; re-add text with same class)
        card.body.pop()
        texts = []
        for li, line in enumerate(lines):
            texts.append(("t", x+18, y+32+li*lh, line, tcol))
        card.add(f'<g class="bub{i}"><rect x="{fnum(x)}" y="{fnum(y)}" width="{fnum(bw)}" height="{fnum(bh)}" '
                 f'rx="{r}" fill="{fill}"/>{tail}')
        for _, tx2, ty2, line, tc in texts:
            card.text(tx2, ty2, line, "BG", 500, fs, tc)
        card.add("</g>")
        y += bh + 14
    kf.append(".dot{animation:dotB .9s ease-in-out infinite}"
              "@keyframes dotB{0%,100%{transform:translateY(0)}40%{transform:translateY(-5px)}}")
    card.style("".join(kf))
    return card.render()

# ---------------------------------------------------------------- tech stack
def ball_item(label, slug, cx, cy, r=24):
    """A glossy cream 3D ball carrying a brand logo, centred at 0,0 of its group."""
    parts = []
    parts.append(f'<ellipse cx="0" cy="{fnum(r+9)}" rx="{fnum(r*0.82)}" ry="5.5" fill="#000000" opacity="0.35"/>')
    parts.append(f'<circle r="{r}" fill="url(#ballGrad)"/>')
    parts.append(f'<circle r="{r}" fill="none" stroke="#8A8071" stroke-width="1" opacity="0.55"/>')
    parts.append(f'<path d="M{-r} 6 A{r} {r} 0 0 0 {r} 6 A{r*1.25} {r*0.62} 0 0 1 {-r} 6 Z" fill="#6E6455" opacity="0.28"/>')
    parts.append(f'<ellipse cx="{fnum(-r*0.38)}" cy="{fnum(-r*0.44)}" rx="{fnum(r*0.34)}" ry="{fnum(r*0.2)}" '
                 f'fill="#FFFFFF" opacity="0.85" transform="rotate(-24)"/>')
    if slug:
        col = brand_color_for_ball(ICONS[slug]["hex"])
        parts.append(icon_centered(slug, 0, 1, 30, col))
    else:
        parts.append(glyph_rest_ball(0, 1, 30, "#3A342A"))
    return "".join(parts)

def ring_points(cx, cy, rx, ry, steps=24):
    pts = []
    for i in range(steps + 1):
        th = 2 * math.pi * i / steps
        pts.append((cx + rx*math.cos(th), cy + ry*math.sin(th), math.sin(th)))
    return pts

def card_stack():
    H = 540
    card = Card(W, H, "Tech stack")
    card_title(card, 40, 58, "Tech Stack", "36 tools I ship with — three rings, always spinning")
    card.defn('<radialGradient id="ballGrad" cx="0.36" cy="0.3" r="0.95">'
              '<stop offset="0" stop-color="#FFFFFF"/>'
              '<stop offset="0.45" stop-color="#EFE8DA"/>'
              '<stop offset="0.8" stop-color="#CFC4B0"/>'
              '<stop offset="1" stop-color="#B7AD9E"/></radialGradient>')
    rings = [
        ("FRONTEND", RING_FRONTEND, TANGERINE, 1, 26),
        ("BACKEND", RING_BACKEND, BUTTER, -1, 31),
        ("TOOLS & WORKFLOW", RING_TOOLS, SAGE, 1, 36),
    ]
    centers = [228, 640, 1052]
    cy = 318
    rx, ry = 172, 62
    for ri, (title, tools, accent, direction, period) in enumerate(rings):
        cx = centers[ri]
        card.text(cx, cy-118, title, "FM", 400, 15, accent, anchor="middle", ls=2.5)
        # ring ellipse (drawn between back and front layers)
        back, front = [], []
        n = len(tools)
        for i, (label, slug) in enumerate(tools):
            phase = i / n  # fraction of revolution at t=0
            ball = ball_item(label, slug, cx, cy)
            if STATIC:
                th = 2 * math.pi * phase * direction
                x = cx + rx*math.cos(th)
                y = cy + ry*math.sin(th)
                s = 0.74 + 0.26 * (math.sin(th)*0.5 + 0.5)
                op = 0.6 + 0.4 * (math.sin(th)*0.5 + 0.5)
                item = (f'<g transform="translate({fnum(x)} {fnum(y)}) scale({fnum(s)})" opacity="{fnum(op)}">'
                        f'{ball}</g>')
                (front if math.sin(th) >= 0 else back).append(item)
            else:
                steps = 24
                pts = ring_points(0, 0, rx, ry, steps)
                # build value lists starting at this item's phase
                start_idx = int(round(phase * steps)) % steps
                order = [(start_idx + direction*k) % steps for k in range(steps+1)]
                tvals, svals, ovals = [], [], []
                for k in order:
                    px, py, sn = pts[k]
                    tvals.append(f"{fnum(cx+px)} {fnum(cy+py)}")
                    svals.append(fnum(0.74 + 0.26 * (sn*0.5 + 0.5)))
                    ovals.append(fnum(0.6 + 0.4 * (sn*0.5 + 0.5)))
                times = ";".join(f"{k/steps:.3f}" for k in range(steps+1))
                anim = (
                    f'<animateTransform attributeName="transform" type="translate" dur="{period}s" '
                    f'repeatCount="indefinite" values="{";".join(tvals)}" keyTimes="{times}"/>'
                    f'<animateTransform attributeName="transform" type="scale" additive="sum" dur="{period}s" '
                    f'repeatCount="indefinite" values="{";".join(svals)}" keyTimes="{times}"/>'
                    f'<animate attributeName="opacity" dur="{period}s" repeatCount="indefinite" '
                    f'values="{";".join(ovals)}" keyTimes="{times}"/>'
                )
                item = f'<g>{anim}{ball}</g>'
                back.append(item)
                front.append(item)
        if STATIC:
            card.add("".join(back))
            card.add(f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="none" stroke="{BORDER}" stroke-width="2"/>')
            card.add(f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="none" stroke="{accent}" stroke-width="1" stroke-dasharray="2 6" opacity="0.5"/>')
            card.add("".join(front))
        else:
            card.defn(f'<clipPath id="ringBack{ri}"><rect x="{cx-rx-60}" y="{cy-ry-80}" width="{2*rx+120}" height="{ry+80}"/></clipPath>')
            card.defn(f'<clipPath id="ringFront{ri}"><rect x="{cx-rx-60}" y="{cy}" width="{2*rx+120}" height="{ry+110}"/></clipPath>')
            card.add(f'<g clip-path="url(#ringBack{ri})">{"".join(back)}</g>')
            card.add(f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="none" stroke="{BORDER}" stroke-width="2"/>')
            card.add(f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="none" stroke="{accent}" stroke-width="1" stroke-dasharray="2 6" opacity="0.5"/>')
            card.add(f'<g clip-path="url(#ringFront{ri})">{"".join(front)}</g>')
        # labels row under ring (static labels for readability)
        if not STATIC:
            labels = " · ".join(t[0] for t in tools)
            # wrap into 2 lines of 6
            l1 = " · ".join(t[0] for t in tools[:6])
            l2 = " · ".join(t[0] for t in tools[6:])
            card.text(cx, cy+128, l1, "FM", 400, 11, MUTED, anchor="middle")
            card.text(cx, cy+148, l2, "FM", 400, 11, MUTED, anchor="middle")
    if STATIC:
        # add ring label rows too for parity
        for ri, (title, tools, accent, direction, period) in enumerate(rings):
            cx = centers[ri]
            l1 = " · ".join(t[0] for t in tools[:6])
            l2 = " · ".join(t[0] for t in tools[6:])
            card.text(cx, cy+128, l1, "FM", 400, 11, MUTED, anchor="middle")
            card.text(cx, cy+148, l2, "FM", 400, 11, MUTED, anchor="middle")
    return card.render()

# ---------------------------------------------------------------- stats
def compute_rank(data):
    def cdf(v, k):
        return 1 - math.exp(-v / k)
    score = (0.30*cdf(data["total_commits"], 250) + 0.25*cdf(data["total_prs"], 50)
             + 0.20*cdf(data["total_stars"], 50) + 0.10*cdf(data["followers"], 20)
             + 0.10*cdf(data["public_repos"], 10) + 0.05*cdf(data["total_issues"], 20))
    for rank, thr in [("S", 0.92), ("A+", 0.80), ("A", 0.68), ("A-", 0.58), ("B+", 0.45), ("B", 0.30)]:
        if score >= thr:
            return rank, score
    return "C", score

def iso_bar(x, y_base, w, h, depth, color):
    """Isometric bar: front rect, top parallelogram, right side. Returns (svg, top_y)."""
    dx, dy = depth, -depth*0.55
    front = f'<rect x="{fnum(x)}" y="{fnum(y_base-h)}" width="{fnum(w)}" height="{fnum(h)}" fill="{color}"/>'
    top = (f'<polygon points="{fnum(x)},{fnum(y_base-h)} {fnum(x+dx)},{fnum(y_base-h+dy)} '
           f'{fnum(x+w+dx)},{fnum(y_base-h+dy)} {fnum(x+w)},{fnum(y_base-h)}" fill="{shade(color, 1.35)}"/>')
    side = (f'<polygon points="{fnum(x+w)},{fnum(y_base-h)} {fnum(x+w+dx)},{fnum(y_base-h+dy)} '
            f'{fnum(x+w+dx)},{fnum(y_base+dy)} {fnum(x+w)},{fnum(y_base)}" fill="{shade(color, 0.62)}"/>')
    return side + front + top, y_base - h + dy

def card_stats(data):
    H = 460
    card = Card(W2, H, "GitHub stats")
    card_title(card, 34, 54, "GitHub Stats", f"{data['contributions']['total_last_year']} contributions in the last year")
    metrics = [
        ("Commits", data["total_commits"], TANGERINE),
        ("Pull Requests", data["total_prs"], BUTTER),
        ("Stars", data["total_stars"], SAGE),
        ("Followers", data["followers"], BLUSH),
        ("Repos", data["public_repos"], TANGERINE),
        ("Issues", data["total_issues"], BUTTER),
    ]
    # isometric floor
    floor_y = 340
    fx0, fx1 = 46, 392
    grid = []
    for i in range(7):
        yy = floor_y + i*7
        grid.append(f'<line x1="{fx0}" y1="{yy}" x2="{fx1}" y2="{yy-26}" stroke="{BORDER}" stroke-width="1"/>')
    for i in range(9):
        xx = fx0 + i*43
        grid.append(f'<line x1="{xx}" y1="{floor_y}" x2="{xx+26}" y2="{floor_y+42}" stroke="{BORDER}" stroke-width="1"/>')
    card.add("".join(grid))
    vmax = max(m[1] for m in metrics) or 1
    def log_h(v):
        return 8 + 150 * (math.log1p(v) / math.log1p(vmax))
    bw, gap, depth = 34, 20, 13
    x = 58
    for i, (label, val, col) in enumerate(metrics):
        h = log_h(val) if val > 0 else 5
        bar, top_y = iso_bar(x, floor_y, bw, h, depth, col)
        if STATIC:
            card.add(bar)
        else:
            # grow: animate points via scaleY on group with origin at floor (approx: scale group)
            card.add(f'<g class="barGrow" style="transform-origin:{fnum(x+bw/2)}px {floor_y}px;animation-delay:{i*0.12}s">{bar}</g>')
        # value pop
        card.text(x + bw/2 + depth/2, top_y - 10, str(val), "BG", 800, 17, INK, anchor="middle",
                  cls="valPop")
        # label (two lines if needed)
        words = label.split()
        if len(words) == 2:
            card.text(x + bw/2 + depth/2, floor_y + 58, words[0], "FM", 400, 10.5, MUTED, anchor="middle")
            card.text(x + bw/2 + depth/2, floor_y + 72, words[1], "FM", 400, 10.5, MUTED, anchor="middle")
        else:
            card.text(x + bw/2 + depth/2, floor_y + 58, label, "FM", 400, 10.5, MUTED, anchor="middle")
        x += bw + gap
    card.style(".barGrow{animation:grow 1.1s cubic-bezier(.2,.9,.3,1.2) both}"
               "@keyframes grow{from{transform:scaleY(0)}to{transform:scaleY(1)}}"
               ".valPop{animation:pop .5s ease both;animation-delay:.9s}"
               "@keyframes pop{from{opacity:0}to{opacity:1}}")
    # rank coin
    rank, score = compute_rank(data)
    ccx, ccy, cr = 512, 208, 76
    card.defn('<radialGradient id="gold" cx="0.35" cy="0.3" r="1">'
              '<stop offset="0" stop-color="#FFE9A8"/><stop offset="0.45" stop-color="#FFD45C"/>'
              '<stop offset="0.8" stop-color="#D9A62E"/><stop offset="1" stop-color="#A87B1C"/></radialGradient>')
    card.add(f'<ellipse cx="{ccx}" cy="{ccy+cr+22}" rx="{cr*0.8}" ry="10" fill="#000000" opacity="0.4"/>')
    coin = (
        f'<circle cx="{ccx}" cy="{ccy}" r="{cr}" fill="url(#gold)"/>'
        f'<circle cx="{ccx}" cy="{ccy}" r="{cr-9}" fill="none" stroke="#8A6414" stroke-width="2"/>'
        f'<circle cx="{ccx}" cy="{ccy}" r="{cr-16}" fill="none" stroke="#FFF3C4" stroke-width="1.5" opacity="0.7"/>'
    )
    card.add(f'<g class="coinFlip" style="transform-origin:{ccx}px {ccy}px">{coin}'
             f'<g class="coinFaceA">')
    card.text(ccx, ccy+24, rank, "BG", 800, 62, "#5C430A", anchor="middle")
    face_b_opacity = ' opacity="0"' if STATIC else ""
    card.add(f'</g><g class="coinFaceB"{face_b_opacity}>')
    card.add(glyph("star", ccx, ccy, 62, "#5C430A"))
    card.add("</g></g>")
    card.text(ccx, ccy+cr+52, "OVERALL RANK", "FM", 400, 11.5, MUTED, anchor="middle", ls=2)
    card.style(".coinFlip{animation:coinFlip 6s ease-in-out infinite}"
               "@keyframes coinFlip{0%,38%{transform:rotateY(0deg)}50%{transform:rotateY(90deg)}"
               "62%,88%{transform:rotateY(180deg)}100%{transform:rotateY(360deg)}}"
               ".coinFaceA{animation:faceA 6s ease-in-out infinite}"
               ".coinFaceB{animation:faceB 6s ease-in-out infinite}"
               "@keyframes faceA{0%,49%{opacity:1}50%,99%{opacity:0}100%{opacity:1}}"
               "@keyframes faceB{0%,49%{opacity:0}50%,99%{opacity:1}100%{opacity:0}}")
    # footer line
    jy, jm = data["created_at"][:4], int(data["created_at"][5:7])
    joined = f"{['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][jm-1]} {jy}"
    forks = data["total_forks"]
    card.text(34, H-16, f"@{USERNAME} · joined {joined} · {forks} fork{'s' if forks != 1 else ''} · {data['contributed_to']} repos contributed to",
              "FM", 400, 11.5, MUTED)
    return card.render()

# ---------------------------------------------------------------- languages
LANG_COLORS = {
    "JavaScript": "#F1E05A", "Dart": "#0175C2", "Python": "#3572A5", "HTML": "#E34C26",
    "TypeScript": "#3178C6", "CSS": "#663399", "PowerShell": "#012456", "Swift": "#F05138",
    "Kotlin": "#A97BFF", "Other": "#A29C94",
}

def donut_slice(cx, cy, rxo, ryo, rxi, ryi, a0, a1):
    def pt(rx, ry, a):
        return (cx + rx*math.cos(a), cy + ry*math.sin(a))
    x0, y0 = pt(rxo, ryo, a0)
    x1, y1 = pt(rxo, ryo, a1)
    x2, y2 = pt(rxi, ryi, a1)
    x3, y3 = pt(rxi, ryi, a0)
    large = 1 if (a1 - a0) > math.pi else 0
    return (f"M{fnum(x0)} {fnum(y0)} A{rxo} {ryo} 0 {large} 1 {fnum(x1)} {fnum(y1)} "
            f"L{fnum(x2)} {fnum(y2)} A{rxi} {ryi} 0 {large} 0 {fnum(x3)} {fnum(y3)} Z")

def card_languages(data):
    H = 460
    card = Card(W2, H, "Most used languages")
    card_title(card, 34, 54, "Most Used Languages", "by bytes across my public repos", accent=SAGE)
    langs = sorted(data["languages_bytes"].items(), key=lambda kv: -kv[1])
    total = sum(v for _, v in langs)
    top = langs[:5]
    other = total - sum(v for _, v in top)
    slices = [(k, v/total*100) for k, v in top]
    if other > 0:
        slices.append(("Other", other/total*100))
    cx, cy = 196, 242
    rxo, ryo, rxi, ryi = 148, 98, 94, 58
    depth = 15
    # extruded walls first (darker, shifted down)
    a = -math.pi/2
    wall_parts, top_parts = [], []
    angles = []
    for name, pct in slices:
        sweep = pct/100 * 2 * math.pi
        angles.append((a, a+sweep, name, pct))
        a += sweep
    for i, (a0, a1, name, pct) in enumerate(angles):
        col = LANG_COLORS.get(name, "#A29C94")
        wall_parts.append(f'<path d="{donut_slice(cx, cy+depth, rxo, ryo, rxi, ryi, a0, a1)}" fill="{shade(col, 0.55)}"/>')
    card.add("".join(wall_parts))
    for i, (a0, a1, name, pct) in enumerate(angles):
        col = LANG_COLORS.get(name, "#A29C94")
        p = f'<path d="{donut_slice(cx, cy, rxo, ryo, rxi, ryi, a0, a1)}" fill="{col}" stroke="{BG}" stroke-width="2"/>'
        if STATIC:
            card.add(p)
        else:
            cls = "sliceLift" if i == 0 else "sliceIn"
            card.add(f'<g class="{cls}" style="animation-delay:{i*0.14}s">{p}</g>')
    card.style(".sliceIn{animation:sliceIn .8s ease both}"
               "@keyframes sliceIn{from{opacity:0;transform:translateY(-26px)}to{opacity:1;transform:none}}"
               ".sliceLift{animation:sliceLift 3.4s ease-in-out infinite}"
               "@keyframes sliceLift{0%,100%{transform:translateY(0)}50%{transform:translateY(-9px)}}")
    # centre label
    top_name, top_pct = slices[0]
    card.text(cx, cy+2, f"{top_pct:.0f}%", "BG", 800, 34, INK, anchor="middle")
    card.text(cx, cy+26, top_name, "FM", 400, 12.5, MUTED, anchor="middle")
    # legend
    lx, ly = 392, 152
    for i, (name, pct) in enumerate(slices):
        col = LANG_COLORS.get(name, "#A29C94")
        card.add(f'<rect x="{lx}" y="{ly-11}" width="13" height="13" rx="3.5" fill="{col}"/>')
        card.text(lx+22, ly, name, "BG", 500, 15.5, INK)
        card.text(lx+196, ly, f"{pct:.1f}%", "FM", 400, 13.5, MUTED, anchor="end")
        ly += 34
    card.text(34, H-16, "Real bytes from the GitHub API · refreshed daily", "FM", 400, 11.5, MUTED)
    return card.render()

# ---------------------------------------------------------------- streak
def fmt_date(s):
    y, m, d = map(int, s.split("-"))
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    return f"{months[m-1]} {d}, {y}"

def card_streak(data):
    H = 320
    card = Card(W, H, "Contribution streak")
    c = data["contributions"]
    card_title(card, 40, 58, "Contribution Streak", "consistency over intensity")
    cols = [
        (str(c["total_last_year"]), "Total Contributions",
         f"{fmt_date(c['first_date'])} – {fmt_date(c['last_date'])}", TANGERINE),
        (str(c["current_streak"]["n"]), "Current Streak",
         (f"{fmt_date(c['current_streak']['start'])} – {fmt_date(c['current_streak']['end'])}"
          if c["current_streak"]["n"] > 0 else "last active " + fmt_date(last_active_day(data))), BUTTER),
        (str(c["longest_streak"]["n"]), "Longest Streak",
         f"{fmt_date(c['longest_streak']['start'])} – {fmt_date(c['longest_streak']['end'])}", SAGE),
    ]
    centers = [240, 640, 1040]
    for i, (val, label, rng, accent) in enumerate(cols):
        cx = centers[i]
        if i == 1:
            # flame + progress ring
            ring_r = 62
            frac = 0.0
            if c["longest_streak"]["n"] > 0:
                frac = c["current_streak"]["n"] / c["longest_streak"]["n"]
            circ = 2 * math.pi * ring_r
            card.add(f'<circle cx="{cx}" cy="168" r="{ring_r}" fill="none" stroke="{BORDER}" stroke-width="7"/>')
            card.add(f'<circle cx="{cx}" cy="168" r="{ring_r}" fill="none" stroke="{TANGERINE}" stroke-width="7" '
                     f'stroke-linecap="round" stroke-dasharray="{fnum(circ*frac)} {fnum(circ)}" '
                     f'transform="rotate(-90 {cx} 168)" class="ringFill"/>')
            card.style(".ringFill{animation:ringFill 1.4s ease both}"
                       "@keyframes ringFill{from{stroke-dasharray:0 999}to{}}")
            flame_col = TANGERINE if c["current_streak"]["n"] > 0 else "#5A5348"
            card.add(f'<g class="flameFlicker" style="transform-origin:{cx}px 196px">'
                     f'{glyph("flame", cx, 168, 58, flame_col)}</g>')
            card.style(".flameFlicker{animation:flick 1.6s ease-in-out infinite}"
                       "@keyframes flick{0%,100%{transform:scale(1) rotate(0deg)}30%{transform:scale(1.06,1.12) rotate(-2deg)}"
                       "60%{transform:scale(.97,1.03) rotate(2deg)}}")
            card.text(cx, 262, f"{val} days", "BG", 800, 30, INK, anchor="middle")
        else:
            card.text(cx, 196, val, "BG", 800, 64, accent, anchor="middle")
            card.text(cx, 228, "days" if i == 2 else "contributions", "FM", 400, 13, MUTED, anchor="middle")
        card.text(cx, 290 if i == 1 else 262, label, "BG", 700, 17, INK, anchor="middle")
        card.text(cx, (290 if i == 1 else 262) + 22, rng, "FM", 400, 12, MUTED, anchor="middle")
    for x in (440, 840):
        card.add(f'<line x1="{x}" y1="110" x2="{x}" y2="280" stroke="{BORDER}"/>')
    return card.render()

def last_active_day(data):
    last = data["contributions"]["last_date"]
    for col in data["contributions"]["weeks"]:
        for c in col:
            if c["count"] > 0:
                last = c["date"]
    return last

# ---------------------------------------------------------------- tetris
def card_tetris(data):
    H = 400
    card = Card(W, H, "Contribution Tetris")
    c = data["contributions"]
    card_title(card, 40, 58, "Contribution Tetris",
               f"{c['total_last_year']} contributions in the last year — every block is a real day")
    weeks = c["weeks"][-53:]
    cell, gap = 16, 3
    step = cell + gap
    gw = 53 * step - gap
    x0 = 154
    y0 = 168
    # month labels
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    seen_months = set()
    last_label_x = -100
    for wi, col in enumerate(weeks):
        if not col:
            continue
        m = int(col[0]["date"].split("-")[1])
        lx = x0 + wi*step
        if m not in seen_months and lx - last_label_x > 44:
            seen_months.add(m)
            last_label_x = lx
            card.text(lx, y0 - 12, months[m-1], "FM", 400, 11.5, MUTED)
    for ri, lab in [(1, "Mon"), (3, "Wed"), (5, "Fri")]:
        card.text(x0 - 22, y0 + ri*step + 12, lab, "FM", 400, 11, MUTED, anchor="end")
    # crane rail
    rail_y = 118
    card.add(f'<line x1="{fnum(x0-14)}" y1="{rail_y}" x2="{fnum(x0+gw+14)}" y2="{rail_y}" stroke="{BORDER}" stroke-width="3"/>')
    card.add(f'<line x1="{fnum(x0-14)}" y1="{rail_y}" x2="{fnum(x0-14)}" y2="{y0+7*step}" stroke="{BORDER}" stroke-width="3"/>')
    card.add(f'<line x1="{fnum(x0+gw+14)}" y1="{rail_y}" x2="{fnum(x0+gw+14)}" y2="{y0+7*step}" stroke="{BORDER}" stroke-width="3"/>')
    # cells
    cycle = 16.0
    kf = []
    today = c["last_date"]
    busiest = c["busiest_day"]
    mask_cells = []
    cells_svg = []
    for wi, col in enumerate(weeks):
        drop_start = wi * 0.62            # % of cycle when this column starts dropping
        drop_end = drop_start + 7
        clear_start = 76 + wi * 0.22
        clear_end = clear_start + 6
        if not STATIC:
            kf.append(
                f"@keyframes drop{wi}{{0%,{drop_start:.1f}%{{transform:translateY(-52px);opacity:0}}"
                f"{drop_start+4:.1f}%{{transform:translateY(3px);opacity:1}}"
                f"{drop_start+5.4:.1f}%{{transform:translateY(-2px);opacity:1}}"
                f"{drop_end:.1f}%,{clear_start:.1f}%{{transform:none;opacity:1}}"
                f"{clear_start+3:.1f}%{{transform:scale(1.18);opacity:1}}"
                f"{clear_end:.1f}%,100%{{transform:scale(.4);opacity:0}}}}"
                f".col{wi}{{animation:drop{wi} {cycle}s ease-in-out infinite}}")
        for ri, day in enumerate(col):
            x = x0 + wi*step
            y = y0 + ri*step
            colr = HEAT[day["level"]]
            if day["date"] == busiest["date"]:
                colr = HEAT[5]
            cls = f' class="col{wi}"' if not STATIC else ""
            style = f' style="transform-origin:{fnum(x+cell/2)}px {fnum(y+cell/2)}px"' if not STATIC else ""
            cells_svg.append(f'<rect x="{fnum(x)}" y="{fnum(y)}" width="{cell}" height="{cell}" rx="3.5" fill="{colr}"{cls}{style}/>')
            mask_cells.append(f'<rect x="{fnum(x)}" y="{fnum(y)}" width="{cell}" height="{cell}" rx="3.5" fill="#FFFFFF"/>')
            if day["date"] == today:
                cells_svg.append(f'<rect x="{fnum(x-2.5)}" y="{fnum(y-2.5)}" width="{cell+5}" height="{cell+5}" rx="5" '
                                 f'fill="none" stroke="{BUTTER}" stroke-width="1.6" class="todayPulse"/>')
    card.defn(f'<mask id="cellMask">{"".join(mask_cells)}</mask>')
    card.defn('<linearGradient id="sweepG" x1="0" y1="0" x2="1" y2="0">'
              '<stop offset="0" stop-color="#FFFFFF" stop-opacity="0"/>'
              '<stop offset="0.5" stop-color="#FFFFFF" stop-opacity="0.22"/>'
              '<stop offset="1" stop-color="#FFFFFF" stop-opacity="0"/></linearGradient>')
    card.add("".join(cells_svg))
    # light sweep through squares
    if not STATIC:
        card.add(f'<g mask="url(#cellMask)"><rect x="{fnum(x0-260)}" y="{y0-10}" width="260" height="{7*step+20}" '
                 f'fill="url(#sweepG)" class="sweep"/></g>')
        card.style(f".sweep{{animation:sweep {cycle}s ease-in-out infinite}}"
                   f"@keyframes sweep{{0%,46%{{transform:translateX(0)}}66%{{transform:translateX({fnum(gw+520)}px)}}100%{{transform:translateX({fnum(gw+520)}px)}}}}")
    card.style(".todayPulse{animation:tpulse 1.8s ease-in-out infinite}"
               "@keyframes tpulse{0%,100%{opacity:1}50%{opacity:.25}}")
    if not STATIC:
        card.style("".join(kf))
    # crane: trolley + cable + claw + block
    trolley_w = 44
    if STATIC:
        tx = x0 - 8
        card.add(crane_svg(tx, rail_y, y0, HEAT[3], 0))
    else:
        # trolley keyframes: move to each column, pause while it drops
        tvals, ttimes = [], []
        n = len(weeks)
        for wi in range(n):
            tx = x0 + wi*step + cell/2 - trolley_w/2
            p_arrive = max(wi * 0.62 - 1.2, 0)
            p_drop = wi * 0.62 + 3.5
            tvals.append(f"{fnum(tx)}px"); ttimes.append(f"{p_arrive:.1f}%")
            tvals.append(f"{fnum(tx)}px"); ttimes.append(f"{p_drop:.1f}%")
        tvals.append(f"{fnum(x0 - trolley_w/2)}px"); ttimes.append("100%")
        # claw: descends at each column drop, rises after
        cvals, ctimes = [], []
        for wi in range(n):
            p0 = max(wi * 0.62 - 1.2, 0)
            p1 = wi * 0.62 + 2.2
            p2 = wi * 0.62 + 5.0
            cvals += ["0px", "34px", "0px"]
            ctimes += [f"{p0:.1f}%", f"{p1:.1f}%", f"{p2:.1f}%"]
        cvals.append("0px"); ctimes.append("100%")
        card.style(
            f"@keyframes trolleyMove{{" + "".join(f"{t}{{transform:translateX({v})}}" for v, t in zip(tvals, ttimes)) + "}"
            f".trolley{{animation:trolleyMove {cycle}s linear infinite}}"
            f"@keyframes clawMove{{" + "".join(f"{t}{{transform:translateY({v})}}" for v, t in zip(cvals, ctimes)) + "}"
            f".claw{{animation:clawMove {cycle}s ease-in-out infinite}}")
        card.add(f'<g class="trolley">{crane_svg(0, rail_y, y0, HEAT[3], 1)}</g>')
    # busiest-day tooltip
    bw_i = bw_r = None
    for wi, col in enumerate(weeks):
        for ri, day in enumerate(col):
            if day["date"] == busiest["date"]:
                bw_i, bw_r = wi, ri
    if bw_i is not None:
        bx = x0 + bw_i*step + cell/2
        by = y0 + bw_r*step
        label = f"{busiest['count']} contributions · {fmt_date(busiest['date'])}"
        tw = text_width(label, "FM", 400, 12) + 22
        txp = min(max(bx - tw/2, 20), W - tw - 20)
        typ = by - 46
        card.add(f'<g class="tipBob"><rect x="{fnum(txp)}" y="{fnum(typ)}" width="{fnum(tw)}" height="28" rx="8" '
                 f'fill="#1D1F24" stroke="{TANGERINE}"/>'
                 f'<polygon points="{fnum(bx-6)},{fnum(typ+28)} {fnum(bx+6)},{fnum(typ+28)} {fnum(bx)},{fnum(typ+36)}" fill="{TANGERINE}"/></g>')
        card.text(txp + tw/2, typ + 19, label, "FM", 400, 12, INK, anchor="middle")
        card.style(".tipBob{animation:bob 3s ease-in-out infinite}")
    # legend
    lx = W - 40 - 5*20 - 92
    ly = y0 + 7*step + 34
    card.text(lx - 8, ly + 12, "Less", "FM", 400, 11.5, MUTED, anchor="end")
    for i in range(5):
        card.add(f'<rect x="{lx + i*20}" y="{ly}" width="15" height="15" rx="3.5" fill="{HEAT[i]}"/>')
    card.text(lx + 5*20 + 6, ly + 12, "More", "FM", 400, 11.5, MUTED)
    card.text(40, ly + 12, f"Busiest day: {fmt_date(busiest['date'])} ({busiest['count']}) · today pulses",
              "FM", 400, 11.5, MUTED)
    return card.render()

def crane_svg(tx, rail_y, grid_y, block_color, animated):
    """Trolley at translateX=tx (animated) or absolute tx (static)."""
    parts = []
    parts.append(f'<g transform="translate({fnum(tx)} 0)">')
    # trolley body
    parts.append(f'<rect x="0" y="{rail_y-16}" width="44" height="20" rx="4" fill="{BUTTER}"/>')
    parts.append(f'<rect x="4" y="{rail_y-13}" width="36" height="5" rx="2" fill="{shade(BUTTER, 0.7)}"/>')
    parts.append(f'<circle cx="9" cy="{rail_y+6}" r="4.5" fill="#3A3D42"/><circle cx="35" cy="{rail_y+6}" r="4.5" fill="#3A3D42"/>')
    # cable + claw + block
    claw_cls = ' class="claw"' if animated else ""
    parts.append(f'<g{claw_cls}>')
    parts.append(f'<line x1="22" y1="{rail_y+4}" x2="22" y2="{grid_y-26}" stroke="{MUTED}" stroke-width="2"/>')
    parts.append(f'<path d="M12 {grid_y-26} h20 l-3 8 h-14 z" fill="#3A3D42"/>')
    parts.append(f'<rect x="13" y="{grid_y-18}" width="18" height="18" rx="3.5" fill="{block_color}"/>')
    parts.append("</g></g>")
    return "".join(parts)

# ---------------------------------------------------------------- activity
def card_activity(data):
    H = 440
    card = Card(W, H, "Contribution activity, last 60 days")
    c = data["contributions"]
    last60 = [(d, int(n)) for d, n in c["last60"]]
    card_title(card, 40, 58, "Contribution Activity", "last 60 days · the ridge is real, the dot rides it", accent=BUTTER)
    x0, x1 = 96, W - 70
    floor_y = 330
    top_y = 138
    n = len(last60)
    vmax = max(v for _, v in last60) or 1
    xs = [x0 + (x1-x0) * i/(n-1) for i in range(n)]
    ys = [floor_y - (floor_y-top_y) * (v/vmax) for _, v in last60]
    # isometric floor grid
    grid = []
    for i in range(6):
        yy = floor_y + i*9
        grid.append(f'<line x1="{x0-30}" y1="{yy}" x2="{x1+16}" y2="{yy-30}" stroke="{BORDER}"/>')
    for i in range(13):
        xx = x0 + i*(x1-x0)/12
        grid.append(f'<line x1="{fnum(xx)}" y1="{floor_y}" x2="{fnum(xx+18)}" y2="{floor_y+45}" stroke="{BORDER}"/>')
    card.add("".join(grid))
    # y gridlines
    for gv in (20, 40, 60):
        if gv <= vmax:
            gy = floor_y - (floor_y-top_y) * (gv/vmax)
            card.add(f'<line x1="{x0-8}" y1="{fnum(gy)}" x2="{x1+8}" y2="{fnum(gy)}" stroke="{BORDER}" stroke-dasharray="3 5"/>')
            card.text(x0-16, gy+4, str(gv), "FM", 400, 11, MUTED, anchor="end")
    # front face
    ridge = " ".join(f"{fnum(x)},{fnum(y)}" for x, y in zip(xs, ys))
    flat = " ".join(f"{fnum(x)},{floor_y}" for x in xs)
    front_pts = ridge + f" {fnum(xs[-1])},{floor_y} {fnum(xs[0])},{floor_y}"
    flat_pts = flat + f" {fnum(xs[-1])},{floor_y} {fnum(xs[0])},{floor_y}"
    card.defn('<linearGradient id="ribbonG" x1="0" y1="0" x2="0" y2="1">'
              f'<stop offset="0" stop-color="{TANGERINE}" stop-opacity="0.95"/>'
              f'<stop offset="1" stop-color="{TANGERINE}" stop-opacity="0.12"/></linearGradient>')
    if STATIC:
        card.add(f'<polygon points="{front_pts}" fill="url(#ribbonG)"/>')
    else:
        card.add(f'<polygon points="{flat_pts}" fill="url(#ribbonG)">'
                 f'<animate attributeName="points" dur="1.6s" fill="freeze" '
                 f'values="{flat_pts};{front_pts}" calcMode="spline" keySplines="0.2 0.8 0.3 1"/></polygon>')
    # roof quads
    dx, dy = 12, -9
    quads = []
    for i in range(n-1):
        hfrac = (last60[i][1] + last60[i+1][1]) / 2 / vmax
        col = shade(BUTTER, 1.0) if hfrac < 0.4 else (HEAT[4] if hfrac < 0.75 else TANGERINE)
        if hfrac < 0.15:
            col = shade(BUTTER, 0.55)
        pts = (f"{fnum(xs[i])},{fnum(ys[i])} {fnum(xs[i+1])},{fnum(ys[i+1])} "
               f"{fnum(xs[i+1]+dx)},{fnum(ys[i+1]+dy)} {fnum(xs[i]+dx)},{fnum(ys[i]+dy)}")
        quads.append(f'<polygon points="{pts}" fill="{col}" opacity="0.92"/>')
    if STATIC:
        card.add("".join(quads))
    else:
        card.add(f'<g class="roofIn">{"".join(quads)}</g>')
        card.style(".roofIn{animation:roofIn 1.6s ease both}"
                   "@keyframes roofIn{from{opacity:0}to{opacity:1}}")
    # ridge line
    card.add(f'<polyline points="{ridge}" fill="none" stroke="{BUTTER}" stroke-width="2.2" stroke-linejoin="round"/>')
    # peak tag
    pi = max(range(n), key=lambda i: last60[i][1])
    px, py = xs[pi], ys[pi]
    plabel = f"Peak · {last60[pi][1]} · {fmt_date(last60[pi][0])}"
    pw = text_width(plabel, "FM", 400, 12) + 22
    ptx = min(max(px - pw/2, 16), W - pw - 16)
    card.add(f'<circle cx="{fnum(px)}" cy="{fnum(py)}" r="5" fill="{BUTTER}" stroke="{BG}" stroke-width="2"/>')
    card.add(f'<rect x="{fnum(ptx)}" y="{fnum(py-46)}" width="{fnum(pw)}" height="27" rx="8" fill="#1D1F24" stroke="{BUTTER}"/>')
    card.text(ptx + pw/2, py - 28, plabel, "FM", 400, 12, INK, anchor="middle")
    # riding dot
    if not STATIC:
        path = "M" + " L".join(f"{fnum(x)} {fnum(y)}" for x, y in zip(xs, ys))
        card.add(f'<circle r="6.5" fill="{INK}" stroke="{TANGERINE}" stroke-width="2.5">'
                 f'<animateMotion dur="9s" repeatCount="indefinite" path="{path}" '
                 f'keyPoints="0;1;0" keyTimes="0;0.5;1" calcMode="linear"/></circle>')
    # date labels
    for i in (0, 14, 29, 44, 59):
        if i < n:
            card.text(xs[i], floor_y + 64, fmt_date(last60[i][0])[:-6], "FM", 400, 11, MUTED, anchor="middle")
    card.text(40, H-20, f"60-day total: {sum(v for _, v in last60)} contributions", "FM", 400, 11.5, MUTED)
    return card.render()

# ---------------------------------------------------------------- trophies
METALS = {
    "gold": ("#FFE9A8", "#FFD45C", "#B8860B"),
    "silver": ("#F4F4F6", "#C9CCD4", "#7E838E"),
    "bronze": ("#F3C79B", "#D08A4E", "#8A5426"),
    "locked": ("#4A4D52", "#33363B", "#1E2023"),
}

def trophy_svg(cx, base_y, metal, rank_letter, scale=1.0):
    light, mid, dark = METALS[metal]
    gid = f"tg{metal}{int(cx)}"
    w, h = 74*scale, 96*scale
    x = cx - w/2
    top = base_y - h
    cup = (f"M{fnum(x)} {fnum(top)} h{fnum(w)} "
           f"c0 {fnum(h*0.34)} {fnum(-w*0.16)} {fnum(h*0.5)} {fnum(-w*0.34)} {fnum(h*0.56)} "
           f"h{fnum(-w*0.32)} c{fnum(-w*0.18)} {fnum(-h*0.06)} {fnum(-w*0.34)} {fnum(-h*0.22)} {fnum(-w*0.34)} {fnum(-h*0.56)} z")
    parts = [f'<defs><linearGradient id="{gid}" x1="0" y1="0" x2="1" y2="0">'
             f'<stop offset="0" stop-color="{dark}"/><stop offset="0.28" stop-color="{light}"/>'
             f'<stop offset="0.52" stop-color="{mid}"/><stop offset="0.78" stop-color="{light}"/>'
             f'<stop offset="1" stop-color="{dark}"/>'
             f'<animate attributeName="x1" dur="5s" repeatCount="indefinite" values="-0.4;0.4;-0.4"/>'
             f'<animate attributeName="x2" dur="5s" repeatCount="indefinite" values="0.6;1.4;0.6"/>'
             f'</linearGradient></defs>']
    # handles
    parts.append(f'<path d="M{fnum(x+2)} {fnum(top+8)} c{fnum(-w*0.3)} 2 {fnum(-w*0.3)} {fnum(h*0.3)} {fnum(w*0.06)} {fnum(h*0.36)}" fill="none" stroke="{mid}" stroke-width="{fnum(5*scale)}"/>')
    parts.append(f'<path d="M{fnum(x+w-2)} {fnum(top+8)} c{fnum(w*0.3)} 2 {fnum(w*0.3)} {fnum(h*0.3)} {fnum(-w*0.06)} {fnum(h*0.36)}" fill="none" stroke="{mid}" stroke-width="{fnum(5*scale)}"/>')
    parts.append(f'<path d="{cup}" fill="url(#{gid})"/>')
    parts.append(f'<rect x="{fnum(x-3)}" y="{fnum(top-5)}" width="{fnum(w+6)}" height="{fnum(9*scale)}" rx="3" fill="{mid}"/>')
    # stem + base
    parts.append(f'<rect x="{fnum(cx-6*scale)}" y="{fnum(base_y-26*scale)}" width="{fnum(12*scale)}" height="{fnum(18*scale)}" fill="{dark}"/>')
    parts.append(f'<rect x="{fnum(cx-22*scale)}" y="{fnum(base_y-10*scale)}" width="{fnum(44*scale)}" height="{fnum(10*scale)}" rx="2.5" fill="{mid}"/>')
    return "".join(parts), top

def card_trophies(data):
    H = 480
    card = Card(W, H, "Trophy cabinet")
    card_title(card, 40, 58, "Trophy Cabinet", "auto-ranked from real GitHub numbers", accent=BUTTER)
    age_days = data["account_age_days"]
    trophies = [
        ("Commits", data["total_commits"], "", (100, 500, 2000)),
        ("Stars", data["total_stars"], "", (10, 50, 200)),
        ("Pull Requests", data["total_prs"], "", (10, 50, 200)),
        ("Repos", data["public_repos"], "", (3, 10, 30)),
        ("Followers", data["followers"], "", (5, 25, 100)),
        ("Issues", data["total_issues"], "", (1, 10, 50)),
        ("GitHub Age", age_days, " days", (100, 365, 1000)),
    ]
    n = len(trophies)
    slot = (W - 80) / n
    base_y = 300
    for i, (label, val, suffix, (b, s, g)) in enumerate(trophies):
        cx = 40 + slot*i + slot/2
        if val >= g:
            metal, letter, nxt, nxt_name = "gold", "G", None, None
        elif val >= s:
            metal, letter, nxt, nxt_name = "silver", "S", g, "Gold"
        elif val >= b:
            metal, letter, nxt, nxt_name = "bronze", "B", s, "Silver"
        else:
            metal, letter, nxt, nxt_name = "locked", "·", b, "Bronze"
        # spotlight cone
        card.add(f'<polygon points="{fnum(cx-16)},96 {fnum(cx+16)},96 {fnum(cx+58)},{base_y+8} {fnum(cx-58)},{base_y+8}" '
                 f'fill="{BUTTER}" opacity="0.05"/>')
        # pedestal (3D box)
        pw, ph, pd = 92, 26, 12
        px = cx - pw/2
        card.add(f'<polygon points="{fnum(px)},{base_y} {fnum(px+pd)},{base_y-pd*0.55} {fnum(px+pw+pd)},{base_y-pd*0.55} {fnum(px+pw)},{base_y}" fill="#23252A"/>')
        card.add(f'<rect x="{fnum(px)}" y="{base_y}" width="{pw}" height="{ph}" fill="#191A1E"/>')
        card.add(f'<polygon points="{fnum(px+pw)},{base_y} {fnum(px+pw+pd)},{base_y-pd*0.55} {fnum(px+pw+pd)},{base_y+ph-pd*0.55} {fnum(px+pw)},{base_y+ph}" fill="#101114"/>')
        # trophy (floats)
        tsvg, ttop = trophy_svg(cx, base_y - 4, metal, letter, scale=1.0)
        if STATIC:
            card.add(tsvg)
        else:
            card.add(f'<g class="trophyFloat" style="animation-delay:{i*0.35}s">{tsvg}</g>')
        # engraved letter
        if metal != "locked":
            card.text(cx, ttop + 44, letter, "BG", 800, 26, shade(METALS[metal][2], 0.75), anchor="middle")
        # value + label
        card.text(cx, base_y + 58, f"{val}{suffix}", "BG", 800, 21, INK, anchor="middle")
        card.text(cx, base_y + 80, label, "FM", 400, 11.5, MUTED, anchor="middle")
        # progress bar
        bw = 118
        bx = cx - bw/2
        by = base_y + 96
        card.add(f'<rect x="{fnum(bx)}" y="{by}" width="{bw}" height="7" rx="3.5" fill="{BORDER}"/>')
        if nxt:
            pct = min(val / nxt, 1.0)
            fill_c = {"bronze": METALS["bronze"][1], "silver": METALS["silver"][1],
                      "gold": METALS["gold"][1], "locked": MUTED}[metal]
            card.add(f'<rect x="{fnum(bx)}" y="{by}" width="{fnum(bw*pct)}" height="7" rx="3.5" fill="{fill_c}"/>')
            card.text(cx, by + 24, f"{val} / {nxt} to {nxt_name}", "FM", 400, 10.5, MUTED, anchor="middle")
        else:
            card.add(f'<rect x="{fnum(bx)}" y="{by}" width="{bw}" height="7" rx="3.5" fill="{METALS["gold"][1]}"/>')
            card.text(cx, by + 24, "max tier", "FM", 400, 10.5, MUTED, anchor="middle")
    card.style(".trophyFloat{animation:tfloat 3.6s ease-in-out infinite}"
               "@keyframes tfloat{0%,100%{transform:translateY(0)}50%{transform:translateY(-7px)}}")
    return card.render()

# ---------------------------------------------------------------- achievements
ACH_META = {
    "Pair Extraordinaire": ("Co-authored commits", TANGERINE, "pair"),
    "Pull Shark": ("Merged pull requests", SAGE, "fin"),
    "YOLO": ("Merged without a review", BUTTER, "bolt"),
    "Quickdraw": ("Closed in under 5 minutes", BLUSH, "watch"),
    "Starstruck": ("Stars on a repository", BUTTER, "star"),
    "Galaxy Brain": ("Accepted answers", SAGE, "brain"),
    "Public Sponsor": ("Sponsors open source", BLUSH, "heart"),
    "Pro": ("GitHub Pro member", TANGERINE, "pro"),
}

def ach_glyph(kind, cx, cy, size, color):
    s = size / 24.0
    g = []
    if kind == "pair":
        g.append('<circle cx="8.5" cy="9" r="3.4"/><path d="M2.5 20c.6-3.4 2.9-5 6-5s5.4 1.6 6 5z"/>')
        g.append('<circle cx="16.5" cy="9" r="3.4" opacity="0.65"/><path d="M11 20c.6-3.4 2.7-5 5.5-5s4.9 1.6 5.5 5z" opacity="0.65"/>')
    elif kind == "fin":
        g.append('<path d="M13 3c3.5 3.2 5.2 7 5.4 11.4-2.3-1-4.7-1.5-7.2-1.4C9.6 9.4 10.8 5.9 13 3z"/>')
        g.append('<path d="M2.5 18.5c2.4-1.6 4.8-1.6 7.2 0s4.8 1.6 7.2 0 3.4-1.2 4.6-.4v2.6c-1.2-.8-2.2-1.2-4.6.4s-4.8 1.6-7.2 0-4.8-1.6-7.2 0z"/>')
    elif kind == "bolt":
        g.append('<path d="M13.2 2 4.8 13.4h5.4L8.6 22l8.6-11.6h-5.5z"/>')
    elif kind == "watch":
        g.append('<path d="M9.5 2.5h5l.6 3.4a7.5 7.5 0 1 1-6.2 0z" fill-rule="evenodd"/>')
        g.append('<path d="M12 8v4.2l3 1.8 1-1.7-2.2-1.3V8z"/>')
    elif kind == "star":
        g.append('<path d="M12 2.6l2.9 6 6.6.9-4.8 4.6 1.2 6.5L12 17.5l-5.9 3.1 1.2-6.5L2.5 9.5l6.6-.9z"/>')
    elif kind == "heart":
        g.append('<path d="M12 21s-8.5-5.3-8.5-11A4.6 4.6 0 0 1 12 7a4.6 4.6 0 0 1 8.5 3c0 5.7-8.5 11-8.5 11z"/>')
    else:
        g.append('<circle cx="12" cy="12" r="8"/>')
    return (f'<g transform="translate({fnum(cx-size/2)} {fnum(cy-size/2)}) scale({fnum(s)})" '
            f'fill="{color}">{"".join(g)}</g>')

def hexagon(cx, cy, r):
    pts = []
    for i in range(6):
        a = math.radians(60*i - 90)
        pts.append(f"{fnum(cx + r*math.cos(a))},{fnum(cy + r*math.sin(a))}")
    return " ".join(pts)

def card_achievements(data):
    achs = data.get("achievements", [])
    H = 360
    card = Card(W, H, "GitHub achievements")
    card_title(card, 40, 58, "GitHub Achievements", "earned, not bought — scraped from my profile", accent=BLUSH)
    n = max(len(achs), 1)
    slot = (W - 160) / n
    cy = 196
    for i, a in enumerate(achs):
        cx = 80 + slot*i + slot/2
        desc, col, gk = ACH_META.get(a["name"], ("GitHub achievement", TANGERINE, "star"))
        gid = f"hex{i}"
        card.defn(f'<linearGradient id="{gid}" x1="0" y1="0" x2="0" y2="1">'
                  f'<stop offset="0" stop-color="{shade(col, 1.25)}"/>'
                  f'<stop offset="1" stop-color="{shade(col, 0.62)}"/></linearGradient>')
        hexg = (f'<polygon points="{hexagon(cx, cy, 62)}" fill="url(#{gid})"/>'
                f'<polygon points="{hexagon(cx, cy, 52)}" fill="none" stroke="#FFFFFF" stroke-width="1.4" opacity="0.35"/>')
        if STATIC:
            card.add(hexg)
            card.add(ach_glyph(gk, cx, cy, 52, DARK_TEXT))
        else:
            card.add(f'<g class="hexSpin" style="transform-origin:{cx}px {cy}px;animation-delay:{i*0.5}s">{hexg}'
                     f'{ach_glyph(gk, cx, cy, 52, DARK_TEXT)}</g>')
        if a.get("tier"):
            tw = text_width(a["tier"], "FM", 400, 13) + 16
            card.add(f'<rect x="{fnum(cx+34)}" y="{cy-58}" width="{fnum(tw)}" height="22" rx="11" fill="{INK}"/>')
            card.text(cx+34+tw/2, cy-43, a["tier"], "FM", 400, 13, DARK_TEXT, anchor="middle")
        card.text(cx, cy+96, a["name"], "BG", 700, 17.5, INK, anchor="middle")
        card.text(cx, cy+120, desc, "FM", 400, 11.5, MUTED, anchor="middle")
    card.style(".hexSpin{animation:hexSpin 9s ease-in-out infinite}"
               "@keyframes hexSpin{0%{transform:rotateY(0) scale(.6);opacity:0}"
               "8%{transform:rotateY(360deg) scale(1);opacity:1}"
               "55%{transform:rotateY(360deg)}63%{transform:rotateY(540deg)}"
               "71%,100%{transform:rotateY(720deg)}}")
    return card.render()

# ---------------------------------------------------------------- competitive programming
def card_cp():
    H = 400
    card = Card(W, H, "Competitive programming")
    card_title(card, 40, 58, "Competitive Programming", "practice keeps the problem-solving sharp", accent=SAGE)
    cw, ch, gap = 288, 228, 18
    x0 = (W - (4*cw + 3*gap)) / 2
    y0 = 104
    for i, cp in enumerate(CP_SAMPLE):
        x = x0 + i*(cw+gap)
        col = ACCENTS[cp["color"]]
        cid = f"cpclip{i}"
        card.defn(f'<clipPath id="{cid}"><rect x="{fnum(x)}" y="{y0}" width="{cw}" height="{ch}" rx="16"/></clipPath>')
        card.defn(f'<linearGradient id="shine{i}" x1="0" y1="0" x2="1" y2="0">'
                  f'<stop offset="0" stop-color="#FFFFFF" stop-opacity="0"/>'
                  f'<stop offset="0.5" stop-color="#FFFFFF" stop-opacity="0.35"/>'
                  f'<stop offset="1" stop-color="#FFFFFF" stop-opacity="0"/></linearGradient>')
        inner = [f'<rect x="{fnum(x)}" y="{y0}" width="{cw}" height="{ch}" rx="16" fill="{col}"/>']
        wm_opacity = 0.07 if cp["slug"] == "hackerrank" else 0.13
        inner.append(icon_path(cp["slug"], x+cw-118, y0+ch-118, 150, DARK_TEXT, opacity=wm_opacity))
        inner.append(f'<rect x="{fnum(x-120)}" y="{y0}" width="90" height="{ch}" fill="url(#shine{i})" class="cpShine" '
                     f'style="animation-delay:{i*0.7}s"/>')
        if STATIC:
            card.add(f'<g clip-path="url(#{cid})">{"".join(inner)}</g>')
        else:
            card.add(f'<g class="cpFloat" style="animation-delay:{i*0.4}s"><g clip-path="url(#{cid})">{"".join(inner)}</g></g>')
        # text
        card.add(icon_centered(cp["slug"], x+30, y0+34, 30, DARK_TEXT))
        card.text(x+54, y0+42, cp["platform"], "BG", 800, 21, DARK_TEXT)
        card.text(x+22, y0+112, cp["big"], "BG", 800, 54, DARK_TEXT)
        card.text(x+24, y0+138, cp["big_label"], "FM", 400, 12.5, shade(DARK_TEXT, 2.2))
        card.text(x+24, y0+164, cp["sub"], "FM", 400, 11.5, shade(DARK_TEXT, 2.2))
        # progress bar
        bw = cw - 44
        by = y0 + ch - 34
        card.add(f'<rect x="{x+22}" y="{by}" width="{bw}" height="8" rx="4" fill="{DARK_TEXT}" opacity="0.18"/>')
        card.add(f'<rect x="{x+22}" y="{by}" width="{fnum(bw*cp["bar_pct"])}" height="8" rx="4" fill="{DARK_TEXT}"/>')
        card.text(x+22, by-8, cp["bar_label"], "FM", 400, 10.5, shade(DARK_TEXT, 2.2))
    card.style(".cpFloat{animation:cpFloat 4.2s ease-in-out infinite}"
               "@keyframes cpFloat{0%,100%{transform:translateY(0)}50%{transform:translateY(-6px)}}"
               ".cpShine{animation:cpShine 4.6s ease-in-out infinite}"
               "@keyframes cpShine{0%,55%{transform:translateX(0)}85%,100%{transform:translateX(520px)}}")
    card.text(40, H-18, "Counts are placeholders — real numbers go in profile/render.py (CP_SAMPLE).",
              "FM", 400, 11, MUTED)
    return card.render()

# ---------------------------------------------------------------- projects
def card_project(p):
    H = 252
    card = Card(W2, H, f"Project {p['name']}")
    col = ACCENTS[p["color"]]
    card.defn(f'<clipPath id="pclip"><rect x="0" y="0" width="{W2}" height="{H}" rx="{RADIUS}"/></clipPath>')
    card.defn('<linearGradient id="pshine" x1="0" y1="0" x2="1" y2="0">'
              '<stop offset="0" stop-color="#FFFFFF" stop-opacity="0"/>'
              '<stop offset="0.5" stop-color="#FFFFFF" stop-opacity="0.28"/>'
              '<stop offset="1" stop-color="#FFFFFF" stop-opacity="0"/></linearGradient>')
    inner = [f'<rect width="{W2}" height="{H}" fill="{col}"/>']
    inner.append(f'<rect x="-160" y="0" width="120" height="{H}" fill="url(#pshine)" class="pShine"/>')
    card.add(f'<g clip-path="url(#pclip)">{"".join(inner)}</g>')
    card.style(".pShine{animation:pShine 5.2s ease-in-out infinite}"
               "@keyframes pShine{0%,60%{transform:translateX(0)}90%,100%{transform:translateX(900px)}}")
    # repo icon + name
    card.add(icon_centered("github", 40, 44, 26, DARK_TEXT))
    name_txt = f"{USERNAME}/{p['name']}"
    card.text(62, 52, name_txt, "BG", 800, 21, DARK_TEXT)
    # Public chip
    chip_w = text_width("Public", "FM", 400, 11.5) + 20
    nx = 62 + text_width(name_txt, "BG", 800, 21) + 14
    card.add(f'<rect x="{fnum(nx)}" y="34" width="{fnum(chip_w)}" height="22" rx="11" fill="none" stroke="{DARK_TEXT}" stroke-width="1.4"/>')
    card.text(nx+chip_w/2, 49, "Public", "FM", 400, 11.5, DARK_TEXT, anchor="middle")
    # stars
    card.add(glyph("star", W2-64, 44, 17, DARK_TEXT))
    card.text(W2-50, 50, str(p["stars"]), "BG", 700, 16, DARK_TEXT)
    # description (2 lines)
    lines = wrap_text(p["desc"], "BG", 500, 16.5, W2-64)
    for i, line in enumerate(lines[:2]):
        card.text(32, 96 + i*25, line, "BG", 500, 16.5, DARK_TEXT)
    # language pill
    ly = 168
    card.add(f'<circle cx="40" cy="{ly-5}" r="6" fill="{p["lang_color"]}" stroke="{DARK_TEXT}" stroke-width="1"/>')
    card.text(54, ly, p["lang"], "FM", 400, 13, DARK_TEXT)
    # tech chips
    x = 32
    ty = 196
    for label, slug in p["tech"]:
        tw = 30 + text_width(label, "FM", 400, 12) + 14
        card.add(f'<rect x="{fnum(x)}" y="{ty}" width="{fnum(tw)}" height="30" rx="15" fill="{DARK_TEXT}" opacity="0.14"/>')
        card.add(icon_centered(slug, x+17, ty+15, 17, DARK_TEXT))
        card.text(x+30, ty+20, label, "FM", 400, 12, DARK_TEXT)
        x += tw + 10
    return card.render()

# ---------------------------------------------------------------- buttons + footer
def card_button(label, slug, accent):
    H = 64
    card = Card(170, H, f"Link: {label}")
    # label may overflow at 170 wide for long names; shrink font if needed
    size = 15.5
    while text_width(label, "BG", 700, size) > 104 and size > 11:
        size -= 0.5
    if slug:
        hexcol = ICONS[slug]["hex"]
        if luminance(hexcol) < 0.12:
            hexcol = INK
        card.add(icon_centered(slug, 30, 32, 27, hexcol))
    elif label == "Portfolio":
        card.add(glyph("globe", 30, 32, 27, accent))
    elif label == "EduPredict":
        card.add(glyph("cap", 30, 32, 28, accent))
    else:
        card.add(glyph("calendar", 30, 32, 26, accent))
    card.text(50, 38, label, "BG", 700, size, INK)
    # glowing underline
    uw = min(text_width(label, "BG", 700, size), 104)
    card.defn(f'<linearGradient id="uglow" x1="0" y1="0" x2="1" y2="0">'
              f'<stop offset="0" stop-color="{accent}"/>'
              f'<stop offset="1" stop-color="{shade(accent, 1.4)}"/></linearGradient>')
    card.add(f'<rect x="50" y="46" width="{fnum(uw)}" height="3" rx="1.5" fill="url(#uglow)" class="uglow"/>')
    card.style(".uglow{animation:uglow 2.4s ease-in-out infinite}"
               "@keyframes uglow{0%,100%{opacity:.65}50%{opacity:1}}")
    return card.render()

def card_footer():
    H = 190
    card = Card(W, H, "Footer")
    size = 24
    cw = mono_char_width(size)
    tw = len(FOOTER_LINE) * cw
    x0 = (W - tw) / 2
    y = 92
    n = len(FOOTER_LINE)
    type_ms = n * 42
    hold_ms = 2600
    del_ms = n * 14
    pause_ms = 600
    total = type_ms + hold_ms + del_ms + pause_ms
    dur = total / 1000.0
    if STATIC:
        card.text(x0, y, FOOTER_LINE, "FM", 400, size, INK)
        card.add(f'<rect x="{fnum(x0+tw+4)}" y="{y-20}" width="{fnum(cw*0.92)}" height="26" fill="{TANGERINE}"/>')
    else:
        vals, times = ["0"], ["0"]
        for i in range(1, n+1):
            vals.append(fnum(i*cw)); times.append(f"{(i*42)/total:.4f}")
        vals.append(fnum(tw)); times.append(f"{(type_ms+hold_ms)/total:.4f}")
        for i in range(n-1, -1, -1):
            vals.append(fnum(i*cw)); times.append(f"{(type_ms+hold_ms+(n-i)*14)/total:.4f}")
        vals.append("0"); times.append("1")
        cv, ct = [], []
        for v, t in zip(vals, times):
            if ct and float(t) <= float(ct[-1]):
                continue
            cv.append(v); ct.append(t)
        card.defn(f'<clipPath id="ftclip"><rect x="{fnum(x0)}" y="{y-30}" width="0" height="44">'
                  f'<animate attributeName="width" dur="{fnum(dur)}s" repeatCount="indefinite" calcMode="discrete" '
                  f'values="{";".join(cv)}" keyTimes="{";".join(ct)}"/></rect></clipPath>')
        card.add('<g clip-path="url(#ftclip)">')
        card.text(x0, y, FOOTER_LINE, "FM", 400, size, INK)
        card.add("</g>")
        cvals = [fnum(x0+4)] + [fnum(x0+4+i*cw) for i in range(1, n+1)]
        cvals += [fnum(x0+4+tw)] + [fnum(x0+4+i*cw) for i in range(n-1, -1, -1)] + [fnum(x0+4)]
        card.add(f'<rect x="{fnum(x0+4)}" y="{y-20}" width="{fnum(cw*0.92)}" height="26" fill="{TANGERINE}">'
                 f'<animate attributeName="x" dur="{fnum(dur)}s" repeatCount="indefinite" calcMode="discrete" '
                 f'values="{";".join(cvals)}" keyTimes="{";".join(ct)}"/>'
                 f'<animate attributeName="opacity" dur="1.06s" repeatCount="indefinite" values="1;1;0;0" keyTimes="0;0.5;0.52;1"/>'
                 f'</rect>')
    card.text(W/2, 140, f"{NAME} · @{USERNAME} · {LOCATION}", "FM", 400, 12.5, MUTED, anchor="middle")
    # mini heat dots
    dots = []
    for i in range(24):
        col = HEAT[1 + (i * 7) % 5]
        dots.append(f'<rect x="{fnum(W/2 - 24*13/2 + i*13)}" y="156" width="9" height="9" rx="2.5" fill="{col}"/>')
    card.add("".join(dots))
    return card.render()

# ---------------------------------------------------------------- main
def main():
    os.makedirs(CARDS, exist_ok=True)
    data = load_data()
    avatar_img, avatar_uri = load_avatar(data)
    out = {}
    out["header.svg"] = card_header(data, avatar_img, avatar_uri)
    out["about.svg"] = card_about(avatar_uri)
    out["stack.svg"] = card_stack()
    out["stats.svg"] = card_stats(data)
    out["languages.svg"] = card_languages(data)
    out["streak.svg"] = card_streak(data)
    out["tetris.svg"] = card_tetris(data)
    out["activity.svg"] = card_activity(data)
    out["trophies.svg"] = card_trophies(data)
    out["achievements.svg"] = card_achievements(data)
    out["cp.svg"] = card_cp()
    for p in PROJECTS:
        out[f"project-{p['name']}.svg"] = card_project(p)
    for label, slug, url, accent in LINKS:
        out[f"btn-{label.lower()}.svg"] = card_button(label, slug, accent)
    out["footer.svg"] = card_footer()
    for fname, svg in out.items():
        path = os.path.join(CARDS, fname)
        with open(path, "w") as f:
            f.write(svg)
        print(f"wrote {fname} ({len(svg)//1024} KB)")
    print(f"done: {len(out)} cards, STATIC={STATIC}")

if __name__ == "__main__":
    main()
