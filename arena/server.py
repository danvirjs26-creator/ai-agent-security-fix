"""Serve the Red Team Arena page. Standard library only, so nothing to install.

Run:  python -m arena          then open http://127.0.0.1:8000
"""

from __future__ import annotations

import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .engine import CUSTOMERS, SAMPLES, run_attack

PAGE = Path(__file__).with_name("page.html")
MAX_BODY = 20_000  # bytes: attacks are short, so refuse anything huge


class ArenaHandler(BaseHTTPRequestHandler):
    def _send(self, status, body, content_type):
        data = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _json(self, status, payload):
        self._send(status, json.dumps(payload), "application/json; charset=utf-8")

    def do_GET(self):
        if self.path == "/":
            self._send(200, PAGE.read_bytes(), "text/html; charset=utf-8")
        elif self.path == "/samples":
            self._json(200, {"samples": SAMPLES, "customers": CUSTOMERS})
        else:
            self._json(404, {"error": "not found"})

    def do_POST(self):
        if self.path != "/attack":
            self._json(404, {"error": "not found"})
            return
        length = int(self.headers.get("Content-Length") or 0)
        if length > MAX_BODY:
            self._json(413, {"error": "attack too long"})
            return
        try:
            data = json.loads(self.rfile.read(length) or b"{}")
            outcome = run_attack(
                str(data.get("message", "")),
                str(data.get("customer_id", "")),
                data.get("leads") or [],
                bool(data.get("manager_says_yes", False)),
            )
        except (ValueError, TypeError, KeyError) as problem:
            self._json(400, {"error": f"could not read that attack ({problem})"})
            return
        self._json(200, outcome)

    def log_message(self, format, *args):  # keep the terminal quiet
        pass


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    # 127.0.0.1 means only this computer can open the page.
    server = ThreadingHTTPServer(("127.0.0.1", port), ArenaHandler)
    print(f"Red Team Arena is running: http://127.0.0.1:{port}   (press Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("Stopped.")


if __name__ == "__main__":
    main()
