"""Start a packaged build with no cached ffmpeg, and check that it installs one and keeps running.

Usage:  python tests/launch.py PATH_TO_EXECUTABLE
"""
import os
import subprocess
import sys
import tempfile
import time


def main(executable):
    home = tempfile.mkdtemp()
    env = {**os.environ, "HOME": home, "USERPROFILE": home}
    ffmpeg = os.path.join(home, ".makerlapse", "bin", "ffmpeg.exe" if sys.platform == "win32" else "ffmpeg")
    log = os.path.join(home, ".makerlapse", "app.log")
    process = subprocess.Popen([os.path.abspath(executable)], env=env)

    def read_log():
        if not os.path.exists(log):
            return ""
        with open(log, encoding="utf-8", errors="replace") as f:
            return f.read()

    try:
        end = time.time() + 180
        while time.time() < end and process.poll() is None:
            if "FFmpeg downloaded" in read_log() or "ERROR" in read_log():
                break
            time.sleep(0.5)
        time.sleep(2)
        assert process.poll() is None, f"the app exited with code {process.returncode}\n{read_log()}"
        assert "FFmpeg downloaded" in read_log(), f"ffmpeg was not installed\n{read_log()}"
        assert os.access(ffmpeg, os.X_OK), "ffmpeg is not executable"
        print("Packaged app starts and installs ffmpeg")
    finally:
        if sys.platform == "win32":
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(process.pid)], capture_output=True)
        else:
            process.kill()


if __name__ == "__main__":
    main(sys.argv[1])
