# Explainer video — Can a radio fingerprint an aircraft?

**English narration with academic pacing, English subtitles as a separate SRT, 11:23, 1920×1080, 30 fps.**
Narración en inglés con pausas de clase, subtítulos en inglés en un SRT aparte, 11:23, 1920×1080, 30 fps.

- Final file: `renders/luminai_adsb_explainer.mp4`
- Subtitles: `subtitles_en.srt` — **external track, not burned into the MP4**. The player
  activates it (`VLC: Subtitle → Add subtitle file`, `mpv --sub-file=...`, browser `<track>`).
- Script: `script_en.json` (narration text, per-beat, with explicit sentence boundaries)
- Source prompt: `../video-prompt.md`
- Pipeline artifacts: `artifacts/` (proposal, script, scene plan, asset manifest, edit decisions)
- Timing: `timing.json` · Composition props: `composition_data.json`

## What the video says

1. **Introduction** — the challenge, the receive-only rule (stated once, here), the question:
   is the preamble enough to fingerprint the transmitter?
2. **Threat and hypothesis** — message injection and ghost aircraft; the explicit hypothesis
   and what a positive or negative result would look like.
3. **Definition** — burst anatomy (480 samples, 32-sample preamble, 448-sample data block), the ICAO label, capture groups.
4. **Dataset and cleaning** — 140 recordings, 3,005 detections, 2,265 DF17, 40 addresses, 75 groups, 18 usable, 3 bursts dropped for SNR < 10 dB, leakage audit.
5. **Features and EDA** — the 32 IQ → 63 feature equations, same-aircraft vs different-aircraft
   distance profiles, and the PCA coloured by aircraft and by capture session.
6. **Solution** — pipeline, group-disjoint split (1,300 / 307), grouped 5-fold CV, k-NN elbow
   (k = 21) and SVM grid (C = 1), confusion matrix, per-class precision/recall and macro F1.
7. **Results and critique** — baseline 0.368 / 0.030, k-NN 0.326 / 0.051, SVM 0.381 / 0.050,
   permutation importance over the 63 features, the magnitude/phase/spectrum ablation, the
   full-burst vs preamble leakage contrast (0.912 vs 0.381), the paired group bootstrap and the
   label-permutation test, and the app-vs-notebook 2 × 2 that isolates C.
8. **Conclusion** — honest negative result, the aircraft/session confound, next features, reproducibility.

The extended analyses (items 2, 5, 7) were added after the first cut; they read every number
from `docs/results/extended_metrics.json`, the output of `src/extended_analysis.py` on the same
split. Every number in the narration matches `src/README.md`, `app/README.md`, that JSON and the
executed `notebooks/preamble_fingerprint.ipynb`. The only dataset duration quoted is
**4,184 s of recordings**, which is what `dataset_summary` returns (sum of recording
durations, not airtime of the bursts).

## Why still slides

The video is a data explainer: the evidence is the numbers and the figures. Static 16:9
slides keep every label readable and make the recording byte-for-byte reproducible from the
props file. Motion is limited to hard cuts on narration boundaries.

All 29 visuals (30 cuts; the selection slide is reused for two sections) are generated
directly at 1920×1080, so the Remotion `objectFit: cover` never crops a figure — the
overflow that the earlier notebook exports showed at 01:18 and 01:47 cannot occur.
`make_slides.py` and `make_slides_extended.py` also assert that no text box leaves the frame
or overlaps another text box before writing a PNG.

## Narration pacing

The first cut was one clip per section, which sounded flat and continuous. The current cut
synthesises **one clip per beat** (116 clips) and inserts silence between them. The original
75 beats keep their exact durations; the 41 new beats follow the same rule:

| Gap | Length | Purpose |
| --- | --- | --- |
| Lead-in | 1.2 s | let the title land before speech |
| Between beats, same section | 0.35 s | sentence-level breath |
| Between sections | 0.8 s | topic change, slide cut |
| Tail | 1.4 s | let the outro breathe |

Rate is `+6%` (the flat cut used `-8%`, which dragged). Voice: `en-US-AndrewNeural`,
Microsoft Edge neural TTS, no API key and no cloud account.

## How it was produced (OpenMontage, free local path)

| Stage | Tool | Detail |
| --- | --- | --- |
| Narration | Edge neural TTS (`edge-tts`) | 116 per-beat clips, `en-US-AndrewNeural`, rate `+6%`, 48 kHz mono |
| Diagrams | matplotlib | 29 slides at 1920×1080 in `assets/generated/` (15 by `make_slides.py`, 14 by `make_slides_extended.py`) |
| Composition | Remotion `Explainer` | `renderer_family: explainer-data`, theme in `composition_data.json` |
| Subtitles | SRT sidecar | `subtitles_en.srt`, 191 cues, 44-character wrap, max two lines; **no burn-in pass** |

Piper (`en_US-ryan-high`) was used for the first cut; it is still installed, but Edge TTS was
chosen for the second cut because its phrasing and pauses sounded more natural for a lecture.
OpenAI/Gemini/Google TTS keys are **not** required.

### Reproduce

```powershell
# 1. re-draw the 15 base slides from the dataset (needs iq_recordings/)
python docs/video/make_slides.py

# 1b. re-draw the 14 extended slides from the audited metrics (no IQ needed)
python docs/video/make_slides_extended.py

# 2. narration + SRT + props  (needs edge-tts and FFmpeg)
python docs/video/build_audio.py

# 3. copy assets to the Remotion public dir, hash names, write props.json,
#    and put luminai_adsb_explainer.srt next to the output for auto-loading
python docs/video/stage_render.py

# 4. render with system Chrome (skip the headless-shell download)
cd <OpenMontage>/remotion-composer
npx remotion render src/index.tsx Explainer <out>/luminai_adsb_explainer.mp4 `
  --props=<video>/renders/props.json `
  --public-dir=<video>/renders/public `
  --browser-executable="C:\Program Files\Google\Chrome\Application\chrome.exe" `
  --concurrency=4 --timeout=120000

# 5. done — the MP4 has no subtitle stream; ship the SRT alongside it
```

The 14 extended slides need `docs/results/extended_metrics.json`, which
`python src/extended_analysis.py` writes (about 25 minutes, mostly the leaky
480/512-dimensional grid searches). The render uses `--timeout=120000` and
`--concurrency=4`: the first attempt at the default 30 s per frame aborted on a
`delayRender` timeout, and these settings completed it with no errors.

Use any H.264 encoder available in your FFmpeg build if you re-encode
(`libx264` if present, `h264_nvenc`, `h264_qsv`, `h264_mf`, ...).

### Verified output

| Property | Value |
| --- | --- |
| Duration | 682.624 s container (11:22.6); video track 682.567 s |
| Video | H.264, 1920×1080, 30 fps, 20,477 frames, ~597 kb/s |
| Audio | AAC-LC, 48 kHz, stereo; measured −16.2 LUFS, true peak −4.45 dBFS, LRA 3.2 |
| File size | 50,981,186 bytes (51.0 MB, 48.6 MiB) |
| Subtitles | 191 cues in an external SRT only; the MP4 has no subtitle stream |

The video track has exactly the planned 20,477 frames (682.567 s). The container is
0.06 s longer because AAC encoding pads the last audio frame. The SRT starts at
**1.200 s**, ends at **681.164 s**, its shortest cue is **1.29 s** and the largest
gap is **0.80 s**; every line fits 44 characters and two lines.

Each of the 30 cuts was sampled at its midpoint and compared with the source
PNG. Every frame is pixel-aligned (a ±2 px shift search confirms the best
match is 0,0 for all 30 cuts, so nothing is cropped or offset) with SSIM
0.954–0.960. Raw PSNR is 28.3–31.0 dB: Remotion captures each frame as JPEG before
x264, and the previous accepted cut measures the same 27.6 dB / 0.960 against its
own sources, so the difference comes from the capture pipeline, not from a slide.

`make_slides.py`, `make_slides_extended.py` and `build_audio.py` are committed next to this
README, so the video is rebuildable from the repository. `build_audio.py` reads
`script_en.json` and needs `edge-tts` plus FFmpeg on `PATH` (or `OM_PYTHON` / `FFMPEG` env
vars). Re-running it rewrites `narration.wav`, `subtitles_en.srt`, `composition_data.json` and
`timing.json` deterministically. `make_slides.py` needs the local `iq_recordings/` folder
because the feature and distribution panels are computed from the real dataset;
`make_slides_extended.py` needs `docs/results/extended_metrics.json`, which is committed.

## Honesty rules respected

- The 0.912 score is shown **as leakage**, with the proof that zeroing the data block leaves
  the 63 preamble features unchanged.
- Baseline and model scores are quoted with macro F1 and grouped-bootstrap 95% CIs.
- The overfitting gap (train vs validation) is shown, not hidden.
- The extended statistics are quoted as measured: the SVM is above shuffled labels
  (p < 0.001) but **not** above the baseline (+0.021 macro F1, 95% CI [−0.005, +0.052], p = 0.36).
- PCA, importance and ablation are described as descriptive, not as model selection.
- The conclusion is an honest negative result, not a success story.
- Receive-only is stated **once**, on the title slide, and nowhere else — in the visuals or
  in the narration.

## Files not committed

`*.wav`, `renders/` (MP4, staged public dir, props JSON) and the per-beat TTS
clips are generated locally (see `.gitignore`). They are large and reproducible
from the scripts and assets.
