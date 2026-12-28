#!/bin/sh
# usage: ./make.sh reels/no-cost-emi-poster      speaks, times, draws and mixes one reel
set -e; cd "$(dirname "$0")"; P=.venv/bin/python; [ -x $P ] || P=python3
$P scripts/voice.py "$1" && $P scripts/render.py "$1"
