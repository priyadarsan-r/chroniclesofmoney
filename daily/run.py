#!/usr/bin/env python3
"""Makes the next reel in daily/queue and posts it. usage: run.py [--dry] [--only NAME] [--out FOLDER]
--dry makes the video and caption but never posts, and leaves the queue as it is."""
import argparse, datetime as dt, json, shutil, subprocess, sys
from pathlib import Path
import publish
from caption import caption
from compose import ScriptError, check_facts, compose

HERE = Path(__file__).resolve().parent; STUDIO = HERE.parent / "style-2-poster"; LOG = HERE / "posted.json"
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))


def step(name, *a):
    subprocess.run([sys.executable, str(STUDIO / "scripts" / name), *map(str, a)], check=True, cwd=STUDIO)


def make(src):
    item = json.loads(src.read_text("utf8")); text = caption(item); folder = STUDIO / "reels" / ("daily-" + src.stem); folder.mkdir(exist_ok=True)
    if "reel" in item:  # a reel with hand-made shots
        check_facts(item); reel = json.loads((STUDIO / "reels" / item["reel"] / "reel.json").read_text("utf8"))
    else:
        reel = compose(item)
    (folder / "reel.json").write_text(json.dumps(reel, ensure_ascii=False, indent=1), "utf8"); (folder / "caption.txt").write_text(text, "utf8")
    step("voice.py", folder)
    dur = json.loads((folder / "build/timeline.json").read_text("utf8"))["dur"]
    if not 12 <= dur <= 60: raise ScriptError(f"the reel is {dur:.0f} s long, it should be 12 to 60")
    step("render.py", folder)
    return item, text, folder / f"{folder.name}.mp4", folder / "cover.jpg"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--dry", action="store_true"); ap.add_argument("--only"); ap.add_argument("--out"); o = ap.parse_args()
    if not o.dry and not publish.READY:
        print("::notice title=Posting is off::IG_USER_ID and IG_ACCESS_TOKEN are not saved in this repository yet."); return
    log = json.loads(LOG.read_text("utf8")) if LOG.exists() else []; today = dt.datetime.now(IST).date().isoformat(); done = {x["title"] for x in log}
    todo = [p for p in sorted((HERE / "queue").glob("*.json")) if not o.only or o.only in p.stem]
    for src in todo:
        head = json.loads(src.read_text("utf8"))
        if head["title"] in done: print("already posted:", src.name); continue
        if head.get("use_by", "9999") < today: print("::warning::out of date, skipped:", src.name); continue
        try:
            item, text, video, cover = make(src)
        except (ScriptError, subprocess.CalledProcessError) as e:
            print(f"::warning title=Reel skipped::{src.name}: {e}"); continue
        print("\n" + text + "\n")
        if o.out:
            Path(o.out).mkdir(parents=True, exist_ok=True); [shutil.copy(f, Path(o.out) / (src.stem + s)) for f, s in ((video, ".mp4"), (cover, ".jpg"), (video.parent / "caption.txt", ".txt"))]
        if o.dry: return
        print('posting to @' + str(publish.graph('GET', publish.USER, fields='username').get('username')))
        mid = publish.already_posted(item["title"]) or publish.publish(video, cover, text)
        log.append({"title": item["title"], "file": src.name, "id": mid, "posted": dt.datetime.now(IST).isoformat(timespec="minutes")})
        LOG.write_text(json.dumps(log, ensure_ascii=False, indent=1) + "\n", "utf8"); shutil.move(src, HERE / "posted" / src.name); print("posted:", item["title"]); return
    sys.exit("There is no reel ready to post. Add scripts to daily/queue.")


main()
