#!/usr/bin/env python3
"""Style 3 sound. Mixes voice, effects and music. usage: sound.py <reel folder> (build/events.json comes from render.py)
Effects: made with Earshot (MIT, the sounds are ours to use) in sfx/, and Kenney CC0 recordings in style 2.
The loudest moment of an effect, not its first sample, lands on the picture. Music: written in code here, so there is nothing to license."""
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


def peak(a):
    return int(np.convolve(a * a, np.ones(441) / 441, "same").argmax())


voice = load(B / "voice.wav"); voice = np.pad(voice, (0, max(0, N - len(voice))))[:N]
fx = np.zeros(N); cache = {}; drops = []
for e in json.loads((B / "events.json").read_text()):
    if e["k"] == "drop": drops.append(e["t"]); continue
    if e["k"] == "whoosh":
        m = int(.32 * SR); s = filt(rng.standard_normal(m), [350, 2600], "band") * np.exp(-np.linspace(-2.2, 2.2, m) ** 2); put(fx, e["t"] - .16, s, .30 * e["g"]); continue
    if e["k"] == "auto":  # a small putt-putt engine passing
        m = int(3.6 * SR); k = np.arange(m) / SR; s = np.sign(np.sin(2 * np.pi * 27 * k)) * np.exp(-((k * 27) % 1) * 5); put(fx, e["t"], filt(s, 420, "low") * np.interp(k, [0, 1.6, 3.6], [0, 1, 0]), .16 * e["g"]); continue
    if e["k"] not in cache:
        a = load(next(p for p in [ROOT / "sfx" / f"{e['k']}.ogg", ROOT.parent / "style-2-poster/sfx" / f"{e['k']}.ogg"] if p.exists())); a = a / np.abs(a).max(); cache[e["k"]] = (a, peak(a) if "-" in e["k"] and (ROOT / "sfx" / f"{e['k']}.ogg").exists() else 0)
    a, at = cache[e["k"]]; lead = at / e["pitch"] / SR; cut = max(0, lead - e["t"])
    if cut: a = a[int(cut * e["pitch"] * SR):]  # an effect whose peak comes at the very start of the reel
    put(fx, max(0, e["t"] - lead), resample(a, max(8, int(len(a) / e["pitch"]))), .42 * e["g"])
# tight, sparse beat: kick, rim, hats and a low plucked bass at 124 bpm
mu = np.zeros(N); beat = 60 / 124; hz = lambda n: 440 * 2 ** ((n - 69) / 12)
k = np.arange(int(.3 * SR)) / SR; kick = np.sin(2 * np.pi * (46 * k + 5.2 * (1 - np.exp(-k * 32)))) * np.exp(-k * 13)
noise = rng.standard_normal(8000); hat = filt(noise, 7500, "high") * np.exp(-np.arange(8000) / 700); rim = filt(noise, [1500, 4200], "band") * np.exp(-np.arange(8000) / 1100)


def bass(n, d=.34):
    k = np.arange(int(d * SR)) / SR; f = hz(n)
    return sum(np.sin(2 * np.pi * f * h * k) * np.exp(-k * (6 + 5 * h)) / h for h in range(1, 7)) * np.minimum(1, k / .004)


t, bar = 0., 0
while t < reel["dur"]:
    r = [40, 40, 43, 38][bar // 2 % 4]
    for q in range(4): put(mu, t + q * beat, kick, .62)
    for q in (1, 3): put(mu, t + q * beat, rim, .20)
    for q in range(8): put(mu, t + (q * .5 + .25) * beat, hat, .05); put(mu, t + (q * .5) * beat, hat, .09 if q % 2 else .03)
    for q, n in [(.5, 0), (1.5, 0), (2.25, 12), (2.75, 0), (3.5, 7)]: put(mu, t + q * beat, bass(r + n), .30)
    t += 4 * beat; bar += 1
env = sosfilt(butter(1, 5, "low", fs=SR, output="sos"), np.abs(voice)); duck = 1 - .5 * np.clip(env / .06, 0, 1)
for d in drops:  # the music holds its breath before an answer is shown
    k = np.arange(N) / SR; mu *= np.interp(k, [d - .75, d - .6, d - .02, d + .02], [1, 0, 0, 1])
fade = np.minimum(1, (N - np.arange(N)) / (.15 * SR))
mix = voice * .85 + fx * (1 - .25 * np.clip(env / .06, 0, 1)) + mu * .20 * duck * fade
mix = np.tanh(mix * 1.05); pcm = (np.stack([mix, mix], 1) * .95 * 32767).astype("<i2")
raw = B / "mix_raw.wav"
with wave.open(str(raw), "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
m = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(raw), "-af", "loudnorm=I=-14:TP=-2.5:LRA=9:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
j = json.loads(re.search(r'\{[^{}]*"input_i"[^{}]*\}', m)[0])
af = f"loudnorm=I=-14:TP=-2.5:LRA=9:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true"
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(raw), "-af", af, "-ar", "48000", str(B / "mix.wav")], check=True)
