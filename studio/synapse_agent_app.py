"""Standalone compiled desktop entry point for Synapse Agent & Studio Software."""

from __future__ import annotations

import os
import socket
import subprocess
import sys
import threading
import time
import webbrowser
from pathlib import Path

from werkzeug.serving import make_server

import app as studio_app

APP_PORT = studio_app.APP_PORT
URL = f"http://127.0.0.1:{APP_PORT}"
PROFILE_DIR = Path(os.environ.get("LOCALAPPDATA", r"C:\Temp")) / "SynapseAgentSoftware"

BROWSER_CANDIDATES = [
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
]


def port_open(port: int) -> bool:
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.35):
            return True
    except OSError:
        return False


def main() -> None:
    # Stop any stale uncompiled app.py server only if starting fresh fails, otherwise reuse healthy port
    server = None
    started_server = False
    if not port_open(APP_PORT):
        server = make_server("127.0.0.1", APP_PORT, studio_app.app, threaded=True)
        t = threading.Thread(target=server.serve_forever, daemon=True)
        t.start()
        started_server = True

    PROFILE_DIR.mkdir(parents=True, exist_ok=True)
    proc = None
    for b in BROWSER_CANDIDATES:
        if b.exists():
            proc = subprocess.Popen(
                [
                    str(b),
                    f"--app={URL}",
                    f"--user-data-dir={PROFILE_DIR}",
                    "--window-size=1320,860",
                    "--no-first-run",
                    "--no-default-browser-check",
                ],
                creationflags=0x00000008,
            )
            break

    if proc is None:
        webbrowser.open(URL)
        if server:
            try:
                while True:
                    time.sleep(1.0)
            except KeyboardInterrupt:
                server.shutdown()
        return

    t0 = time.time()
    proc.wait()
    elapsed = time.time() - t0
    if started_server and server is not None:
        # If browser exited right away (reused existing window), keep serving until port released
        if elapsed < 2.0:
            try:
                while True:
                    time.sleep(2.0)
            except KeyboardInterrupt:
                pass
        server.shutdown()


if __name__ == "__main__":
    main()
