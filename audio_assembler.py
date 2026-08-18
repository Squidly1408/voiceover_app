"""Turns parsed script Blocks into a single timed audio track."""
from __future__ import annotations

import subprocess
from pathlib import Path

from pydub import AudioSegment

from script_parser import Block
from tts_engine import synthesize


def _ffmpeg_atempo(in_path: str, out_path: str, tempo: float) -> None:
    """Speed up/slow down audio with ffmpeg's atempo filter (preserves
    pitch, unlike pydub's frame-rate trick). atempo only accepts
    0.5-2.0 per filter instance, so chain filters if outside that range."""
    remaining = tempo
    filters = []
    while remaining > 2.0:
        filters.append("atempo=2.0")
        remaining /= 2.0
    while remaining < 0.5:
        filters.append("atempo=0.5")
        remaining /= 0.5
    filters.append(f"atempo={remaining:.6f}")
    filter_str = ",".join(filters)
    subprocess.run(
        ["ffmpeg", "-y", "-i", in_path, "-filter:a", filter_str, out_path],
        check=True, capture_output=True,
    )


def build_timeline(
    blocks: list[Block],
    voice: str,
    tmpdir: Path,
    align: str = "pad",
    rate: str = "+0%",
    volume: str = "+0%",
    pitch: str = "+0Hz",
    max_fit_ratio: float = 1.6,
    verbose: bool = True,
) -> AudioSegment:
    """align:
      'pad'  - if narration is shorter than its time slot, pad with
               silence so the next block still starts on time. If it
               runs long, let it overflow (later blocks shift later).
      'fit'  - like 'pad', but also speeds up narration that runs long
               (via ffmpeg atempo) so it fits the slot, up to
               max_fit_ratio.
      'none' - ignore timestamps entirely; just concatenate narration
               blocks back-to-back with a short pause between them.
    """
    timeline = AudioSegment.silent(duration=0)
    cursor_ms = 0

    for i, block in enumerate(blocks):
        text = block.narration_text

        seg = AudioSegment.silent(duration=0)
        if text:
            seg_path = tmpdir / f"seg_{i}.mp3"
            synthesize(text, voice, str(seg_path), rate=rate, volume=volume, pitch=pitch)
            seg = AudioSegment.from_file(seg_path)

        if align == "none":
            timeline += seg
            if text:
                timeline += AudioSegment.silent(duration=300)  # breathing room
            continue

        start_ms = int(block.start * 1000) if block.start is not None else cursor_ms
        end_ms = int(block.end * 1000) if block.end is not None else None

        if start_ms > cursor_ms:
            timeline += AudioSegment.silent(duration=start_ms - cursor_ms)
            cursor_ms = start_ms
        elif start_ms < cursor_ms and verbose:
            print(
                f"  [warn] block '{block.title}' starts at {start_ms/1000:.1f}s "
                f"but previous audio already runs to {cursor_ms/1000:.1f}s "
                f"(earlier narration overran its slot)"
            )

        target_ms = (end_ms - start_ms) if end_ms is not None else None

        if target_ms is not None and len(seg) > target_ms:
            overflow = (len(seg) - target_ms) / 1000
            if align == "fit":
                tempo = len(seg) / target_ms
                if tempo <= max_fit_ratio:
                    sped_path = tmpdir / f"seg_{i}_fit.mp3"
                    seg_path = tmpdir / f"seg_{i}.mp3"
                    _ffmpeg_atempo(str(seg_path), str(sped_path), tempo)
                    seg = AudioSegment.from_file(sped_path)
                    if verbose:
                        print(f"  [fit] sped up '{block.title}' by {tempo:.2f}x to fit its slot")
                elif verbose:
                    print(
                        f"  [warn] '{block.title}' is {overflow:.1f}s over its slot "
                        f"(would need {tempo:.2f}x speed, over the {max_fit_ratio}x limit) - left as-is"
                    )
            elif verbose:
                print(f"  [warn] '{block.title}' runs {overflow:.1f}s over its {target_ms/1000:.1f}s slot")
        elif target_ms is not None and len(seg) < target_ms:
            seg += AudioSegment.silent(duration=target_ms - len(seg))

        timeline += seg
        cursor_ms += len(seg)

    return timeline


def export(timeline: AudioSegment, out_path: str, fmt: str) -> None:
    fmt = fmt.lower()
    if fmt == "wav":
        timeline.export(out_path, format="wav")
    elif fmt == "mp3":
        timeline.export(out_path, format="mp3", bitrate="192k")
    elif fmt == "mp4":
        tmp_wav = out_path + ".tmp.wav"
        timeline.export(tmp_wav, format="wav")
        try:
            subprocess.run(
                ["ffmpeg", "-y", "-i", tmp_wav, "-c:a", "aac", "-b:a", "192k", out_path],
                check=True, capture_output=True,
            )
        finally:
            Path(tmp_wav).unlink(missing_ok=True)
    else:
        raise ValueError(f"Unsupported format: {fmt}")
