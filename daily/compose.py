"""Turns a short script (daily/queue/*.json) into a full style 2 reel: picks sizes, colours, cuts, shapes and sounds.
It refuses a script with a figure that has no source. See daily/README.md for the format."""
import json, re
from pathlib import Path
from PIL import Image, ImageFont

ROOT = Path(__file__).resolve().parent.parent / "style-2-poster"
CUTS = ROOT / "engine/cutouts"
MARK = re.compile(r"\[([^|\]]+)\|[^\]]+\]")
SAFE = 900  # widest line, in pixels


class ScriptError(Exception):
    pass


def shown(say):
    """The line as people read it: [₹58|fifty eight rupees] becomes ₹58."""
    return MARK.sub(r"\1", say)


def norm(s):
    return re.sub(r"[^a-z0-9₹%]", "", s.lower())


def figures(text):
    return re.findall(r"\d+(?:,\d+)*(?:\.\d+)?", text)


def check_facts(item):
    """Every figure on screen needs a source with a quote that holds it, or a sum that gives it."""
    ok = set()
    for f in item["facts"]:
        fig = figures(f["figure"])[0]
        if "calc" in f:
            if not re.fullmatch(r"[\d.+\-*/() ]+", f["calc"]):
                raise ScriptError(f"calc may only hold numbers: {f['calc']}")
            v, want = eval(f["calc"], {"__builtins__": {}}), float(fig.replace(",", ""))
            if abs(v - want) > max(.6, want * .025):
                raise ScriptError(f"{f['figure']} does not follow from {f['calc']} = {v:.2f}")
        elif not f.get("source", "").startswith("https://") or fig.replace(",", "") not in f.get("quote", "").replace(",", ""):
            raise ScriptError(f"{f['figure']} needs a source link and a quote that holds the figure")
        ok.add(fig)
    for s in item["scenes"]:
        for n in figures(shown(s["say"])):
            if n not in ok:
                raise ScriptError(f"no source for {n} in: {shown(s['say'])}")


def _font(w, cache={}):
    return cache.setdefault(w, ImageFont.truetype(str(ROOT / f"objects/fonts/InterTight-{w}.ttf"), 200))


def parse(line):
    """[(word, heavy)] for a line such as 'it earns *₹58*'."""
    out, heavy = [], False
    for t in line.split():
        end = False
        if t[0] in "*^": heavy, t = True, t[1:]
        if t[-1] in "*^": end, t = True, t[:-1]
        out.append((t, heavy)); heavy = heavy and not end
    return out


def width(line):
    """Width at size 1."""
    w = sum(_font(800 if h else 200).getlength(t) / 200 - len(t) * (.052 if h else .045) for t, h in parse(line))
    return w + .2 * (len(parse(line)) - 1)


def sizes(lines):
    out = []
    for l in lines:
        p = parse(l); heavy = all(h for _, h in p); short = len(l.strip("*^")) <= 8
        cap = 330 if heavy and short and figures(l) else 210 if heavy and short else 150 if heavy else 104
        out.append(min(cap, SAFE / width(l)))
    k = min(1, 620 / sum(out))
    return [round(s * k) for s in out]


def art(name):
    n, _, f = name.partition(":"); files = sorted(CUTS.glob(f"{n}_[0-9][0-9].webp"))
    if not files:
        raise ScriptError(f"there is no picture called {n}")
    w, h = Image.open(files[int(f or 0)]).size
    return n, int(f or 0), len(files), w / h


# who acts it with Gemini: the Kokoro voice that stands in for them on a day Gemini fails
ACTORS = {"Charon": "am_michael", "Kore": "af_heart"}


def actor(item):
    """Charon tells the story of a company or a big number. Kore speaks as the customer. The script's own choice wins."""
    if item.get("actor") in ACTORS: return item["actor"]
    customer = re.search(r"\byour\b", shown(item["scenes"][0]["say"]).lower()) or any(s.get("mood") == "annoyed" for s in item["scenes"])
    return "Kore" if customer else "Charon"


def compose(item):
    check_facts(item)
    beats, shots, ids = [], [], "abcdefghijklmnopqrstuvwxyz"
    looks = ["paper", "black", "paper", "accent", "black"]; dirs = ["left", "up", "left", "down"]
    for i, sc in enumerate(item["scenes"]):
        b = "s" + ids[i]; beats.append({"id": b, "gap": sc.get("gap", .16), "say": sc["say"], **({"mood": sc["mood"]} if sc.get("mood") else {})})
        toks = [norm(t) for t in shown(sc["say"]).split()]; k = 0
        for j, p in enumerate(sc["posters"]):
            first = norm(parse(p["lines"][0])[0][0])
            try:
                at = toks.index(first, k)
            except ValueError:
                raise ScriptError(f'"{p["lines"][0]}" does not start with a word that is still to be said in: {shown(sc["say"])}')
            k = at + sum(len(l.split()) for l in p["lines"]); word = parse(p["lines"][0])[0][0]
            when = lambda t: f"{b}:{norm(t)}" + (f":{toks[:at + 1].count(first)}" if norm(t) == first else "")
            n = len(shots); bg = p.get("bg") or looks[n % len(looks)]
            if shots and not p.get("bg") and bg == shots[-1]["bg"]: bg = "black" if bg != "black" else "paper"
            sz = sizes(p["lines"]); y = 292 + sz[0] * .74
            # commas and letters such as j and p hang below a big line, so the next line moves down
            gap = [0] + [round(a * (.17 if re.search(r"[,;gjpqy]", l) else .05)) if a > 1.3 * b_ else 0 for a, b_, l in zip(sz, sz[1:], p["lines"])]
            bottom = y + sum(s * .98 for s in sz[1:]) + sum(gap) + sz[-1] * .22
            lines = [[s, l, g] for s, l, g in zip(sz, p["lines"], gap)]
            shot = {"at": b if j == 0 else when(word) + "-0.1", "bg": bg, "in": dirs[n % 4], "text": [{"x": 540, "y": round(y), "align": "center", "lead": .98, "lines": lines}], "hits": []}
            if n == 0: shot["still"] = True
            top, floor = bottom + 45, 1490
            if p.get("art"):
                a, f, count, asp = art(p["art"]); h = min(floor - top, 900 / asp); cy = top + (floor - top) / 2 + (0 if h > 500 else -20)
                if p.get("fx") == "stack":
                    h = min(330, 640 / asp); step = h * .23; t0 = when(word)
                    shot["art"] = [{"src": a, "frame": f, "x": 540 + (-1) ** q * 14, "y": round(floor - h / 2 - q * step), "h": round(h), "rot": (-1) ** q * .02, "at": f"{t0}{q * .22 + .02:+.2f}", "in": "drop", "hit": f"impactplank-medium-00{q % 5}", "pitch": round(.8 + q * .06, 2)} for q in range(5)]
                else:
                    o = {"src": a, "x": 540, "y": round(cy), "h": round(h), "dy": -8, "dr": .02 * (-1) ** n}
                    if n and n % 3 != 1: o["in"] = "up"
                    if p.get("play") and count > 1: o["seq"] = [when(parse(p["lines"][-1])[-1][0]) + "-0.1", .5]
                    elif f: o["frame"] = f
                    shot["art"] = [o]
                    if bg == "paper":
                        r = min(390, max(250, h * .5))
                        shot["shapes"] = [{"type": "disc", "x": 540, "y": round(cy), "r": round(r)}] if n % 2 == 0 else [{"type": "box", "x": 590, "y": round(cy + 20), "w": round(r * 1.75), "h": round(r * 1.75), "dx": 9}]
                    if p.get("fx") == "fountain":
                        shot["art"].insert(0, {"type": "rain", "src": "coin", "up": 1, "x": 540, "y": round(cy - h * .2), "count": 22, "r": 56, "every": .06})
            elif p.get("fx") == "rain":
                shot["art"] = [{"type": "rain", "src": "coin", "count": max(8, int((1440 - bottom) * 1080 / 33000)), "r": 84, "floor": 1470, "every": .018, "seed": n + 3}]
            big = [(s, l) for s, l in zip(sz, p["lines"]) if figures(l) and all(h for _, h in parse(l))]
            if big:
                w = parse(big[0][1])[0][0]; shot["hits"].append([when(w), "impactpunch-heavy-001" if bg == "black" else "impactmetal-medium-002", .6, 1])
                if bg == "black" and p.get("art") and n % 2: shot["ghost"] = {"s": w.strip(".,"), "y": round(min(1200, top + 420)), "size": 430, "a": .1}
            shots.append(shot)
        if len(sc["posters"]) == 0: raise ScriptError("a scene has no poster")
    shots[-1]["pill"] = {"s": "Tell me in the comments", "x": 540, "y": 1455, "at": shots[-1]["at"].split("-0.1")[0] + "+0.9"}
    for a in shots[-1].get("art", []): a["h"] = round(a["h"] * .88); a["y"] -= 50
    if _font(700).getlength(item["footnote"]) / 200 * 23 > 980: raise ScriptError("the footnote is too long")
    return {"title": item["title"], "actor": actor(item), "voice": ACTORS[actor(item)], "speed": 1.18, "header": ["Money stories", item["header"]], "footnote": item["footnote"], "beats": beats, "shots": shots}
