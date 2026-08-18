# Contributing

Thanks for contributing to `voiceover`.

## Development setup

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Running locally

```bash
python app.py examples/demo_script.txt --dry-run
python app.py examples/demo_script.txt
```

## Pull requests

- Keep changes focused and easy to review.
- Prefer small, well-tested updates.
- Update documentation when behavior changes.
- Avoid committing generated output files unless they are part of a release.

## Code style

- Follow the existing Python style in the project.
- Keep CLI behavior clear and predictable.
- Preserve compatibility with Python 3.9+.
