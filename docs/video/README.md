# Explainer video — Can a radio fingerprint an aircraft?

**English narration with academic pacing, English subtitles as a separate SRT, 6:58, 1920×1080, 30 fps.**
Narración en inglés con pausas de clase, subtítulos en inglés en un SRT aparte, 6:58, 1920×1080, 30 fps.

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
2. **Definition** — burst anatomy (480 samples, 32-sample preamble, 448-sample data block), the ICAO label, capture groups.
3. **Dataset and cleaning** — 140 recordings, 3,005 detections, 2,265 DF17, 40 addresses, 75 groups, 18 usable, 3 bursts dropped for SNR < 10 dB, leakage audit.
4. **Solution** — pipeline, 63 preamble features, group-disjoint split (1,300 / 307), grouped 5-fold CV, k-NN elbow (k = 21) and SVM grid (C = 1).
5. **Results** — baseline 0.368 / 0.030, k-NN 0.326 / 0.051, SVM 0.381 / 0.050, overlapping bootstrap CIs, overfitting gap, the 0.912 leakage trap, the Streamlit demo cases.
6. **Conclusion** — honest negative result, why it is not a bug, next features, reproducibility.

Every number in the narration matches `src/README.md`, `app/README.md` and the executed
`notebooks/preamble_fingerprint.ipynb`. The only dataset duration quoted is
**4,184 s of recordings**, which is what `dataset_summary` returns (sum of recording
durations, not airtime of the bursts).

## Why still slides

The video is a data explainer: the evidence is the numbers and the figures. Static 16:9
slides keep every label readable and make the recording byte-for-byte reproducible from the
props file. Motion is limited to hard cuts on narration boundaries.

All 16 visuals (15 slides; the selection slide is reused for two sections) are generated
directly at 1920×1080, so the Remotion `objectFit: cover` never crops a figure — the
overflow that the earlier notebook exports showed at 01:18 and 01:47 cannot occur.
`make_slides.py` also asserts that no text box leaves the frame or overlaps another text
box before it writes a PNG.

## Narration pacing

The first cut was one clip per section, which sounded flat and continuous. The current cut
synthesises **one clip per beat** (75 clips) and inserts silence between them:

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
| Narration | Edge neural TTS (`edge-tts`) | 75 per-beat clips, `en-US-AndrewNeural`, rate `+6%`, 48 kHz mono |
| Diagrams | matplotlib | 15 slides at 1920×1080 in `assets/generated/` (`make_slides.py`) |
| Composition | Remotion `Explainer` | `renderer_family: explainer-data`, theme in `composition_data.json` |
| Subtitles | SRT sidecar | `subtitles_en.srt`, 114 cues, 44-character wrap, max two lines; **no burn-in pass** |

Piper (`en_US-ryan-high`) was used for the first cut; it is still installed, but Edge TTS was
chosen for the second cut because its phrasing and pauses sounded more natural for a lecture.
OpenAI/Gemini/Google TTS keys are **not** required.

### Reproduce

```powershell
# 1. re-draw the 15 slides from the dataset (needs iq_recordings/)
python docs/video/make_slides.py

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
  --concurrency=6

# 5. done — the MP4 has no subtitle stream; ship the SRT alongside it
```

Use any H.264 encoder available in your FFmpeg build if you re-encode
(`libx264` if present, `h264_nvenc`, `h264_qsv`, `h264_mf`, ...).

### Verified output

| Property | Value |
| --- | --- |
| Duration | 418.09 s container (6:58.1); video track 418.03 s |
| Video | H.264, 1920×1080, 30 fps, 12,541 frames |
| Audio | AAC-LC, 48 kHz, stereo; loudnorm target −16 LUFS, measured −16.2 LUFS, true peak −4.4 dBFS |
| File size | 28,673,119 bytes (28.7 MB, 27.3 MiB) |
| Subtitles | External SRT only; the MP4 has no subtitle stream |

The container is 0.09 s longer than the 418.002 s composition because AAC
encoding pads the last audio frame; the video track has exactly the 12,541
planned frames.

Each of the 16 cuts was sampled at its midpoint and compared with the source
PNG. Every frame is pixel-aligned (a ±2 px shift search confirms the best
match is 0,0, so nothing is cropped or offset) with SSIM 0.958–0.962. Raw PSNR
is 27.3–29.9 dB: Remotion captures each frame as JPEG before x264, and the
previous accepted cut measures the same 27.6 dB / 0.960 against its own
sources, so the difference comes from the capture pipeline, not from a slide.

`make_slides.py` and `build_audio.py` are committed next to this README, so the video is
rebuildable from the repository. `build_audio.py` reads `script_en.json` and needs `edge-tts`
plus FFmpeg on `PATH` (or `OM_PYTHON` / `FFMPEG` env vars). Re-running it rewrites
`narration.wav`, `subtitles_en.srt`, `composition_data.json` and `timing.json`
deterministically; re-running `make_slides.py` needs the local `iq_recordings/` folder
because the feature and distribution panels are computed from the real dataset.

## Honesty rules respected

- The 0.912 score is shown **as leakage**, with the proof that zeroing the data block leaves
  the 63 preamble features unchanged.
- Baseline and model scores are quoted with macro F1 and grouped-bootstrap 95% CIs.
- The overfitting gap (train vs validation) is shown, not hidden.
- The conclusion is an honest negative result, not a success story.
- Receive-only is stated **once**, on the title slide, and nowhere else — in the visuals or
  in the narration.

## Files not committed

`*.wav`, `renders/` (MP4, staged public dir, props JSON) and the per-beat TTS
clips are generated locally (see `.gitignore`). They are large and reproducible
from the scripts and assets.
