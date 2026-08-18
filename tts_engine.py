"""Thin wrapper around the `edge-tts` library (free Microsoft Edge neural
voices — the same engine/voices used in Edge's "Read Aloud" feature)."""
from __future__ import annotations

import asyncio

import edge_tts


async def _synth(text: str, voice: str, out_path: str, rate: str, volume: str, pitch: str):
    communicate = edge_tts.Communicate(
        text, voice=voice, rate=rate, volume=volume, pitch=pitch
    )
    await communicate.save(out_path)


def synthesize(
    text: str,
    voice: str,
    out_path: str,
    rate: str = "+0%",
    volume: str = "+0%",
    pitch: str = "+0Hz",
) -> None:
    """Synthesize `text` with `voice` to an mp3 file at `out_path`."""
    asyncio.run(_synth(text, voice, out_path, rate, volume, pitch))


async def _list_voices():
    return await edge_tts.list_voices()


def list_voices(filter_text: str = "") -> list[dict]:
    """Return available voices, optionally filtered by a case-insensitive
    substring match against ShortName or Locale."""
    voices = asyncio.run(_list_voices())
    if not filter_text:
        return voices
    needle = filter_text.lower()
    return [
        v for v in voices
        if needle in v["ShortName"].lower() or needle in v["Locale"].lower()
    ]
