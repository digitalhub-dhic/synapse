"""Windowless launcher for Synapse Studio desktop app mode."""

import os
import socket
import subprocess
import sys
import time
import webbrowser
from pathlib import Path

STUDIO_DIR = Path(__file__).resolve().parent
APP_SCRIPT = STUDIO_DIR / "app.py"
URL = "http://127.0.0.1:11420"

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


def ensure_server():
    if port_open(11420):
        return
    pyw = Path(sys.executable)
    if pyw.name.lower() == "python.exe":
        cand = pyw.with_name("pythonw.exe")
        if cand.exists():
            pyw = cand
    subprocess.Popen(
        [str(pyw), str(APP_SCRIPT)],
        cwd=str(STUDIO_DIR),
        creationflags=0x08000000 | 0x00000008,  # CREATE_NO_WINDOW | DETACHED_PROCESS
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    deadline = time.time() + 8.0
    while time.time() < deadline:
        if port_open(11420):
            return
        time.sleep(0.15)


def open_app_window():
    for b in BROWSER_CANDIDATES:
        if b.exists():
            subprocess.Popen(
                [
                    str(b),
                    f"--app={URL}",
                    "--window-size=1220,840",
                    "--new-window",
                ],
                creationflags=0x00000008,
            )
            return
    webbrowser.open(URL)


if __name__ == "__main__":
    ensure_server()
    open_app_window()
