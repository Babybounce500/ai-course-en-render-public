# -*- coding: utf-8 -*-
"""Pack one module from the local working folder into data/<N>/ (run locally, not in Actions).

  python tools/pack_modul.py <N> --root <course-root>

Reads (relative to --root):
  work/anim-en/inhalt/modul_<N>.json        deck JSON
  work/audio/en/Modul_<NN>/Folie_<NNN>.wav  narration (lossless -> FLAC)
  en/voiceover/<N>.txt                      narration text
  work/anim-en/_anim/m<N>/woerter.json      word timings (optional, precomputed)
  work/anim-en/bilder/{zuordnung.json,pool2.json,pool2/}  images used by this module only
  work/anim-en/demos/<name>.html            demos used by this module only
Refuses modules on hold.
"""
import argparse, json, pathlib, re, shutil, subprocess, sys

EXTRA_HOLD = {131, 91, 92, 93, 94, 95, 96}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("module", type=int)
    ap.add_argument("--root", required=True)
    a = ap.parse_args()
    n, root = a.module, pathlib.Path(a.root)
    hold = set(json.loads((root / "tools/hold.json").read_text(encoding="utf-8"))["modules"]) | EXTRA_HOLD
    if n in hold:
        sys.exit(f"module {n} is on hold, not packed")
    here = pathlib.Path(__file__).resolve().parent.parent
    ae = root / "work/anim-en"
    d = here / "data" / str(n)
    if d.exists():
        shutil.rmtree(d)
    (d / "audio").mkdir(parents=True)
    deck = json.loads((ae / f"inhalt/modul_{n}.json").read_text(encoding="utf-8"))
    (d / "modul.json").write_text(json.dumps(deck, ensure_ascii=False, indent=1), encoding="utf-8")
    shutil.copy(root / f"en/voiceover/{n}.txt", d / "voiceover.txt")
    wj = ae / f"_anim/m{n}/woerter.json"
    src = ae / f"_anim/m{n}/woerter_quelle.txt"
    if wj.exists() and src.exists() and src.read_text(encoding="utf-8").strip() == "whisper":
        shutil.copy(wj, d / "woerter.json")     # only real Whisper timings, never the estimate
    else:
        print("no Whisper timings locally: the timings step will compute them in Actions")
    # audio -> FLAC (lossless)
    ff = shutil.which("ffmpeg")
    if not ff:
        import imageio_ffmpeg
        ff = imageio_ffmpeg.get_ffmpeg_exe()
    wavs = sorted((root / f"work/audio/en/Modul_{n:02d}").glob("Folie_*.wav"))
    if not wavs:
        sys.exit("no narration found")
    for w in wavs:
        i = int(w.stem.split("_")[1])
        subprocess.run([ff, "-y", "-v", "error", "-i", str(w), "-c:a", "flac", "-compression_level", "8", str(d / "audio" / f"Folie_{i:03d}.flac")], check=True)
    # images (only this module's) and demos
    z = json.loads((ae / "bilder/zuordnung.json").read_text(encoding="utf-8"))
    mine = {k: v for k, v in z.items() if k.startswith(f"{n}-")}
    pool = {e["id"]: e["file"] for e in json.loads((ae / "bilder/pool2.json").read_text(encoding="utf-8"))}
    (d / "bilder/pool2").mkdir(parents=True)
    for i in set(mine.values()):
        shutil.copy(ae / "bilder/pool2" / pool[i], d / "bilder/pool2" / pool[i])
    (d / "bilder/zuordnung.json").write_text(json.dumps(mine, indent=0), encoding="utf-8")
    (d / "bilder/dateien.json").write_text(json.dumps({str(i): pool[i] for i in set(mine.values())}, indent=0), encoding="utf-8")
    for name in {s["demo"] for s in deck["slides"] if s.get("layout") == "demo"}:
        (d / "demos").mkdir(exist_ok=True)
        shutil.copy(ae / f"demos/{name}.html", d / "demos" / f"{name}.html")
    size = sum(f.stat().st_size for f in d.rglob("*") if f.is_file())
    print(f"module {n}: {len(wavs)} tracks, {size / 1e6:.1f} MB in {d}")


if __name__ == "__main__":
    main()
