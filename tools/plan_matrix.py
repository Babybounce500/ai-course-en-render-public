# -*- coding: utf-8 -*-
"""Builds the job matrix. Input via env MODULS (validated here, never interpolated into a shell).
'all' -> every data/<N>/ folder; otherwise a list of numbers separated by commas/spaces. Smallest modules first.
Writes matrix=<json> to $GITHUB_OUTPUT (or prints it)."""
import json, os, pathlib, re, sys

raw = os.environ.get("MODULS", "").strip()
data = pathlib.Path(__file__).resolve().parent.parent / "data"
have = sorted(int(p.name) for p in data.iterdir() if p.is_dir() and p.name.isdigit() and (p / "modul.json").exists())
if raw.lower() == "all":
    want = have
elif re.fullmatch(r"[0-9]{1,3}([ ,]+[0-9]{1,3})*", raw):
    want = sorted({int(x) for x in re.split(r"[ ,]+", raw)})
else:
    sys.exit("invalid input: use 'all' or numbers separated by commas/spaces")
missing = [n for n in want if n not in have]
if missing:
    sys.exit(f"no data folder for module(s): {missing}")
if not want:
    sys.exit("nothing to render")
size = lambda n: sum(f.stat().st_size for f in (data / str(n) / "audio").glob("*"))
want.sort(key=size)   # small modules first
m = json.dumps(want)
print("modules (small first):", m)
if os.environ.get("GITHUB_OUTPUT"):
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
        f.write(f"matrix={m}\n")
