#!/usr/bin/env python3
"""Speaks a reel's script with feeling and times every word.
usage: voice.py <reel folder> [--voice NAME] [--engine gemini|kokoro]
With GEMINI_API_KEY set, Gemini acts out every line in its mood. Without it, or if it fails, Kokoro-82M (Apache-2.0) speaks,
with the pace and pauses of the mood. Word timing: pocketsphinx (BSD).
In reel.json, [₹596|five hundred ninety six rupees] shows the left side and speaks the right.
A beat can have "mood" (a name from MOODS, or your own words for Gemini). Without one, the line itself decides."""
import argparse, base64, io, json, os, re, sys, time, urllib.error, urllib.request, wave
from pathlib import Path
import numpy as np
from scipy.signal import resample_poly
from kokoro_onnx import Kokoro
from pocketsphinx import Decoder

ROOT = Path(__file__).resolve().parent.parent
SR, LEAD = 24000, 0.12


def tokens(say):
    """[(shown, [spoken words])]"""
    out = []
    for m in re.finditer(r"\[([^|\]]+)\|([^\]]+)\]([^\s\[]*)|(\S+)", say):
        if m[4]:
            out.append((m[4], m[4]))
        else:
            out.append((m[1] + m[3], m[2] + m[3]))
    return [(a, re.findall(r"[a-z']+", b.lower().replace("’", "'").replace("-", " ")), b) for a, b in out]


def trim(a, floor=.006):
    i = np.where(np.abs(a) > floor)[0]
    return a[max(0, i[0] - 480): i[-1] + 1200]


# words the dictionary lacks, in ARPAbet
SAY = {"crore": "K R AO R", "crores": "K R AO R Z", "lakh": "L AE K", "lakhs": "L AE K S", "swiggy": "S W IH G IY", "swiggy's": "S W IH G IY Z", "zomato": "Z OW M AA T OW", "amul": "AH M UH L",
       "udgam": "UH D G AH M", "rupee": "R UW P IY", "rupees": "R UW P IY Z", "blinkit": "B L IH NG K IH T", "zepto": "Z EH P T OW", "paise": "P AY S AH", "litre": "L IY T ER", "litres": "L IY T ER Z", "recharges": "R IY CH AA R JH AH Z", "ood": "UH D"}


def align(a, words):
    pcm = (np.clip(resample_poly(np.pad(a, (4800, 4800)), 2, 3), -1, 1) * 32767).astype("<i2").tobytes()
    # a wide search: the normal one loses its way on a lively voice with long pauses
    d = Decoder(samprate=16000, loglevel="FATAL", bestpath=False, beam=1e-120, wbeam=1e-100, pbeam=1e-120)
    for w in {w for w in words if w in SAY}:
        if not d.lookup_word(w): d.add_word(w, SAY[w])
    known = [w for w in words if d.lookup_word(w)]
    if len(known) != len(words):
        print("  words the aligner does not know (timing is estimated):", set(words) - set(known))
    d.set_align_text(" ".join(known)); d.start_utt(); d.process_raw(pcm, full_utt=True); d.end_utt()
    seg = [(re.sub(r"\(\d+\)", "", s.word), s.start_frame / 100 - .2, (s.end_frame + 1) / 100 - .2) for s in d.seg() or [] if s.word[0] not in "<["]
    if [s[0] for s in seg] != known:
        raise SystemExit("alignment failed for: " + " ".join(words))
    out, k = [], 0
    for w in words:
        if k < len(seg) and seg[k][0] == w:
            out.append([w, *seg[k][1:]]); k += 1
        else:
            t = out[-1][2] if out else 0
            out.append([w, t, seg[k][1] if k < len(seg) else len(a) / SR])
    return out


# name: (how Gemini should act it, Kokoro speed, pause after a sentence in seconds)
MOODS = {
    "surprised": ("genuinely surprised, as if you just found this out", 1.08, .30),
    "shocked": ("shocked, almost laughing in disbelief", 1.04, .36),
    "curious": ("curious and puzzled, thinking aloud, rising at the question", 1.05, .34),
    "secretive": ("leaning in and lowering your voice, sharing a secret", 1.0, .32),
    "serious": ("calm and serious, slowing down on the numbers", 1.02, .30),
    "excited": ("excited and quick, with a big smile", 1.16, .20),
    "playful": ("playful and teasing, with a little smile", 1.1, .24),
    "annoyed": ("mildly annoyed, like a customer who has just seen the bill", 1.08, .28),
    "warm": ("warm and friendly, really wanting to hear the answer", 1.04, .28),
    "clear": ("clear and lively, explaining it to a friend", 1.12, .24),
}
MODEL = os.environ.get("GEMINI_TTS_MODEL", "gemini-3.8-flash-tts")


def mood_of(b, i, n):
    """The mood written in the script, or one that fits the line."""
    if b.get("mood"): return b["mood"]
    t = b["say"].lower()
    if i == n - 1: return "warm"
    if i == 0: return "surprised"
    if "?" in t: return "curious"
    if "!" in t: return "excited"
    if re.search(r"\b(but|not|extra|total|fee|fees|smaller|more than)\b", t): return "annoyed" if "fee" in t or "smaller" in t else "serious"
    return "clear"


def spoken(b):
    return " ".join(x[2] for x in tokens(b["say"]))


def gemini(parts, voice, lang):
    """parts: [(text, style)]. Returns the sound as floats at SR."""
    body = {"contents": [{"role": "user", "parts": [{"text": t, "speechMetadata": {"style": s}} for t, s in parts]}],
            "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {"languageCode": lang, "voiceConfig": {"voice": voice} if voice.startswith("voice") else {"prebuiltVoiceConfig": {"voiceName": voice}}}}}
    for n in range(4):
        try:
            q = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent", json.dumps(body).encode(), {"Content-Type": "application/json", "x-goog-api-key": os.environ["GEMINI_API_KEY"].strip()})
            r = json.load(urllib.request.urlopen(q, timeout=240)); break
        except urllib.error.HTTPError as e:
            why = e.read().decode("utf8", "replace")[:400]
            if e.code not in (429, 500, 503) or n == 3: raise RuntimeError(f"Gemini {e.code}: {why}")
            time.sleep(20 * (n + 1))
    d = next((p["inlineData"] for p in r["candidates"][0]["content"]["parts"] if "inlineData" in p), None)
    if not d: raise RuntimeError("Gemini sent no sound")
    raw = base64.b64decode(d["data"])
    if raw[:4] == b"RIFF":
        with wave.open(io.BytesIO(raw)) as w: rate, raw = w.getframerate(), w.readframes(w.getnframes())
    else:
        rate = int((re.search(r"rate=(\d+)", d.get("mimeType", "")) or [0, SR])[1])
    a = np.frombuffer(raw[: len(raw) // 2 * 2], "<i2").astype(np.float32) / 32768
    return a if rate == SR else resample_poly(a, SR, rate).astype(np.float32)


def act(beats, voice, lang):
    """All lines in one go, so the voice flows from one to the next. Returns [(sound, word times)] per beat."""
    n = len(beats); style = lambda i, b: MOODS.get(mood_of(b, i, n), (mood_of(b, i, n),))[0]
    a = trim(gemini([(spoken(b), style(i, b)) for i, b in enumerate(beats)], voice, lang))
    lines = [[w for x in tokens(b["say"]) for w in x[1]] for b in beats]; total = sum(map(len, lines))
    if not .16 < len(a) / SR / total < .75: raise RuntimeError(f"{len(a) / SR:.0f} s for {total} words cannot be right")
    words = align(a, [w for l in lines for w in l]); out, k, cut = [], 0, 0
    for i, l in enumerate(lines):
        w = words[k: k + len(l)]; k += len(l)
        end = len(a) if i == n - 1 else int((w[-1][2] + words[k][1]) / 2 * SR)  # cut in the middle of the pause
        out.append((a[cut:end], [[x, s - cut / SR, e - cut / SR] for x, s, e in w])); cut = end
    return out


def read(k, b, i, n, voice):
    """Kokoro says each sentence by itself, with the mood's pace and a real pause in between."""
    _, speed, pause = MOODS.get(mood_of(b, i, n), MOODS["clear"]); toks = tokens(b["say"]); parts, words, group, t = [], [], [], 0
    for j, x in enumerate(toks):
        group.append(x)
        if x[2][-1] in ".?!" or j == len(toks) - 1:
            text = " ".join(g[2] for g in group); a, _ = k.create(text, voice=voice, speed=speed, lang="en-gb" if voice[0] == "b" else "en-us"); a = trim(np.asarray(a, np.float32))
            words += [[w, s + t, e + t] for w, s, e in align(a, [w for g in group for w in g[1]])]; group = []
            rest = 0 if j == len(toks) - 1 else pause * (1.25 if text[-1] == "?" else 1); parts += [a, np.zeros(int(rest * SR), np.float32)]; t += len(a) / SR + int(rest * SR) / SR
    return np.concatenate(parts), words


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("folder"); ap.add_argument("--voice"); ap.add_argument("--engine", choices=["gemini", "kokoro"])
    o = ap.parse_args(); folder = Path(o.folder); reel = json.loads((folder / "reel.json").read_text("utf8"))
    n, done = len(reel["beats"]), None
    if (o.engine or "gemini") == "gemini" and os.environ.get("GEMINI_API_KEY", "").strip():
        voice = o.voice or os.environ.get("REEL_VOICE") or reel.get("actor", "Charon")
        for go in range(3):
            try:
                done = act(reel["beats"], voice, reel.get("accent", "en-IN")); print("voice: Gemini,", voice); break
            except (RuntimeError, SystemExit, OSError, KeyError, IndexError, ValueError) as e:
                print(f"::warning title=Gemini voice::{e}")
    if done is None:
        if o.engine == "gemini": sys.exit("Gemini could not speak this reel")
        voice = o.voice or reel["voice"]; k = Kokoro(str(ROOT / "models/kokoro.onnx"), str(ROOT / "models/voices.bin"))
        done = [read(k, b, i, n, voice) for i, b in enumerate(reel["beats"])]; print("voice: Kokoro,", voice)
    t, parts, beats = LEAD, [np.zeros(int(LEAD * SR), np.float32)], []
    for i, b in enumerate(reel["beats"]):
        toks = tokens(b["say"]); a, words = done[i]
        words = [[w, round(s + t, 3), round(e + t, 3)] for w, s, e in words]
        caps, q = [], 0
        for shown, spoken, _ in toks:
            n = len(spoken); caps.append([shown, words[q][1], words[q + n - 1][2]]); q += n
        n = int((b.get("gap", .3) if voice[2:3] == "_" or i == len(reel["beats"]) - 1 else .04) * SR); d = (len(a) + n) / SR
        beats.append({**b, "start": round(t, 3), "end": round(t + d, 3), "voiceEnd": round(t + len(a) / SR, 3), "words": words, "caps": caps})
        parts += [a, np.zeros(n, np.float32)]; t += d
        print(f"{b['id']:9} {mood_of(b, i, len(reel['beats'])):10} {beats[-1]['start']:6.2f} to {beats[-1]['end']:6.2f}")
    a = np.concatenate(parts); a = a / np.abs(a).max() * .9
    build = folder / "build"; build.mkdir(exist_ok=True)
    with wave.open(str(build / "voice.wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((a * 32767).astype("<i2").tobytes())
    beats[0]["start"] = 0
    out = {**reel, "beats": beats, "dur": round(np.ceil(t * 30) / 30, 4)}
    (build / "timeline.js").write_text("window.REEL=" + json.dumps(out, ensure_ascii=False), "utf8")
    (build / "timeline.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), "utf8")
    print("length", out["dur"], "s")


main()
