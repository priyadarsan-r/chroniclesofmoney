"""Opens a reel in headless Chrome."""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent


def open_reel(p, folder):
    b = p.chromium.launch(args=["--allow-file-access-from-files"]); g = b.new_page(viewport={"width": 1080, "height": 1920})
    g.on("pageerror", lambda e: print("page error:", e, file=sys.stderr))
    tl = (Path(folder).resolve() / "build/timeline.js").as_uri()
    g.goto((ROOT / "engine/index.html").as_uri() + "?reel=" + tl)
    g.wait_for_function("window.READY||window.FAILED", timeout=60000)
    if g.evaluate("window.FAILED||''"):
        sys.exit("the reel did not load: " + g.evaluate("window.FAILED"))
    return b, g
