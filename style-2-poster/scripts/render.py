#!/usr/bin/env python3
"""Turns a reel folder into a finished 1080x1920 MP4. usage: render.py <reel folder> [--jobs 4]
Run voice.py first. Frames are split between several browsers, then joined with the sound."""
import argparse, base64, json, os, re, subprocess, sys, time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from playwright.sync_api import sync_playwright
from reelpage import open_reel


def part(a):
    folder, i, f0, f1 = a; out = Path(folder) / f"build/part{i}.mp4"
    with sync_playwright() as p:
        b, g = open_reel(p, folder)
        ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "image2pipe", "-framerate", "30", "-c:v", "mjpeg", "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-preset", "veryfast", "-tune", "animation", "-crf", "21", "-bf", "0", "-g", "60", "-flags", "+cgop", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-threads", "1", str(out)], stdin=subprocess.PIPE)
        for f in range(f0, f1): ff.stdin.write(base64.b64decode(g.evaluate(f"frame({f})").split(",")[1]))
        ff.stdin.close(); b.close()
        if ff.wait(): sys.exit("ffmpeg failed")
    return out.name


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("folder"); ap.add_argument("--jobs", type=int, default=min(4, os.cpu_count() or 1)); o = ap.parse_args()
    F = Path(o.folder); B = F / "build"; reel = json.loads((B / "timeline.json").read_text("utf8")); n = round(reel["dur"] * 30); t = time.time()
    with sync_playwright() as p:
        b, g = open_reel(p, F); (B / "events.json").write_text(json.dumps(g.evaluate("EVENTS"))); b.close()
    snd = subprocess.Popen([sys.executable, str(Path(__file__).parent / "sound.py"), str(F)])
    cut = [n * i // o.jobs for i in range(o.jobs + 1)]
    with ProcessPoolExecutor(o.jobs) as ex: names = list(ex.map(part, [(str(F), i, cut[i], cut[i + 1]) for i in range(o.jobs)]))
    if snd.wait(): sys.exit("sound failed")
    (B / "parts.txt").write_text("".join(f"file '{x}'\n" for x in names)); out = F / f"{F.resolve().name}.mp4"
    # Instagram asks for no edit lists, closed groups of pictures, and the index at the front
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-i", str(B / "parts.txt"), "-i", str(B / "mix.wav"), "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", "-shortest", "-use_editlist", "0", "-movflags", "+faststart", str(out)], check=True)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(out), "-frames:v", "1", "-q:v", "2", str(F / "cover.jpg")], check=True)
    print(out, f"{n} frames in {time.time()-t:.0f}s, {out.stat().st_size/1e6:.1f} MB")
