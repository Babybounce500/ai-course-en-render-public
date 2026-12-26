# -*- coding: utf-8 -*-
"""Word timings for one module: faster-whisper (small, int8) on the FLAC tracks, aligned to the narration text.

python src/timings.py <module_dir> <out_dir> [--force]
If <module_dir>/woerter.json exists and --force is not given, it is copied unchanged (no transcription).
Writes <out_dir>/woerter.json  {"<slide>": [[word, start, end], ...]}  and <out_dir>/timings_report.json.
Exit 1 if a plausibility check fails (the file is still written)."""
import difflib, json, pathlib, re, shutil, subprocess, sys

norm = lambda w: re.sub(r"[^a-z0-9]", "", w.lower())


def texte(path):
    p = re.split(r"^\[Folie (\d+)\]\s*$", pathlib.Path(path).read_text(encoding="utf-8-sig"), flags=re.M)
    return {str(int(i)): t.split() for i, t in zip(p[1::2], p[2::2])}


def angleichen(ws, h):
    """Put Whisper times onto the narration words. -> (words with times, share found, longest foreign run)"""
    a, b = [norm(w) for w in ws], [norm(x[0]) for x in h]
    z = [None] * len(ws); fremd = treffer = j = 0
    if not h:
        return [[w, 0.0, 0.0] for w in ws], 0.0, len(ws)
    for m in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks():
        fremd = max(fremd, m.b - j); j = m.b + m.size; treffer += m.size
        for k in range(m.size):
            z[m.a + k] = h[m.b + k][1:]
    anker = [-1] + [k for k, x in enumerate(z) if x] + [len(ws)]
    for p, q in zip(anker, anker[1:]):
        s = z[p][1] if p >= 0 else h[0][1]
        e = max(s, z[q][0] if q < len(ws) else h[-1][2]); n = q - p - 1
        for k in range(n):
            z[p + 1 + k] = [s + (e - s) * k / n, s + (e - s) * (k + 1) / n]
    return [[w, round(x[0], 3), round(x[1], 3)] for w, x in zip(ws, z)], treffer / max(1, len(ws)), fremd


def ton(path):
    """Audio as 16 kHz mono samples. Decoded with ffmpeg, because faster-whisper 1.2.1 cannot open files with PyAV 19."""
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], check=True, capture_output=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768


def main(argv):
    d, out = pathlib.Path(argv[0]), pathlib.Path(argv[1]); force = "--force" in argv
    out.mkdir(parents=True, exist_ok=True)
    if (d / "woerter.json").exists() and not force:
        shutil.copy(d / "woerter.json", out / "woerter.json")
        print("timings present in data, skipped transcription")
        return 0
    from faster_whisper import WhisperModel
    T = texte(d / "voiceover.txt")
    model = WhisperModel("small", device="cpu", compute_type="int8", cpu_threads=4)
    res, bad, notes = {}, [], []
    for f in sorted((d / "audio").glob("Folie_*.flac")):
        i = str(int(f.stem.split("_")[1]))
        segs, info = model.transcribe(ton(f), language="en", word_timestamps=True, vad_filter=False, beam_size=1, condition_on_previous_text=False)
        roh = [[x.word.strip(), round(float(x.start), 3), round(float(x.end), 3)] for s in segs for x in s.words]
        if i not in T:
            bad.append(f"slide {i}: no narration text"); continue
        res[i], q, fremd = angleichen(T[i], roh)
        # Whisper sometimes invents closing words ("Thank you for watching") without any duration: they do not count.
        # Very short slides need 50 % only: one number written differently ("one" / "1") already drops the share below 80 %.
        echt = [x for x in roh if x[2] - x[1] >= 0.05]
        fremd2 = angleichen(T[i], echt)[2]
        if not echt or q < (0.80 if len(T[i]) >= 12 else 0.50) or fremd2 > 6:
            bad.append(f"slide {i}: {q:.0%} found, {fremd2} foreign words in a row")
        elif q < 0.80 or fremd > 6:
            notes.append(f"slide {i}: {q:.0%} found, {fremd} foreign words in a row (accepted)")
        if res[i] and res[i][-1][2] > info.duration + 0.5:
            bad.append(f"slide {i}: times beyond track end")
        print(f"slide {i}: {len(roh)} recognised, {q:.0%} matched", flush=True)
    miss = sorted(set(T) - set(res), key=int)
    if miss:
        bad.append(f"slides without audio: {miss}")
    (out / "woerter.json").write_text(json.dumps(res, ensure_ascii=False), encoding="utf-8")
    (out / "timings_report.json").write_text(json.dumps({"model": "faster-whisper small int8", "problems": bad, "notes": notes}, indent=1), encoding="utf-8")
    print({"problems": bad, "notes": notes})
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
