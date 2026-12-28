#!/usr/bin/env python3
"""Speaks a reel's script and times every word.
usage: voice.py <reel folder> [--voice NAME]
Voice: Kokoro-82M (Apache-2.0) via kokoro-onnx (MIT). Word timing: pocketsphinx (BSD).
In reel.json, [₹596|five hundred ninety six rupees] shows the left side and speaks the right."""
import argparse, json, re, wave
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


def align(a, words):
    pcm = (np.clip(resample_poly(np.pad(a, (4800, 4800)), 2, 3), -1, 1) * 32767).astype("<i2").tobytes()
    d = Decoder(samprate=16000, loglevel="FATAL", bestpath=False)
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


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("folder"); ap.add_argument("--voice")
    o = ap.parse_args(); folder = Path(o.folder); reel = json.loads((folder / "reel.json").read_text("utf8"))
    voice = o.voice or reel["voice"]
    k = Kokoro(str(ROOT / "models/kokoro.onnx"), str(ROOT / "models/voices.bin"))
    t, parts, beats = LEAD, [np.zeros(int(LEAD * SR), np.float32)], []
    for b in reel["beats"]:
        toks = tokens(b["say"])
        a, _ = k.create(" ".join(x[2] for x in toks), voice=voice, speed=reel.get("speed", 1), lang="en-gb" if voice[0] == "b" else "en-us")
        a = trim(np.asarray(a, np.float32)); words = align(a, [w for x in toks for w in x[1]])
        words = [[w, round(s + t, 3), round(e + t, 3)] for w, s, e in words]
        caps, i = [], 0
        for shown, spoken, _ in toks:
            n = len(spoken); caps.append([shown, words[i][1], words[i + n - 1][2]]); i += n
        n = int(b.get("gap", .3) * SR); d = (len(a) + n) / SR
        beats.append({**b, "start": round(t, 3), "end": round(t + d, 3), "voiceEnd": round(t + len(a) / SR, 3), "words": words, "caps": caps})
        parts += [a, np.zeros(n, np.float32)]; t += d
        print(f"{b['id']:9} {beats[-1]['start']:6.2f} to {beats[-1]['end']:6.2f}")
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
