#!/usr/bin/env python3
"""Turns raw colour renders into cut-outs: black and white with contrast, accent parts kept in the accent colour, trimmed.
usage: cutouts.py <raw folder> <engine/cutouts folder>   (needs only pillow and numpy)"""
import json, re, sys
from collections import defaultdict
from pathlib import Path
import numpy as np
from PIL import Image
src, out = Path(sys.argv[1]), Path(sys.argv[2]); ACC = np.array([255, 74, 0], np.float32); g = defaultdict(list)
for f in sorted(src.glob("*_*.png")): g[re.sub(r"_\d+$", "", f.stem)].append(f)
for n, fs in g.items():
    ims = [Image.open(f).convert("RGBA") for f in fs]; bb = [i.getchannel("A").point(lambda v: 255 * (v > 6)).getbbox() for i in ims]
    box = (min(b[0] for b in bb), min(b[1] for b in bb), max(b[2] for b in bb), max(b[3] for b in bb))
    for i, im in enumerate(ims):
        a = np.asarray(im.crop(box)).astype(np.float32); c = a[..., :3]; y = c @ np.array([.3, .59, .11], np.float32); sat = c.max(-1) - c.min(-1)
        m = np.clip((sat - 25) / 50, 0, 1)[..., None]; v = y / 255; v = np.clip(v * v * (3 - 2 * v) * .55 + v * .47, 0, 1); grey = np.repeat(v[..., None] * 255, 3, -1)
        k = np.clip(c.max(-1, keepdims=True) / 245, 0, 1.0); col = ACC * k + np.clip(c.min(-1, keepdims=True) - 150, 0, 105) * .9
        o = np.clip(grey * (1 - m) + col * m, 0, 255); Image.fromarray(np.dstack([o, a[..., 3]]).astype(np.uint8)).save(out / f"{n}_{i:02d}.webp", quality=90, method=2)
names = defaultdict(list)
for f in sorted(out.glob("*.webp")): names[re.sub(r"_\d+$", "", f.stem)].append(f.name)
(out / "index.js").write_text("window.CUTOUTS=" + json.dumps(names)); print({k: len(v) for k, v in names.items()})
