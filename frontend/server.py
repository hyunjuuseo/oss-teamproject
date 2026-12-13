"""Serve the Legibly frontend and run legibly's restore() on uploaded photos.

Run from the repository root after ``pip install ".[ocr]"``::

    python frontend/server.py

Then open http://localhost:8000 in a browser. Uses only the standard
library, so no web framework is needed.
"""
import json
import tempfile
from http.server import HTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from legibly.pipeline import restore

HERE = Path(__file__).resolve().parent
PORT = 8000
MAX_BYTES = 50 * 1024 * 1024


class Handler(SimpleHTTPRequestHandler):
    """Serve files in frontend/ and answer POST /restore with restore()'s JSON."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(HERE), **kwargs)

    def do_POST(self):
        url = urlparse(self.path)
        if url.path != "/restore":
            self.send_error(404)
            return
        size = int(self.headers.get("Content-Length") or 0)
        if not 0 < size <= MAX_BYTES:
            self._reply(400, {"error": "image_rejected"})
            return
        try:
            threshold = float(parse_qs(url.query).get("threshold", ["0.6"])[0])
            with tempfile.TemporaryDirectory() as tmp:
                image = Path(tmp) / "image.jpg"
                image.write_bytes(self.rfile.read(size))
                data = restore(str(image), str(Path(tmp) / "out"), threshold)
        except (ValueError, FileNotFoundError) as e:
            self._reply(400, {"error": "image_rejected", "detail": str(e)})
            return
        except Exception as e:  # report OCR failures to the page instead of hanging
            self._reply(500, {"error": "restore_failed", "detail": str(e)})
            return
        # Temporary paths mean nothing to the user and may reveal the machine's folders.
        data["input_image"] = "image.jpg"
        data["processed_image"] = None
        self._reply(200, data)

    def _reply(self, status, body):
        raw = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)


if __name__ == "__main__":
    print(f"Legibly frontend: http://localhost:{PORT}")
    HTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
