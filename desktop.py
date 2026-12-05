"""Desktop entry point.

Runs the Streamlit dashboard on a private localhost port and shows it in a
native window (Edge WebView2 on Windows 10/11, WebKit on macOS/Linux). No
browser tab, nothing reachable from the network; closing the window stops
the server.

    python desktop.py
"""

import socket
import subprocess
import sys
import time
from pathlib import Path

import webview

TITLE = "News Coverage Intelligence"
APP_DIR = Path(__file__).resolve().parent / "src"


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _wait_for_server(port: int, proc: subprocess.Popen, timeout: float = 90) -> bool:
    end = time.time() + timeout
    while time.time() < end:
        if proc.poll() is not None:  # server crashed on startup
            return False
        with socket.socket() as s:
            s.settimeout(0.25)
            if s.connect_ex(("127.0.0.1", port)) == 0:
                return True
        time.sleep(0.2)
    return False


def main():
    port = _free_port()
    server = subprocess.Popen(
        [sys.executable, "-m", "streamlit", "run", "app.py",
         "--server.address=127.0.0.1", f"--server.port={port}"],
        cwd=APP_DIR,
    )
    try:
        if _wait_for_server(port, server):
            webview.create_window(TITLE, f"http://127.0.0.1:{port}",
                                  width=1360, height=880, min_size=(960, 640))
        else:
            webview.create_window(
                f"{TITLE} - startup error",
                html="<h2 style='font-family:sans-serif;padding:40px'>The dashboard "
                     "server didn't start. Run <code>streamlit run src/app.py</code> "
                     "in a terminal to see the error.</h2>")
        webview.start()
    finally:
        server.terminate()


if __name__ == "__main__":
    main()
