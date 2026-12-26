# -*- coding: utf-8 -*-
"""Technical check of a rendered module video.

python tools/check_tech.py <video.mp4> <plan.json> <out.json>
Checks: 1920x1080 + audio track, duration = planned track duration +-1 s, integrated loudness -16.5 +-1 LUFS,
no black frames (>= 0.5 s), no silence >= 5 s. Exit 1 on any failure; the result is always written."""
import json, pathlib, re, subprocess, sys


def run(*a):
    return subprocess.run(a, capture_output=True, text=True, errors="replace")


def main(video, plan, out):
    v = pathlib.Path(video); p = json.loads(pathlib.Path(plan).read_text(encoding="utf-8")); fehler = []
    info = run("ffmpeg", "-hide_banner", "-i", str(v)).stderr
    mt = re.search(r"Duration:\s*(\d+):(\d+):([\d.]+)", info)
    dauer = int(mt[1]) * 3600 + int(mt[2]) * 60 + float(mt[3]) if mt else 0.0
    if not re.search(r"Video:.*\b1920x1080\b", info):
        fehler.append("not 1920x1080")
    if "Audio:" not in info:
        fehler.append("no audio track")
    if abs(dauer - p["gesamt"]) > 1.0:
        fehler.append(f"duration {dauer:.1f} s instead of {p['gesamt']:.1f} s")
    e = run("ffmpeg", "-hide_banner", "-i", str(v), "-vf", "scale=320:-1,blackdetect=d=0.5:pix_th=0.02", "-af", "ebur128,silencedetect=n=-50dB:d=5", "-f", "null", "-").stderr
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", e)
    laut = float(m[-1]) if m else None
    if laut is None or not -17.5 <= laut <= -15.5:
        fehler.append(f"loudness {laut} LUFS (target -16.5 +-1)")
    if "black_start" in e:
        fehler.append("black frames")
    if "silence_start" in e:
        fehler.append("silence over 5 s")
    res = dict(video=v.name, duration_s=round(dauer, 2), planned_s=p["gesamt"], lufs=laut, mb=round(v.stat().st_size / 1e6, 1), errors=fehler)
    pathlib.Path(out).write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps(res))
    return 1 if fehler else 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:4]))
