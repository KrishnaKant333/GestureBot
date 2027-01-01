#!/usr/bin/env python3
"""Download the MediaPipe Hand Landmarker model used by GestureBot.

This downloads the official Google MediaPipe Tasks hand landmarker model
(float16) to ml/models/hand_landmarker.task. The .task file is intentionally
not committed to git; run this script to reproduce the local setup.

Source (pinned):
  https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task
"""

from __future__ import annotations

import hashlib
import sys
import urllib.request
from pathlib import Path

MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/hand_landmarker/"
    "hand_landmarker/float16/1/hand_landmarker.task"
)
EXPECTED_SHA256 = "fbc2a30080c3c557093b5ddfc334698132eb341044ccee322ccf8bcf3607cde1"
EXPECTED_SIZE = 7_819_291

ROOT = Path(__file__).resolve().parents[2]
DEST = ROOT / "ml" / "models" / "hand_landmarker.task"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    DEST.parent.mkdir(parents=True, exist_ok=True)

    if DEST.exists():
        digest = sha256(DEST)
        if digest == EXPECTED_SHA256:
            print(f"OK: model already present: {DEST}")
            print(f"sha256: {digest}")
            return 0
        print(f"Existing file has unexpected sha256: {digest}", file=sys.stderr)
        print(f"Expected: {EXPECTED_SHA256}", file=sys.stderr)
        print("Re-downloading...", file=sys.stderr)

    tmp = DEST.with_suffix(".task.part")
    print(f"Downloading MediaPipe hand_landmarker (float16, v1)...")
    print(f"  from: {MODEL_URL}")
    print(f"  to:   {DEST}")
    try:
        with urllib.request.urlopen(MODEL_URL) as response, tmp.open("wb") as out:
            total = int(response.headers.get("Content-Length", "0")) or EXPECTED_SIZE
            read = 0
            while True:
                chunk = response.read(1024 * 1024)
                if not chunk:
                    break
                out.write(chunk)
                read += len(chunk)
                pct = (read / total * 100) if total else 0
                print(f"\r  {read / (1024*1024):.1f} MB ({pct:.0f}%)", end="", flush=True)
        print()
    except Exception:
        tmp.unlink(missing_ok=True)
        raise

    digest = sha256(tmp)
    size = tmp.stat().st_size
    if digest != EXPECTED_SHA256 or size != EXPECTED_SIZE:
        tmp.unlink(missing_ok=True)
        raise SystemExit(
            "Downloaded file failed verification.\n"
            f"  expected sha256: {EXPECTED_SHA256} ({EXPECTED_SIZE} bytes)\n"
            f"  got      sha256: {digest} ({size} bytes)"
        )

    tmp.replace(DEST)
    print("Download verified.")
    print(f"sha256: {digest}")
    print(f"size:   {size} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
