#!/usr/bin/env python3
"""
voiceover: turn a timestamped video script into a narrated audio file.

Examples:
    python app.py demo_script.txt
    python app.py demo_script.txt --voice en-US-AndrewMultilingualNeural --format mp3
    python app.py demo_script.txt --format wav -o narration.wav
    python app.py demo_script.txt --dry-run
    python app.py --list-voices en-US
"""

from __future__ import annotations

import argparse
import re
import sys
import tempfile
from pathlib import Path

from script_parser import parse_script
from audio_assembler import build_timeline, export
from tts_engine import list_voices

DEFAULT_VOICE = "en-US-AndrewMultilingualNeural"


def _normalize_delta(value: str, unit: str, label: str) -> str:
    """Accept edge-tts deltas like +10% and also bare integers like 10."""
    if re.fullmatch(rf"[+-]\d+{re.escape(unit)}", value):
        return value
    if re.fullmatch(r"[+-]?\d+", value):
        sign = "" if value.startswith(("+", "-")) else "+"
        return f"{sign}{value}{unit}"
    raise ValueError(
        f"invalid {label}: {value!r}; expected like '+10{unit}' or '-10{unit}'"
    )


def read_script_text(path: Path) -> str:
    """Read a script file, tolerating UTF-8, UTF-8 w/ BOM, and UTF-16 (Notepad "Unicode")."""
    data = path.read_bytes()
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        return data.decode("utf-16")
    if data.startswith(b"\xef\xbb\xbf"):
        return data.decode("utf-8-sig")
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError as exc:
        hint = (
            f"{path} looks like a binary file (e.g. audio), not a script -- "
            "pass the .txt script instead."
            if path.suffix.lower() in {".mp3", ".wav", ".mp4"}
            else f"{path} is not UTF-8 or UTF-16 text; re-save it as UTF-8."
        )
        raise UnicodeDecodeError(
            exc.encoding, exc.object, exc.start, exc.end, hint
        ) from exc


def print_preview(blocks) -> None:
    for b in blocks:
        label = (
            f"[{b.start:.0f}-{b.end:.0f}s] {b.title}"
            if b.start is not None
            else "[preamble]"
        )
        print(f"\n{label}")
        if b.direction_lines:
            for d in b.direction_lines:
                print(f"  (direction, not spoken): {d}")
        if b.caption_lines:
            for c in b.caption_lines:
                print(f"  (caption, not spoken): {c}")
        text = b.narration_text
        if text:
            print(f"  SPOKEN: {text}")
        else:
            print("  SPOKEN: (nothing)")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Generate a narrated audio track from a timestamped video script.",
    )
    parser.add_argument("script", nargs="?", help="Path to the script text file")
    parser.add_argument(
        "-v",
        "--voice",
        default=DEFAULT_VOICE,
        help=f"TTS voice name (default: {DEFAULT_VOICE})",
    )
    parser.add_argument(
        "-f",
        "--format",
        choices=["mp3", "wav", "mp4"],
        default="mp3",
        help="Output audio format",
    )
    parser.add_argument(
        "-o", "--output", help="Output file path (default: <script name>.<format>)"
    )
    parser.add_argument(
        "--rate", default="+0%", help="Speaking rate delta, e.g. '+10%%' or '-15%%'"
    )
    parser.add_argument(
        "--pitch", default="+0Hz", help="Pitch delta, e.g. '+5Hz' or '-10Hz'"
    )
    parser.add_argument("--volume", default="+0%", help="Volume delta, e.g. '+10%%'")
    parser.add_argument(
        "--align",
        choices=["pad", "fit", "none"],
        default="pad",
        help="'pad' (default): silence-pad short segments so timestamps line up, warn if a segment runs over. "
        "'fit': also speed up over-long segments to fit their slot. "
        "'none': ignore timestamps, just concatenate narration.",
    )
    parser.add_argument(
        "--include-captions",
        action="store_true",
        help="Also narrate on-screen title/end-card text and any preamble title",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print what would be spoken, without generating audio",
    )
    parser.add_argument(
        "--list-voices",
        nargs="?",
        const="",
        metavar="FILTER",
        help="List available voices (optionally filtered, e.g. --list-voices en-US) and exit",
    )
    args = parser.parse_args()

    if args.list_voices is not None:
        voices = list_voices(args.list_voices)
        for v in voices:
            print(f"{v['ShortName']:<35} {v['Gender']:<8} {v['Locale']}")
        print(f"\n{len(voices)} voice(s)")
        return 0

    if not args.script:
        parser.error("a script file is required (or use --list-voices)")

    try:
        rate = _normalize_delta(args.rate, "%", "rate")
        volume = _normalize_delta(args.volume, "%", "volume")
        pitch = _normalize_delta(args.pitch, "Hz", "pitch")
    except ValueError as exc:
        parser.error(str(exc))

    script_path = Path(args.script)
    if not script_path.exists():
        parser.error(f"script file not found: {script_path}")

    try:
        blocks = parse_script(
            read_script_text(script_path), include_captions=args.include_captions
        )
    except UnicodeDecodeError as exc:
        parser.error(str(exc))

    if args.dry_run:
        print_preview(blocks)
        return 0

    out_path = args.output or str(script_path.with_suffix(f".{args.format}"))
    out_path_obj = Path(out_path)
    if out_path_obj.exists() and out_path_obj.is_dir():
        out_path_obj = out_path_obj / f"{script_path.stem}.{args.format}"
    elif not out_path_obj.suffix:
        # If output has no suffix, add one that matches --format.
        out_path_obj = out_path_obj.with_suffix(f".{args.format}")
    out_path = str(out_path_obj)

    with tempfile.TemporaryDirectory() as tmpdir:
        print(f"Synthesizing with voice '{args.voice}'...")
        timeline = build_timeline(
            blocks,
            args.voice,
            Path(tmpdir),
            align=args.align,
            rate=rate,
            volume=volume,
            pitch=pitch,
        )
        if len(timeline) == 0:
            parser.error(
                "synthesis produced empty audio; check your script has spoken narration and voice/rate settings are valid"
            )
        print(f"Exporting {args.format} -> {out_path}")
        export(timeline, out_path, args.format)

    print(f"Done. {out_path} ({len(timeline) / 1000:.1f}s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
