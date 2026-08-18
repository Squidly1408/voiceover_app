"""
Parses a "video script" text file into timed narration blocks.

Expected script shape (matches the demo script this app ships with):

    Some Title Line                     <- preamble, not spoken
    [0:00-0:20] Hook

    [SCREEN: do something on screen]    <- direction, not spoken
    Actual line that gets narrated.
    Another narrated line.

    [TITLE CARD: SOMETHING]             <- direction, not spoken

    [0:20-0:50] Why I Built It
    ...

Rules:
  * A line of the form "[start-end] optional title" starts a new timed
    block, e.g. "[0:00-0:20] Hook", "[1:30-1:55]". Start/end accept
    MM:SS or H:MM:SS, separated by "-" or the en-dash "-".
  * Any line that is entirely wrapped in [..] is a "direction" (camera /
    screen / editing instruction) and is never spoken.
  * Text appearing before the first timestamp block (e.g. a video title)
    is treated as a preamble and is not spoken.
  * Directions containing the word CARD (TITLE CARD, END CARD, ...) put
    the parser into "caption mode": subsequent plain-text lines, up to
    the next direction line or timestamp block, are treated as on-screen
    captions, not narration (e.g. the "TRACEBOARD / Image -> Trace -> SVG
    / ..." end card text). Blank lines don't cancel caption mode, since
    scripts often put one between the [CARD] direction and its text.
    Pass include_captions=True to narrate them anyway.
  * Everything else is narration.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

TIMESTAMP_RE = re.compile(r"^\[\s*([\d:]+)\s*[-–—]\s*([\d:]+)\s*\]\s*(.*)$")
DIRECTION_RE = re.compile(r"^\[(.+)\]$")


@dataclass
class Block:
    start: float | None  # seconds, None if the script has no timestamps
    end: float | None
    title: str = ""
    narration_lines: list[str] = field(default_factory=list)
    caption_lines: list[str] = field(default_factory=list)
    direction_lines: list[str] = field(default_factory=list)

    @property
    def narration_text(self) -> str:
        return " ".join(line.strip() for line in self.narration_lines if line.strip())

    @property
    def target_duration(self) -> float | None:
        if self.start is None or self.end is None:
            return None
        return max(0.0, self.end - self.start)


def parse_timecode(text: str) -> float:
    """'20' / '0:20' / '1:30' / '1:02:03' -> seconds (float)."""
    parts = [p.strip() for p in text.split(":")]
    parts = [float(p) for p in parts]
    if len(parts) == 1:
        return parts[0]
    if len(parts) == 2:
        m, s = parts
        return m * 60 + s
    if len(parts) == 3:
        h, m, s = parts
        return h * 3600 + m * 60 + s
    raise ValueError(f"Unrecognised timecode: {text!r}")


def parse_script(text: str, include_captions: bool = False) -> list[Block]:
    lines = text.splitlines()

    # Untimed scripts (no [start-end] lines) are treated as one narration
    # block so users can still synthesize plain text files.
    has_timestamps = any(TIMESTAMP_RE.match(raw.strip()) for raw in lines)
    if not has_timestamps:
        block = Block(start=None, end=None, title="Narration")
        caption_mode = False
        for raw_line in lines:
            line = raw_line.strip()
            if not line:
                continue

            dir_match = DIRECTION_RE.match(line)
            if dir_match:
                inner = dir_match.group(1)
                block.direction_lines.append(inner)
                caption_mode = "CARD" in inner.upper()
                continue

            if caption_mode and not include_captions:
                block.caption_lines.append(line)
                continue

            block.narration_lines.append(line)

        return [block] if block.narration_text else []

    blocks: list[Block] = []
    current: Block | None = None
    caption_mode = False

    def start_preamble_block():
        nonlocal current
        current = Block(start=None, end=None, title="(preamble - not spoken)")
        blocks.append(current)

    start_preamble_block()

    for raw_line in lines:
        line = raw_line.strip()

        ts_match = TIMESTAMP_RE.match(line)
        if ts_match:
            start_s = parse_timecode(ts_match.group(1))
            end_s = parse_timecode(ts_match.group(2))
            title = ts_match.group(3).strip()
            current = Block(start=start_s, end=end_s, title=title)
            blocks.append(current)
            caption_mode = False
            continue

        if not line:
            # Blank lines are just spacing (scripts often put a blank line
            # right after a "[TITLE CARD: ...]"/"[END CARD]" direction
            # before the caption text itself) - don't let them cancel
            # caption_mode. It's cancelled by the next direction line or
            # the next timestamp block instead.
            continue

        dir_match = DIRECTION_RE.match(line)
        if dir_match:
            inner = dir_match.group(1)
            current.direction_lines.append(inner)
            caption_mode = "CARD" in inner.upper()
            continue

        # Text before the first timestamp block (video title, notes, etc.)
        # is preamble, not narration.
        if current.start is None:
            if include_captions:
                current.narration_lines.append(line)
            else:
                current.caption_lines.append(line)
            continue

        if caption_mode and not include_captions:
            current.caption_lines.append(line)
            continue

        current.narration_lines.append(line)

    # Drop an empty leading preamble block so it doesn't clutter output.
    if blocks and blocks[0].start is None and not blocks[0].narration_text:
        blocks.pop(0)

    return blocks
