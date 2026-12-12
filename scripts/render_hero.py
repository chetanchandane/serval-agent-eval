"""Render docs/hero.gif from the deterministic frames in serval_eval.hero.

Usage:
    uv run python scripts/render_hero.py

Requires headless Chrome (for the screenshots) and ffmpeg (for the assembly). Both are
discovered automatically; override with CHROME_BIN and FFMPEG_BIN.

The output is deterministic: the same source tree produces the same GIF.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from serval_eval import hero  # noqa: E402

CHROME_CANDIDATES = [
    os.environ.get("CHROME_BIN"),
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    shutil.which("google-chrome"),
    shutil.which("chromium"),
]
FFMPEG_CANDIDATES = [os.environ.get("FFMPEG_BIN"), shutil.which("ffmpeg"), "/usr/local/bin/ffmpeg"]

OUT = ROOT / "docs" / "hero.gif"
FPS = 20


def _first_existing(candidates: list[str | None]) -> str:
    for candidate in candidates:
        if candidate and Path(candidate).exists():
            return candidate
    raise SystemExit("required binary not found")


def shoot(chrome: str, html: Path, png: Path) -> None:
    cmd = [
        chrome,
        "--headless",
        "--disable-gpu",
        "--no-sandbox",
        "--hide-scrollbars",
        "--force-device-scale-factor=2",
        f"--window-size={hero.WIDTH},{hero.HEIGHT}",
        f"--screenshot={png}",
        "--virtual-time-budget=1200",
        html.resolve().as_uri(),
    ]
    subprocess.run(cmd, check=True, capture_output=True)


def main() -> int:
    chrome = _first_existing(CHROME_CANDIDATES)
    ffmpeg = _first_existing(FFMPEG_CANDIDATES)
    print(f"chrome: {chrome}")
    print(f"ffmpeg: {ffmpeg}")

    with tempfile.TemporaryDirectory(prefix="serval-hero-") as tmp:
        work = Path(tmp)
        frames = hero.write_frames(work / "html")
        print(f"rendered {len(frames)} frames")

        shots = []
        for index, frame_path in enumerate(frames):
            png = work / "png" / (f"{index:03d}.png")
            png.parent.mkdir(parents=True, exist_ok=True)
            shoot(chrome, frame_path, png)
            shots.append(png)
            if (index + 1) % 24 == 0:
                print(f"  {index + 1}/{len(frames)} captured")

        # -loop 0 loops forever; the palette is fixed so the GIF stays small.
        cmd = [
            ffmpeg,
            "-y",
            "-loglevel",
            "error",
            "-framerate",
            str(FPS),
            "-i",
            str(work / "png" / "%03d.png"),
            "-filter_complex",
            "split[a][b];[a]palettegen=max_colors=128[p];[b][p]paletteuse=dither=bayer:bayer_scale=3",
            "-loop",
            "0",
            "-final_delay",
            "100",
            str(OUT),
        ]
        subprocess.run(cmd, check=True)

    size_mb = OUT.stat().st_size / (1024 * 1024)
    print(f"wrote {OUT.relative_to(ROOT)} ({size_mb:.2f} MB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
