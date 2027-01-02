#!/usr/bin/env python3
"""A sheet of still frames, to check a reel before rendering. usage: stills.py <reel folder> <out.jpg> <seconds> ..."""
import base64, io, sys
from PIL import Image
from playwright.sync_api import sync_playwright
from reelpage import open_reel
folder, out, times = sys.argv[1], sys.argv[2], [float(v) for v in sys.argv[3:]]
with sync_playwright() as p:
    b, g = open_reel(p, folder); ims = []
    for t in times:
        ims.append(Image.open(io.BytesIO(base64.b64decode(g.evaluate(f"frame({round(t*30)})").split(",")[1]))).resize((432, 768)))
    b.close()
n = min(5, len(ims)); s = Image.new("RGB", (n * 440, -(-len(ims) // n) * 776), "white")
for i, m in enumerate(ims):
    s.paste(m, (i % n * 440, i // n * 776))
s.save(out, quality=88)
