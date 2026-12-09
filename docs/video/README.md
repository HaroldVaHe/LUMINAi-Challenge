# Explainer video — Can a radio fingerprint an aircraft?

**English narration, English subtitles, 6:14, 1920×1080, 30 fps.**
Narración en inglés, subtítulos en inglés, 6:14, 1920×1080, 30 fps.

- Final file: `renders/luminai_adsb_explainer.mp4`
- Subtitles: `subtitles_en.srt` (also burned into the MP4)
- Script: `script_en.json` (narration text + on-screen display text)
- Source prompt: `../video-prompt.md`
- Pipeline artifacts: `artifacts/` (proposal, script, scene plan, asset manifest, edit decisions)
- Timing: `timing.json` · Composition props: `composition_data.json`

## What the video says

1. **Introduction** — the challenge, the receive-only rule, the question: is the preamble enough to fingerprint the transmitter?
2. **Definition** — burst anatomy (480 samples, 32-sample preamble, 448-sample data block), the ICAO label, capture groups.
3. **Dataset and cleaning** — 140 recordings, 3,005 detections, 2,265 DF17, 40 addresses, 75 groups, 18 usable, 3 bursts dropped for SNR < 10 dB, leakage audit.
4. **Solution** — pipeline, 63 preamble features, group-disjoint split (1,300 / 307), grouped 5-fold CV, k-NN elbow (k = 21) and SVM grid (C = 1).
5. **Results** — baseline 0.368 / 0.030, k-NN 0.326 / 0.051, SVM 0.381 / 0.050, overlapping bootstrap CIs, overfitting gap, the 0.912 leakage trap, the Streamlit demo cases.
6. **Conclusion** — honest negative result, why it is not a bug, next features, reproducibility, receive-only reminder.

Every number in the narration matches `src/README.md`, `app/README.md` and the executed
`notebooks/preamble_fingerprint.ipynb`.

## Why still slides

The video is a data explainer: the evidence is the numbers and the figures. Static 16:9
slides keep every label readable and make the recording byte-for-byte reproducible from the
props file. Motion is limited to hard cuts on narration boundaries.

## How it was produced (OpenMontage, free local path)

| Stage | Tool | Detail |
| --- | --- | --- |
| Narration | `piper_tts` (`en_US-ryan-high`) | 16 clips, `length-scale 0.975`, `sentence-silence 0.15 s`, 0.7 s lead-in, 0.3 s gaps |
| Diagrams | matplotlib | 13 slides at 1920×1080 in `assets/generated/` |
| EDA figures | notebook export | 14 executed figures in `assets/figures/` |
| Composition | Remotion `Explainer` | `renderer_family: explainer-data`, theme in `composition_data.json` |
| Subtitles | FFmpeg `subtitles` filter | `subtitles_en.srt`, bottom-centre, 22 px, Arial |

Voice model: `~/.piper/models/en_US-ryan-high.onnx` (downloaded with
`python -m piper.download_voices`). OpenAI/Gemini keys are **not** required.

### Reproduce

```powershell
# 1. narration + SRT + props  (OpenMontage venv has piper)
python build_audio.py

# 2. silent render (works with system Chrome; skip the headless download)
cd <OpenMontage>/remotion-composer
npx remotion render src/index.tsx Explainer <out>/luminai_adsb_silent.mp4 `
  --props=<video>/renders/.remotion-props-*.json `
  --public-dir=<video>/renders/.remotion-public-* `
  --browser-executable="C:\Program Files\Google\Chrome\Application\chrome.exe"

# 3. burn subtitles + H.264/AAC
# The local FFmpeg build has no libx264; NVENC was used instead.
ffmpeg -i luminai_adsb_silent.mp4 -vf "subtitles=subtitles_en.srt:force_style='FontName=Arial,FontSize=20,BorderStyle=3,Outline=1,Shadow=0,OutlineColour=&H80000000,BackColour=&H80000000,MarginV=40,Alignment=2'" `
  -c:v h264_nvenc -preset p5 -rc vbr -cq 19 -b:v 0 -pix_fmt yuv420p -c:a copy -movflags +faststart luminai_adsb_explainer.mp4
```

On machines without an NVIDIA GPU use any H.264 encoder available in your build
(`libx264` if present, `h264_qsv`, `h264_mf`, ...).

### Verified output

| Property | Value |
| --- | --- |
| Duration | 374.72 s (6:14.7) |
| Video | H.264, 1920×1080, 30 fps, 11,240 frames |
| Audio | AAC-LC, 48 kHz, stereo, −18.8 dB mean / −2.9 dB peak |
| File size | 37.8 MB (36 MiB) |
| Subtitles | Burned in (bottom strip differs from the silent render by 14.4 dB PSNR; top strip is 55.8 dB, i.e. otherwise identical) |

`build_audio.py` lives in the session scratch space; the committed source of truth is
`script_en.json` plus this table. Re-running it rewrites `narration.wav`, `subtitles_en.srt`,
`composition_data.json` and `timing.json` deterministically.

## Honesty rules respected

- The 0.912 score is shown **as leakage**, with the proof that zeroing the data block leaves
  the 63 preamble features unchanged.
- Baseline and model scores are quoted with macro F1 and grouped-bootstrap 95% CIs.
- The overfitting gap (train vs validation) is shown, not hidden.
- The conclusion is an honest negative result, not a success story.
- Receive-only is stated in the intro, the pipeline slide and the outro.

## Files not committed

`*.wav`, `renders/*.mp4` and the Remotion public/props temp folders are generated locally
(see `.gitignore`). They are large and reproducible from the script + assets.
