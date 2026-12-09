"""Build narration, timeline, SRT and Remotion props from script_en.json.

Narration: Microsoft Edge neural TTS (no API key), one clip per beat so pauses
are explicit and academic rather than continuous.

Usage
-----
python build_audio.py             # narration + SRT + props (needs edge-tts, ffmpeg)
python build_audio.py --srt-only  # rebuild subtitles from the existing timing.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import wave
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
VIDEO = REPO / "docs" / "video"
ASSETS = VIDEO / "assets"
AUDIO = ASSETS / "audio"
CLIPS = AUDIO / "beats"
CLIPS.mkdir(parents=True, exist_ok=True)

PYTHON = Path(os.environ.get("OM_PYTHON", sys.executable))
FFMPEG = Path(os.environ.get("FFMPEG") or shutil.which("ffmpeg") or "ffmpeg")

LEAD_IN = 1.2
BEAT_GAP = 0.35
SECTION_GAP = 0.8
TAIL = 1.4

script = json.loads((VIDEO / "script_en.json").read_text(encoding="utf-8"))
voice = script.get("voice", "en-US-AndrewNeural")
rate = script.get("rate", "+6%")


# ------------------------------------------------------------------ utilities
def wav_duration(path: Path) -> float:
    with wave.open(str(path), "rb") as handle:
        return handle.getnframes() / float(handle.getframerate())


def synthesize(text: str, tag: str) -> Path:
    digest = hashlib.sha1(f"{voice}|{rate}|{text}".encode("utf-8")).hexdigest()[:10]
    mp3 = CLIPS / f"{tag}_{digest}.mp3"
    wav = CLIPS / f"{tag}_{digest}.wav"
    if not mp3.exists() or mp3.stat().st_size < 1000:
        last = None
        for attempt in range(5):
            proc = subprocess.run(
                [
                    str(PYTHON), "-m", "edge_tts",
                    "--voice", voice,
                    "--rate=" + rate,
                    "--text", text,
                    "--write-media", str(mp3),
                ],
                capture_output=True,
            )
            if proc.returncode == 0 and mp3.exists() and mp3.stat().st_size > 1000:
                break
            last = proc.stderr.decode("utf-8", "replace")[-600:]
            mp3.unlink(missing_ok=True)
            time.sleep(1.5 * (attempt + 1))
        else:
            raise RuntimeError(f"edge-tts failed for {tag}: {last}")
    if not wav.exists() or wav.stat().st_mtime < mp3.stat().st_mtime:
        subprocess.run(
            [
                str(FFMPEG), "-hide_banner", "-loglevel", "error", "-y",
                "-i", str(mp3), "-ar", "48000", "-ac", "1",
                "-c:a", "pcm_s16le", str(wav),
            ],
            check=True,
            capture_output=True,
        )
    return wav


# ------------------------------------------------------------------- captions
def chunks_for(text: str, max_chars: int = 84) -> list[str]:
    """Split a beat into subtitle-sized chunks without orphan fragments.

    Long sentences are cut at clause or word boundaries, one-word tails are
    folded back into their sentence, and any resulting over-long chunk is
    re-split near its midpoint. That keeps every cue to at most two display
    lines while avoiding 0.4-second flashes.
    """
    sentences = re.split(r"(?<=[.!?])\s+", text.strip())
    chunks: list[str] = []
    current = ""
    for sentence in sentences:
        if len(current) + len(sentence) + 1 <= max_chars:
            current = (current + " " + sentence).strip()
            continue
        if current:
            chunks.append(current)
        while len(sentence) > max_chars:
            cut = -1
            for separator in (", ", "; ", ": ", " — "):
                cut = sentence.rfind(separator, 0, max_chars)
                if cut >= 45:
                    break
            if cut < 45:
                cut = sentence.rfind(" ", 0, max_chars)
            chunks.append(sentence[: cut + 1].strip())
            sentence = sentence[cut + 1:].strip()
        current = sentence
    if current:
        chunks.append(current)

    # Fold a short tail into its neighbour, then re-split long results in half.
    merged: list[str] = []
    for chunk in chunks:
        if merged and (len(chunk) < 24 or len(merged[-1]) < 12):
            merged[-1] = f"{merged[-1]} {chunk}".strip()
        else:
            merged.append(chunk)

    final: list[str] = []
    for chunk in merged:
        if len(chunk) <= 78:
            final.append(chunk)
            continue
        midpoint = len(chunk) // 2
        cut = chunk.rfind(", ", 0, midpoint)
        if cut < 20:
            cut = chunk.rfind(" ", 0, midpoint)
        if cut < 20:
            cut = midpoint
        final.append(chunk[: cut + 1].strip())
        final.append(chunk[cut + 1:].strip())
    return final


def wrap(text: str, width: int = 44) -> str:
    lines, line = [], ""
    for word in text.split():
        if len(line) + len(word) + 1 <= width:
            line = (line + " " + word).strip()
        else:
            lines.append(line)
            line = word
    if line:
        lines.append(line)
    return "\n".join(lines)


def srt_time(seconds: float) -> str:
    ms = int(round(seconds * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def build_cues(beats: list[dict]) -> list[tuple[float, float, str]]:
    cues: list[tuple[float, float, str]] = []
    for beat in beats:
        chunks = chunks_for(beat["text"])
        weights = [max(len(chunk), 24) for chunk in chunks]
        total = sum(weights) or 1
        cursor = beat["start"]
        for index, (chunk, weight) in enumerate(zip(chunks, weights)):
            start = cursor
            end = beat["end"] if index == len(chunks) - 1 else start + beat["duration"] * weight / total
            cues.append((start, end, chunk))
            cursor = end
    return cues


def write_subtitles(cues: list[tuple[float, float, str]]) -> Path:
    path = VIDEO / "subtitles_en.srt"
    with open(path, "w", encoding="utf-8") as handle:
        for index, (start, end, text) in enumerate(cues, 1):
            handle.write(f"{index}\n{srt_time(start)} --> {srt_time(end)}\n{wrap(text)}\n\n")
    return path


# ------------------------------------------------------------------- timeline
def build_timeline(beats: list[dict]) -> tuple[list[dict], float]:
    cursor = LEAD_IN
    spans: list[dict] = []
    for section in script["sections"]:
        own = [b for b in beats if b["section"] == section["id"]]
        if not own:
            continue
        for index, beat in enumerate(own):
            beat["start"] = cursor
            cursor += beat["duration"]
            beat["end"] = cursor
            if index + 1 < len(own):
                cursor += BEAT_GAP
        spans.append({
            "id": section["id"],
            "scene": section["scene"],
            "visual": section["visual"],
            "start": round(own[0]["start"], 3),
            "speech_end": round(own[-1]["end"], 3),
            "beats": len(own),
        })
        cursor += SECTION_GAP

    total = round(cursor - SECTION_GAP + TAIL, 3)
    for index, span in enumerate(spans):
        span["end"] = round(spans[index + 1]["start"], 3) if index + 1 < len(spans) else total
        span["duration"] = round(span["end"] - span["start"], 3)
    return spans, total


def assemble(beats: list[dict]) -> None:
    master = AUDIO / "narration.wav"
    with wave.open(str(beats[0]["path"]), "rb") as first:
        params = first.getparams()

    with wave.open(str(master), "wb") as out:
        out.setparams(params)

        def silence(seconds: float) -> None:
            frames = int(round(seconds * params.framerate))
            out.writeframes(b"\x00" * frames * params.sampwidth * params.nchannels)

        silence(LEAD_IN)
        for index, beat in enumerate(beats):
            with wave.open(str(beat["path"]), "rb") as handle:
                assert handle.getframerate() == params.framerate
                out.writeframes(handle.readframes(handle.getnframes()))
            if index + 1 < len(beats):
                same = beats[index + 1]["section"] == beat["section"]
                silence(BEAT_GAP if same else SECTION_GAP)
        silence(TAIL)

    normalised = AUDIO / "narration_norm.wav"
    subprocess.run(
        [
            str(FFMPEG), "-hide_banner", "-loglevel", "error", "-y",
            "-i", str(master),
            "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
            "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", str(normalised),
        ],
        check=True,
        capture_output=True,
    )
    normalised.replace(master)


def build_props(spans: list[dict], total: float) -> dict:
    cuts = [
        {
            "id": f"cut_{span['id'].replace('.', '_')}",
            "source": (Path("assets") / span["visual"]).as_posix(),
            "in_seconds": 0.0 if index == 0 else span["start"],
            "out_seconds": span["end"],
            "animation": "static",
        }
        for index, span in enumerate(spans)
    ]
    return {
        "renderer_family": "explainer-data",
        "themeConfig": {
            "primaryColor": "#22D3EE",
            "accentColor": "#F59E0B",
            "backgroundColor": "#0F172A",
            "surfaceColor": "#1E293B",
            "textColor": "#F8FAFC",
            "mutedTextColor": "#94A3B8",
            "headingFont": "DejaVu Sans",
            "bodyFont": "DejaVu Sans",
            "monoFont": "DejaVu Sans Mono",
            "chartColors": ["#22D3EE", "#F59E0B", "#10B981", "#7C3AED", "#EF4444", "#3B82F6"],
            "springConfig": {"damping": 20, "stiffness": 120, "mass": 1},
            "transitionDuration": 0.3,
            "captionHighlightColor": "#22D3EE",
            "captionBackgroundColor": "rgba(15, 23, 42, 0.75)",
        },
        "cuts": cuts,
        "overlays": [],
        "captions": [],
        "audio": {"narration": {"src": "assets/audio/narration.wav", "volume": 1.0}},
        "tailPaddingSeconds": 0.0,
        "metadata": {
            "playbook": "minimalist-diagram",
            "video": "luminai-adsb-explainer",
            "subtitles": "external",
            "total_seconds": total,
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--srt-only", action="store_true",
                        help="rebuild subtitles_en.srt from timing.json without touching audio")
    args = parser.parse_args()

    if args.srt_only:
        timing = json.loads((VIDEO / "timing.json").read_text(encoding="utf-8"))
        beats = timing["beats"]
        cues = build_cues(beats)
        path = write_subtitles(cues)
        print(f"--srt-only: {len(cues)} cues -> {path.name}")
        return

    beats: list[dict] = []
    for section in script["sections"]:
        for index, text in enumerate(section["beats"]):
            tag = f"s{section['id'].replace('.', '_')}_{index:02d}"
            path = synthesize(text, tag)
            beats.append({
                "section": section["id"],
                "index": index,
                "tag": tag,
                "text": text,
                "path": path,
                "duration": wav_duration(path),
            })
            print(f"{tag}  {beats[-1]['duration']:6.2f}s  {text[:64]}")

    spans, total = build_timeline(beats)
    speech_total = sum(b["duration"] for b in beats)
    print(f"\nBEATS {len(beats)}  speech {speech_total:.1f}s  TOTAL {total:.2f}s "
          f"= {int(total // 60)}:{total % 60:04.1f}")

    assemble(beats)

    cues = build_cues(beats)
    write_subtitles(cues)

    props = build_props(spans, total)
    (VIDEO / "composition_data.json").write_text(json.dumps(props, indent=2), encoding="utf-8")
    (VIDEO / "timing.json").write_text(json.dumps({
        "total_seconds": total,
        "lead_in": LEAD_IN,
        "beat_gap": BEAT_GAP,
        "section_gap": SECTION_GAP,
        "voice": voice,
        "rate": rate,
        "sections": spans,
        "beats": [
            {k: b[k] for k in ("section", "index", "tag", "text", "start", "end", "duration")}
            for b in beats
        ],
    }, indent=2), encoding="utf-8")

    print(f"captions: {len(cues)} cues")
    print("wrote narration.wav, subtitles_en.srt, composition_data.json, timing.json")


if __name__ == "__main__":
    main()
