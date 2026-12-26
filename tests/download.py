"""Check that ffmpeg downloads survive a bad network and reject bad files.

Usage:  python tests/download.py
"""
import hashlib
import http.server
import io
import os
import sys
import tempfile
import threading
import zipfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src import ffmpeg_manager as manager  # noqa: E402

buffer = io.BytesIO()
with zipfile.ZipFile(buffer, "w") as archive:
    archive.writestr("imageio_ffmpeg/binaries/README.md", "not this one")
    archive.writestr(f"imageio_ffmpeg/binaries/{manager.get_ffmpeg_filename()}", "the binary")
WHEEL = buffer.getvalue()

script = []    # What the server does with each request, in order
requests = []


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        action = script.pop(0)
        requests.append(action)
        if action == "drop":
            self.close_connection = True
        elif action == "ok" or action == "cut":
            self.send_response(200)
            self.send_header("Content-Length", str(len(WHEEL)))
            self.end_headers()
            self.wfile.write(WHEEL if action == "ok" else WHEEL[:50])
        else:
            self.send_error(int(action))

    def log_message(self, *args):
        pass


def attempt(actions, checksum=hashlib.sha256(WHEEL).hexdigest()):
    """Return (installed, number of requests)."""
    script[:] = actions
    requests.clear()
    manager.FFMPEG_DIR = tempfile.mkdtemp()
    manager.SHA256 = {manager.get_platform_key(): checksum}
    try:
        manager.download_ffmpeg()
    except Exception as error:
        print("  refused:", error)
    return manager.is_ffmpeg_available(), len(requests)


def main():
    server = http.server.HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    manager.DOWNLOAD_URLS = {manager.get_platform_key(): f"http://127.0.0.1:{server.server_port}/ffmpeg.whl"}
    manager.RETRY_DELAYS = (0, 0)

    assert attempt(["ok"]) == (True, 1)
    assert attempt(["drop", "cut", "ok"]) == (True, 3), "should recover from dropped connections"
    assert attempt(["503", "ok"]) == (True, 2), "should retry a server error"
    assert attempt(["drop"] * 3) == (False, 3), "should give up after three tries"
    assert attempt(["410"]) == (False, 1), "should not retry a missing file"
    assert attempt(["ok"], checksum="0" * 64) == (False, 1), "should refuse a changed file"
    print("Download test passed")


if __name__ == "__main__":
    main()
