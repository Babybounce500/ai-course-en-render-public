# -*- coding: utf-8 -*-
"""Plan + audio track for one module, then parallel Chrome capture -> segments -> final MP4.

python src/animate.py <module_dir> <work_dir> <woerter.json> [--workers 3] [--slides A B]
Needs: ffmpeg, node (>= 22), Chrome (CHROME env or google-chrome). <work_dir> must contain Modul_<N>_en.html (build_html.py).
Output: <work_dir>/Modul_<N>_en_anim.mp4 and <work_dir>/plan.json."""
import json, os, pathlib, re, subprocess, sys, wave

HERE = pathlib.Path(__file__).resolve().parent
RATE, FPS = 24000, 24
UEBUNG = re.compile(r"Jetzt du|Halte an|Halt an|Übung|mach das jetzt|Probier es|Gib ein|Now it.s your turn|Now you\b|Pause here|Pause the video|Try it|Exercise|Your turn", re.I)


def ff(*a):
    subprocess.run(["ffmpeg", "-y", "-v", "error", *map(str, a)], check=True)


def texte(path):
    t = pathlib.Path(path).read_text(encoding="utf-8-sig")
    return {int(m.group(1)): re.sub(r"\s+", " ", m.group(2)).strip() for m in re.finditer(r"\[Folie (\d+)\]\s*(.*?)(?=\n\[Folie|\Z)", t, re.S)}


def plan_bauen(d, arbeit, wj, von=None, bis=None):
    deck = json.loads((d / "modul.json").read_text(encoding="utf-8")); nr = int(deck["modul"])
    tx = texte(d / "voiceover.txt"); n = max(tx); von, bis = von or 1, bis or n
    W = json.loads(pathlib.Path(wj).read_text(encoding="utf-8"))
    pcm_ges, folien, t = bytearray(), [], 0.0
    for i in range(von, bis + 1):
        laut = arbeit / f"ton_{i:03d}.wav"
        ff("-i", d / "audio" / f"Folie_{i:03d}.flac", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", RATE, "-ac", 1, "-c:a", "pcm_s16le", laut)
        with wave.open(str(laut)) as w:
            pcm = w.readframes(w.getnframes())
        vor, nach = 0.4, 3.0 if UEBUNG.search(tx[i]) else 0.8
        dauer = len(pcm) / 2 / RATE
        frames = int((vor + dauer + nach) * FPS) + 1
        block = bytes(int(vor * RATE) * 2) + pcm
        pcm_ges += block + bytes(frames * RATE // FPS * 2 - len(block))
        saetze = [s for s in re.split(r'(?<=[.!?])\s+(?=[A-Z0-9"“])', tx[i]) if s]
        gesamt, ab, zs = sum(map(len, saetze)), vor, []
        for s in saetze:
            b = ab + dauer * len(s) / gesamt
            zs.append(dict(text=s, von=round(ab, 3), bis=round(b, 3))); ab = b
        wo = [[x[0], round(x[1] + vor, 3), round(x[2] + vor, 3)] for x in W.get(str(i), [])]
        folien.append(dict(nr=i, start=round(t, 3), laenge=round(frames / FPS, 3), vor=vor, dauer=round(dauer, 3), saetze=zs, woerter=wo))
        t += frames / FPS
    spur = arbeit / "spur.wav"
    with wave.open(str(spur), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE); w.writeframes(bytes(pcm_ges))
    ziel = arbeit / (f"Modul_{nr}_en_anim.mp4" if (von, bis) == (1, n) else f"Modul_{nr}_en_test_{von}-{bis}.mp4")
    plan = dict(html=(arbeit / f"Modul_{nr}_en.html").resolve().as_uri(), folien=folien, gesamt=round(t, 3), fps=FPS, spur=str(spur.resolve()), ziel=str(ziel.resolve()), erste=von)
    (arbeit / "plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Plan: slides {von}-{bis}, {t:.1f} s ({t / 60:.1f} min)", flush=True)
    return plan, arbeit / "plan.json"


def rendern(plan, pj, arbeit, workers):
    N = round(plan["gesamt"] * plan["fps"])
    teile = [(k * N // workers, (k + 1) * N // workers) for k in range(workers)]
    procs, segs = [], []
    for k, (a, b) in enumerate(teile):
        seg = arbeit / f"seg_{k}.mp4"; segs.append(seg)
        procs.append(subprocess.Popen(["node", str(HERE / "render.js"), str(pj), str(a), str(b), str(seg), str(k)]))
    if any(p.wait() != 0 for p in procs):
        sys.exit("render worker failed")
    lst = arbeit / "segs.txt"
    lst.write_text("".join(f"file '{s.resolve().as_posix()}'\n" for s in segs), encoding="utf-8")
    ff("-f", "concat", "-safe", 0, "-i", lst, "-i", plan["spur"], "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-ar", 48000, "-movflags", "+faststart", "-shortest", plan["ziel"])
    for s in segs:
        s.unlink()
    print("video:", plan["ziel"], f"{pathlib.Path(plan['ziel']).stat().st_size / 1e6:.1f} MB")


def main(a):
    d, arbeit, wj = pathlib.Path(a[0]), pathlib.Path(a[1]), a[2]
    workers = int(a[a.index("--workers") + 1]) if "--workers" in a else 3
    von, bis = (int(a[a.index("--slides") + 1]), int(a[a.index("--slides") + 2])) if "--slides" in a else (None, None)
    arbeit.mkdir(parents=True, exist_ok=True)
    plan, pj = plan_bauen(d, arbeit, wj, von, bis)
    rendern(plan, pj, arbeit, workers)


if __name__ == "__main__":
    main(sys.argv[1:])
