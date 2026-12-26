# ai-course-en-render-public

Renders the narrated English video lessons of an AI course from slide data, using GitHub Actions only.

**AI-generated voice:** the narration in all videos is synthetic speech (AI-generated voice). Each deck shows the note "Narrated by an AI-generated voice" on its first slide.

## What it does (one job per module)

1. **Word timings**: faster-whisper (`small`, int8) transcribes the lossless FLAC tracks and aligns the recognised words to the narration text, so slide elements appear when they are spoken. Skipped if `data/<N>/woerter.json` exists (switch `force_timings` recomputes).
2. **Slides**: `src/build_html.py` builds the deck HTML from `data/<N>/modul.json` (fonts and images are local).
3. **Render**: `src/animate.py` builds the audio track and the frame plan; `src/render.js` captures frames with headless Chrome in 3 parallel workers; ffmpeg joins the segments and the audio into a 1080p MP4.
4. **Technical check** (`tools/check_tech.py`): 1920x1080, audio present, duration = audio duration +-1 s, loudness -16.5 +-1 LUFS, no black frames, no silence of 5 s or more.
5. The MP4, `technik.json`, `woerter.json` and the timing report are uploaded as the artifact `module-<N>` (kept 3 days). Videos are not committed to the repository.

## Run

* Actions -> **render** -> Run workflow: `moduls` = e.g. `120` or `120, 121` (digits, commas, spaces only), or `all`.
* Actions -> **render-all**: renders every folder in `data/` (smallest first), up to 6 jobs in parallel.

## Data per module (`data/<N>/`)

`modul.json` (deck), `voiceover.txt` (narration text), `audio/Folie_NNN.flac` (narration, lossless), `woerter.json` (optional precomputed timings), `bilder/` (images used), `demos/` (if used).
Create the folder locally with `python tools/pack_modul.py <N> --root <course folder>` (refuses modules that are on hold).

## Security and network

* `permissions: contents: read`, no secrets, no write access, no third-party actions (official `actions/*` only, pinned to commit SHAs).
* Inputs are validated by `tools/plan_matrix.py` and passed through environment variables, never interpolated into shell code.
* Network access: package sources (apt, PyPI, npm-free) and **one exception**: the Whisper model `small` is downloaded from Hugging Face on the first run and cached with `actions/cache`. Fonts are bundled (Orbitron, OFL licence, see `fonts/OFL.txt`; Roboto comes from the Ubuntu package `fonts-roboto`).

## Licences

Orbitron: SIL Open Font License 1.1. Roboto (apt package): Apache 2.0. faster-whisper: MIT; Whisper model weights: MIT.
