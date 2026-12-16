"""Set up and start Prasthan with one command, on Windows, Mac or Linux.

    python run.py            set up what is missing, start, and open the browser
    python run.py --check    start, confirm that it works, and stop (used by the automatic checks)

It uses only Python's standard library, so it runs before anything is installed.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BACKEND, FRONTEND = ROOT / "backend", ROOT / "frontend"
VENV = BACKEND / ".venv"
PYTHON = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def say(text: str) -> None:
    print(f"\n>> {text}", flush=True)


def stop(text: str) -> None:
    sys.exit(f"\nCan't start: {text}")


def run(command: list[str | Path], folder: Path) -> None:
    if subprocess.run([str(c) for c in command], cwd=folder).returncode:
        stop(f"this step failed: {' '.join(Path(str(c)).name if i == 0 else str(c) for i, c in enumerate(command))}\nCopy the lines above when you ask for help.")


def changed(stamp: Path, *files: Path) -> str | None:
    """The new fingerprint of `files` if it differs from the one saved in `stamp`."""
    mark = hashlib.sha256(b"".join(f.read_bytes() for f in files)).hexdigest()
    return None if stamp.exists() and stamp.read_text() == mark else mark


def prepare() -> None:
    if sys.version_info < (3, 11):
        stop(f"Python 3.11 or newer is needed. This is {sys.version.split()[0]}. Get it from https://www.python.org/downloads/")
    npm = shutil.which("npm")
    if not npm:
        stop("Node.js is needed. Get it from https://nodejs.org/, then open a new terminal.")

    if not PYTHON.exists():
        say("Making a private Python folder (first time only)")
        run([sys.executable, "-m", "venv", VENV], BACKEND)
    stamp, needs = VENV / "installed.txt", BACKEND / "requirements-dev.txt"
    if mark := changed(stamp, needs, BACKEND / "requirements.txt"):
        say("Installing the server's packages")
        run([PYTHON, "-m", "pip", "install", "-q", "--disable-pip-version-check", "-r", needs], BACKEND)
        stamp.write_text(mark)

    stamp, lock = FRONTEND / "node_modules" / "installed.txt", FRONTEND / "package-lock.json"
    if mark := changed(stamp, lock):
        say("Installing the web app's packages")
        run([npm, "ci", "--no-fund", "--no-audit"], FRONTEND)
        stamp.write_text(mark)
    say("Building the web app")
    run([npm, "run", "build", "--silent"], FRONTEND)

    say("Getting the speech models (80 MB, first time only)")
    if subprocess.run([str(PYTHON), "scripts/get_speech_models.py"], cwd=BACKEND).returncode:
        print("Couldn't get the speech models, so voice won't work yet. Everything else will.")


def free_port(first: int = 8000) -> int:
    for port in range(first, first + 20):
        with socket.socket() as probe:
            if probe.connect_ex(("127.0.0.1", port)):
                return port
    stop("no free port was found between 8000 and 8019.")
    raise AssertionError


def wait_until_ready(address: str, seconds: int = 60) -> bool:
    for _ in range(seconds * 2):
        try:
            with urllib.request.urlopen(address + "/api/health", timeout=2) as reply:
                return json.load(reply)["status"] == "ok"
        except OSError:
            time.sleep(0.5)
    return False


def main() -> None:
    check = "--check" in sys.argv
    prepare()
    port = free_port()
    address = f"http://localhost:{port}"
    if port != 8000:
        print("Port 8000 is in use, maybe by an older copy of Prasthan, so this one uses another.")
    say(f"Starting Prasthan at {address}  (press Ctrl+C to stop)")
    server = subprocess.Popen([str(PYTHON), "-m", "uvicorn", "app.main:app", "--port", str(port), "--no-access-log"],
                              cwd=BACKEND, env={"DEMO_MODE": "true", "PUBLIC_URL": address, **os.environ})
    try:
        if check:
            ready = wait_until_ready(address)
            page = urllib.request.urlopen(address, timeout=10).read() if ready else b""
            print("Server ready:", ready, "| Web page:", b"root" in page)
            server.terminate()
            sys.exit(0 if ready and b"root" in page else 1)
        threading.Thread(target=lambda: wait_until_ready(address) and webbrowser.open(address), daemon=True).start()
        server.wait()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        server.terminate()


if __name__ == "__main__":
    main()
