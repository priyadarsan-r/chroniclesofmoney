#!/usr/bin/env python3
"""Copies the shots, header and footnote from reel.json into build/timeline, so layout changes need no new voice."""
import json, sys
from pathlib import Path
R = Path(sys.argv[1]); a = json.loads((R / "reel.json").read_text("utf8")); p = R / "build" / "timeline.json"; t = json.loads(p.read_text("utf8"))
for k in ("shots", "header", "footnote", "palette"):
    if k in a: t[k] = a[k]
s = json.dumps(t, ensure_ascii=False); p.write_text(s, "utf8"); (R / "build" / "timeline.js").write_text("window.REEL=" + s, "utf8")
