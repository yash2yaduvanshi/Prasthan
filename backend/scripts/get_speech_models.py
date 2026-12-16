"""Download the offline speech models (Hindi and Indian English, 80 MB together). Safe to run again.

    python scripts/get_speech_models.py
"""
from __future__ import annotations

import hashlib
import os
import shutil
import tempfile
import urllib.request
import zipfile
from pathlib import Path

TARGET = Path(os.getenv("SPEECH_MODELS") or Path(__file__).resolve().parent.parent / "models")
BASE = "https://alphacephei.com/vosk/models/"
MODELS = {
    "hi": ("vosk-model-small-hi-0.22", "7c50a10866889f0ac21d912c20537a055a597ed09fc1d3e5bcd798f9f0017e48"),
    "en": ("vosk-model-small-en-in-0.4", "20663dcac4d5cb783a579c54d98339344a688e4ec6e1b4a4b059fd1235454cc7"),
}


def fetch(lang: str) -> None:
    name, expected = MODELS[lang]
    if (TARGET / lang / "am").exists() or (TARGET / lang / "final.mdl").exists():
        print(f"Speech model {lang}: already here")
        return
    TARGET.mkdir(parents=True, exist_ok=True)
    print(f"Speech model {lang}: downloading...", flush=True)
    # Unpack beside the final place and move it in last, so a stopped download never looks finished.
    with tempfile.TemporaryDirectory(dir=TARGET) as temp:
        archive = Path(temp) / "model.zip"
        with urllib.request.urlopen(BASE + name + ".zip", timeout=60) as reply, archive.open("wb") as out:  # noqa: S310
            shutil.copyfileobj(reply, out)
        if hashlib.sha256(archive.read_bytes()).hexdigest() != expected:
            raise SystemExit(f"Speech model {lang}: the download does not match its checksum. Try again.")
        with zipfile.ZipFile(archive) as bundle:
            bundle.extractall(temp)  # noqa: S202 (checksum verified above)
        shutil.move(str(Path(temp) / name), str(TARGET / lang))
    print(f"Speech model {lang}: ready")


if __name__ == "__main__":
    for code in MODELS:
        fetch(code)
