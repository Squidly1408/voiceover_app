# voiceover

Generate a narrated audio track from a timestamped video script using free Microsoft Edge neural voices.

This project reads a script like [examples/demo_script.txt](examples/demo_script.txt), ignores non-spoken directions and captions, synthesizes each timed segment with a chosen voice, and exports the final narration as MP3, WAV, or MP4.

## Features

- Parses timestamped scripts such as `[0:00-0:20] Intro`
- Ignores screen directions like `[SCREEN: ...]` and caption blocks by default
- Supports narration of captions or preamble when you pass `--include-captions`
- Uses Microsoft Edge neural voices via `edge-tts`
- Exports to `mp3`, `wav`, or `mp4`
- Offers timing alignment modes: `pad`, `fit`, and `none`
- Includes a preview mode with `--dry-run` before generating audio

## Demo

```powershell
python app.py examples\demo_script.txt --dry-run
python app.py examples\demo_script.txt
python app.py examples\demo_script.txt --voice en-US-JennyNeural --format wav -o narration.wav
```

## Requirements

- Python 3.9+
- [ffmpeg](https://ffmpeg.org/) installed and available on your `PATH`
- Internet access for Microsoft Edge voice synthesis

## Installation

```powershell
git clone https://github.com/your-username/voiceover.git
cd voiceover
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
```

## Usage

```powershell
# Preview what will be spoken without generating audio
python app.py examples\demo_script.txt --dry-run

# Generate MP3 using the default voice
python app.py examples\demo_script.txt

# Override voice, format, and output path
python app.py examples\demo_script.txt --voice en-US-JennyNeural --format wav -o out.wav
python app.py examples\demo_script.txt --format mp4

# See available voices, optionally filtered by locale or name
python app.py --list-voices en-US
python app.py --list-voices
```

### CLI options

```text
usage: app.py [-h] [-v VOICE] [-f {mp3,wav,mp4}] [-o OUTPUT]
              [--rate RATE] [--pitch PITCH] [--volume VOLUME]
              [--align {pad,fit,none}] [--include-captions]
              [--dry-run] [--list-voices [FILTER]]
              [script]
```

### Voice and tuning controls

```powershell
python app.py examples\demo_script.txt --rate +10% --pitch +5Hz --volume +10%
```

Valid `--rate`, `--pitch`, and `--volume` values follow the same delta style used by `edge-tts`, for example:

- `--rate +10%`
- `--rate -15%`
- `--pitch +5Hz`
- `--pitch -10Hz`
- `--volume +10%`

## Script format

```text
Video Title (not spoken - it's before the first timestamp)
[0:00-0:20] Section name

[SCREEN: a camera/editing direction - not spoken]
This plain text line IS spoken.
So is this one.

[TITLE CARD: SOME TEXT]

[0:20-0:50] Next section
...
```

### Parsing rules

- `[start-end] title` starts a new timed section. Examples: `[0:00-0:20] Hook` or `[1:30–1:55] Intro`
- Any line fully wrapped in `[...]` is treated as a direction and is not spoken
- Text before the first timestamp is treated as preamble and is skipped by default
- `[TITLE CARD: ...]` and similar card directives switch into caption mode
- Caption text is ignored unless `--include-captions` is set
- Everything else is narration

Run `--dry-run` any time you want to confirm exactly what will be spoken before generating audio.

## Timing alignment

The project supports three alignment behaviors:

- `pad` (default): pad short sections with silence so they stay aligned to script timestamps
- `fit`: like `pad`, but try to speed up over-long sections to fit their slot
- `none`: ignore timestamps and concatenate narration back-to-back

## Project structure

```text
.
├── app.py                   # CLI entry point
├── audio_assembler.py       # Assemble timed audio and export formats
├── script_parser.py         # Script parsing and block extraction
├── tts_engine.py            # Edge TTS wrapper for synthesis and voice listing
├── examples/
│   └── demo_script.txt     # Example script
├── output/                 # Local output directory for generated audio
├── requirements.txt        # Python dependencies
├── README.md               # Project documentation
├── LICENSE                 # MIT license
├── CONTRIBUTING.md         # Contribution guide
├── SECURITY.md            # Security reporting policy
├── pyproject.toml         # Package metadata for publishing
├── .gitignore             # Ignore local artifacts and environment files
└── .github/
    └── workflows/
        └── ci.yml         # Basic CI smoke test
```

## License

This project is licensed under the [MIT License](LICENSE).

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for local setup and contribution guidelines.

## Roadmap ideas

- Add a richer configuration file for default voice and render settings
- Improve support for multi-voice audio mixing per section
- Add more robust tests for parsing edge cases and script validation
- Provide a packaged release workflow for PyPI or GitHub Releases
