# Regenerating the galaxy

From the repository root in the prepared Windows workspace, run

    .\.venv\Scripts\python.exe scripts\generate_galaxy.py

This replaces `assets/galaxy.gif`. Keep the ignored `.tools` directory alongside this virtual environment because it holds its Python runtime.

## Fresh checkout

Use Python 3.12 with Consolas Bold on Windows, DejaVu Sans Mono Bold on Linux or Menlo on macOS. Font differences can change the appearance and file size.

On Windows with Python installed, run

    python -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    .\.venv\Scripts\python.exe scripts\generate_galaxy.py

On Linux or macOS, run

    python3 -m venv .venv
    .venv/bin/python -m pip install -r requirements.txt
    .venv/bin/python scripts/generate_galaxy.py

## Customization

Edit the constants at the top of `scripts/generate_galaxy.py` and rerun the generator.

- Keep six entries in `LANGUAGES`. Each pair shares an arm. Adjust `LABEL_SIZE` and `GLOW` for readability. The renderer checks label bounds and separation in every frame.
- Change `COUNT` and `SEED` for density and placement. Each hex value in `COLORS` corresponds to a radius in `STOPS`.
- Set `INCLINATION` and `ROLL` in degrees. Keep `TURNS` integral for a seamless loop. Increase `SECONDS` for a slower orbit.
- Increasing `FPS`, `WIDTH` or `HEIGHT` usually increases file size. Check the GIF at full width before publishing.
