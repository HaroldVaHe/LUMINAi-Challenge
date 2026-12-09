"""Stage the Remotion render: copy assets to a public dir and rewrite the props.

Remotion resolves every `source` relative to `--public-dir`, and it needs a
unique filename per asset. This script copies each visual and the narration into
`renders/public/`, renames them `<content-hash>-<name>`, writes
`renders/props.json`, and drops the subtitle SRT next to the MP4 so players can
auto-load it.

Usage: python stage_render.py
"""
from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

VIDEO = Path(__file__).resolve().parent
RENDERS = VIDEO / "renders"
PUBLIC = RENDERS / "public"
SRT = VIDEO / "subtitles_en.srt"
MP4_NAME = "luminai_adsb_explainer.mp4"

props = json.loads((VIDEO / "composition_data.json").read_text(encoding="utf-8"))

if PUBLIC.exists():
    shutil.rmtree(PUBLIC)
PUBLIC.mkdir(parents=True)

staged: dict[Path, str] = {}


def stage(path_str: str) -> str:
    source = Path(path_str)
    if not source.is_absolute():
        source = VIDEO / source
    if source in staged:
        return staged[source]
    if not source.is_file():
        raise FileNotFoundError(f"missing asset: {source}")
    name = f"{hashlib.sha1(source.read_bytes()).hexdigest()[:12]}-{source.name}"
    shutil.copy2(source, PUBLIC / name)
    staged[source] = name
    return name


for cut in props["cuts"]:
    cut["source"] = stage(cut["source"])
props["audio"]["narration"]["src"] = stage(props["audio"]["narration"]["src"])

(RENDERS / "props.json").write_text(json.dumps(props, indent=2), encoding="utf-8")
shutil.copy2(SRT, RENDERS / Path(MP4_NAME).with_suffix(".srt"))

last = max(cut["out_seconds"] for cut in props["cuts"])
print(f"{len(props['cuts'])} cuts, {last:.3f} s, {round(last * 30)} frames")
print(f"public dir: {PUBLIC}")
print(f"props:      {RENDERS / 'props.json'}")
print(f"subtitles:  {RENDERS / Path(MP4_NAME).with_suffix('.srt')}")
