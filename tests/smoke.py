"""Drive the real app: open photos, create a video, and capture every language.

Usage:  python tests/smoke.py OUTPUT_FOLDER
Needs an internet connection the first time, to download ffmpeg.
"""
import os
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtGui import QColor, QImage, QPainter  # noqa: E402
from PySide6.QtWidgets import QMessageBox  # noqa: E402

from src import ffmpeg_manager, i18n  # noqa: E402

PHOTOS = 45


def make_photos(folder):
    for i in range(PHOTOS):
        image = QImage(1600, 1200, QImage.Format.Format_RGB32)
        image.fill(QColor.fromHsv(200, 90, 210))
        painter = QPainter(image)
        painter.fillRect(500, 1000 - i * 18, 600, i * 18 + 40, QColor("#17213A"))
        painter.end()
        assert image.save(os.path.join(folder, f"img{i + 1}.jpg"))


def main(out):
    os.makedirs(out, exist_ok=True)
    work = tempfile.mkdtemp()
    i18n.SETTINGS_FILE = os.path.join(work, "settings.json")  # Leave the user's settings alone
    from src import app as makerlapse

    errors = []
    QMessageBox.critical = lambda *args: errors.append(args[2])
    app = makerlapse.create_app()
    window = makerlapse.MainWindow()
    window.show()

    def wait(seconds, until=lambda: False):
        end = time.time() + seconds
        while time.time() < end and not until():
            app.processEvents()
            time.sleep(0.005)
        return until()

    def capture(name):
        wait(0.3)
        assert window.grab().save(os.path.join(out, name + ".png"))

    wait(1.2)
    for code in i18n.LANGUAGES:
        window.change_language(code)
        capture(f"empty-{code}")
    window.change_language("en")

    # Non-Latin letters and an apostrophe: both have broken video creation before
    folder = os.path.join(work, "Ảnh của mẹ's 写真")
    os.mkdir(folder)
    make_photos(folder)
    window.open_folder(folder)
    assert wait(30, lambda: all(window.player._frames)), "preview did not load"
    capture("ready")

    assert wait(180, lambda: window.encoder_state != "downloading"), "ffmpeg download timed out"
    assert window.encoder_state == "ready", window.encoder_status

    # A failed attempt reports the problem and leaves the preview usable
    window.create_video()
    assert wait(30, lambda: window.encoder._process), "ffmpeg did not start"
    window.encoder.stop()
    assert wait(30, lambda: window.state == "ready"), "the app did not recover from a failure"
    assert len(errors) == 1, errors
    assert window.player.play_button.isEnabled(), "the play button stayed disabled after a failure"
    errors.clear()

    window.create_video()
    assert wait(120, lambda: window.state != "busy"), "video creation timed out"
    assert window.state == "done", errors
    capture("done")

    video = os.path.join(folder, "timelapse.mp4")
    info = subprocess.run([ffmpeg_manager.get_ffmpeg_path(), "-i", video],
                          capture_output=True, encoding="utf-8", errors="replace").stderr
    assert "1440x1080" in info and "30 fps" in info, info
    window.close()
    print("Smoke test passed")


if __name__ == "__main__":
    main(sys.argv[1])
