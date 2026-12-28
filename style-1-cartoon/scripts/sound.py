#!/usr/bin/env python3
"""Mixes voice, effects and music. usage: sound.py <reel folder> (build/events.json comes from render.py)
Effects: Kenney CC0 recordings in sfx/. Music: written in code here, so there is nothing to license."""
import json, re, subprocess, sys, wave
from pathlib import Path
import numpy as np
from scipy.signal import butter, resample, resample_poly, sosfilt
ROOT = Path(__file__).resolve().parent.parent; SR = 44100
B = Path(sys.argv[1]) / "build"; reel = json.loads((B / "timeline.json").read_text("utf8")); N = int(reel["dur"] * SR)
rng = np.random.default_rng(4)
filt = lambda x, f, k: sosfilt(butter(2, f, k, fs=SR, output="sos"), x)


def load(p, sr=SR):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-ar", str(sr), "-ac", "1", "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(r, "<f4").copy()


def put(buf, t, s, g=1.):
    i = max(0, int(t * SR)); j = min(N, i + len(s))
    if j > i: buf[i:j] += s[: j - i] * g


voice = load(B / "voice.wav"); voice = np.pad(voice, (0, max(0, N - len(voice))))[:N]
fx = np.zeros(N); cache = {}
for e in json.loads((B / "events.json").read_text()):
    if e["k"] == "whoosh":
        m = int(.42 * SR); s = filt(rng.standard_normal(m), [350, 2600], "band") * np.exp(-np.linspace(-2.2, 2.2, m) ** 2); put(fx, e["t"] - .2, s, .30 * e["g"]); continue
    if e["k"] == "auto":  # a small putt-putt engine passing
        m = int(3.6 * SR); k = np.arange(m) / SR; s = np.sign(np.sin(2 * np.pi * 27 * k)) * np.exp(-((k * 27) % 1) * 5); put(fx, e["t"], filt(s, 420, "low") * np.interp(k, [0, 1.6, 3.6], [0, 1, 0]), .16 * e["g"]); continue
    if e["k"] not in cache:
        a = load(next(p for p in [ROOT / "sfx" / f"{e['k']}.ogg"] if p.exists())); cache[e["k"]] = a / np.abs(a).max()
    a = cache[e["k"]]; put(fx, e["t"], resample(a, max(8, int(len(a) / e["pitch"]))), .42 * e["g"])
# light, bouncy pizzicato loop: C, A minor, F, G at 112 bpm
mu = np.zeros(N); beat = 60 / 112; hz = lambda n: 440 * 2 ** ((n - 69) / 12)


def pluck(n, d, bright):
    k = np.arange(int(d * SR)) / SR; f = hz(n)
    return sum(np.sin(2 * np.pi * f * h * k) * np.exp(-k * (5 + 3.5 * h)) / h ** bright for h in range(1, 6)) * np.minimum(1, k / .004)


t, bar = 0., 0
while t < reel["dur"]:
    ch = [[48, 64, 67, 72], [45, 64, 69, 72], [41, 65, 69, 72], [43, 62, 67, 71]][bar % 4]
    for q, n, g in [(0, ch[0], .5), (2, ch[0] + 7, .36)]: put(mu, t + q * beat, pluck(n, .7, 1.5), g)
    for q, n, g in [(.5, 1, .2), (1, 2, .24), (1.5, 3, .2), (2.5, 2, .2), (3, 3, .24), (3.5, 1, .18)]: put(mu, t + q * beat, pluck(ch[n], .5, 1.9), g)
    for q in (1, 3): put(mu, t + q * beat, filt(rng.standard_normal(2600), 5000, "high") * np.exp(-np.arange(2600) / 420), .05)
    t += 4 * beat; bar += 1
env = sosfilt(butter(1, 5, "low", fs=SR, output="sos"), np.abs(voice)); duck = 1 - .5 * np.clip(env / .06, 0, 1)
fade = np.minimum(1, (N - np.arange(N)) / (.5 * SR))
mix = voice * .85 + fx * (1 - .25 * np.clip(env / .06, 0, 1)) + mu * .20 * duck * fade
mix = np.tanh(mix * 1.05); pcm = (np.stack([mix, mix], 1) * .95 * 32767).astype("<i2")
raw = B / "mix_raw.wav"
with wave.open(str(raw), "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
m = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(raw), "-af", "loudnorm=I=-14:TP=-1.5:LRA=9:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
j = json.loads(re.search(r'\{[^{}]*"input_i"[^{}]*\}', m)[0])
af = f"loudnorm=I=-14:TP=-1.5:LRA=9:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true"
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(raw), "-af", af, "-ar", "48000", str(B / "mix.wav")], check=True)
