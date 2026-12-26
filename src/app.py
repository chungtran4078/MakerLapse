import os
import re
import subprocess
import sys
import threading

from PySide6.QtCore import QObject, Qt, QUrl, Signal
from PySide6.QtGui import QAction, QActionGroup, QDesktopServices, QFont, QFontDatabase, QIcon, QKeySequence, QPixmap
from PySide6.QtWidgets import (
    QApplication, QDialog, QFileDialog, QHBoxLayout, QLabel, QMainWindow, QMenu, QMessageBox, QPushButton,
    QVBoxLayout, QWidget,
)

from . import ffmpeg_manager, theme, video
from .i18n import LANGUAGES, get_language, set_language, t
from .logger import get_logger
from .version import __version__
from .widgets import LogoTile, Player, SegmentedControl, text

logger = get_logger(__name__)

APP_NAME = "MakerLapse"
APP_VERSION = __version__
APP_COPYRIGHT = "© chungtran4078"
COFFEE_URL = "https://chungtran4078.github.io/donate/"
GITHUB_URL = "https://github.com/chungtran4078/MakerLapse"
OUTPUT_NAME = "timelapse.mp4"

SIDEBAR_WIDTH = 252


def get_resource_path(filename):
    """Get resource path, supports both dev and frozen (PyInstaller) modes."""
    base_path = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base_path, "resources", filename)


def open_url(url):
    QDesktopServices.openUrl(QUrl(url))


def create_linux_desktop_file():
    """Create a .desktop file on Linux to fix the missing taskbar icon issue."""
    try:
        import shutil
        desktop_dir = os.path.expanduser("~/.local/share/applications")
        icon_dir = os.path.expanduser("~/.local/share/icons")
        os.makedirs(desktop_dir, exist_ok=True)
        os.makedirs(icon_dir, exist_ok=True)

        desktop_path = os.path.join(desktop_dir, "makerlapse.desktop")
        icon_dest_path = os.path.join(icon_dir, "makerlapse.png")

        icon_src_path = get_resource_path("icon.png")
        if os.path.exists(icon_src_path):
            shutil.copy2(icon_src_path, icon_dest_path)

        if getattr(sys, 'frozen', False):
            exec_path = os.path.abspath(sys.argv[0])
        else:
            exec_path = f"{sys.executable} {os.path.abspath(sys.argv[0])}"

        desktop_content = f"[Desktop Entry]\nVersion=1.0\nName={APP_NAME}\nExec={exec_path}\nIcon={icon_dest_path}\nTerminal=false\nType=Application\nStartupWMClass=MakerLapse\nCategories=AudioVideo;Video;Utility;\n"

        with open(desktop_path, "w") as f:
            f.write(desktop_content)
    except Exception as e:
        logger.warning(f"Could not create linux desktop file: {e}")


class Encoder(QObject):
    """Runs ffmpeg work on background threads and reports back through signals."""
    download_progress = Signal(int)
    download_done = Signal()
    download_failed = Signal(str)
    render_progress = Signal(float)
    render_done = Signal()
    render_failed = Signal(str)  # A text key or a raw message

    def __init__(self):
        super().__init__()
        self._process = None

    def download(self):
        threading.Thread(target=self._download, daemon=True).start()

    def render(self, image_paths, fps, min_dim, output_file):
        threading.Thread(target=self._render, args=(image_paths, fps, min_dim, output_file), daemon=True).start()

    def stop(self):
        """Stop a running ffmpeg, so it does not outlive the app."""
        if self._process and self._process.poll() is None:
            self._process.kill()

    def _download(self):
        try:
            last = -1

            def on_progress(downloaded, total):
                nonlocal last
                percent = int(downloaded / total * 100) if total > 0 else 0
                if percent != last:
                    last = percent
                    self.download_progress.emit(percent)

            ffmpeg_manager.download_ffmpeg(progress_callback=on_progress)
            self.download_done.emit()
        except Exception as e:
            logger.error(f"FFmpeg download error: {e}")
            self.download_failed.emit(str(e))

    def _render(self, image_paths, fps, min_dim, output_file):
        """Run ffmpeg, parse progress from stderr."""
        total_frames = len(image_paths)
        ffmpeg_path = ffmpeg_manager.get_ffmpeg_path()
        filelist_path = video.create_file_list(image_paths, fps)

        logger.info(f"Running FFmpeg: {ffmpeg_path} with {total_frames} frames, FPS: {fps}")

        try:
            self._process = subprocess.Popen(
                video.render_command(ffmpeg_path, filelist_path, min_dim, fps, output_file),
                stderr=subprocess.PIPE,
                stdout=subprocess.DEVNULL,
                stdin=subprocess.DEVNULL,
                encoding="utf-8",
                errors="replace",
                **video.popen_kwargs()
            )

            stderr_output = []
            for line in self._process.stderr:
                stderr_output.append(line)
                match = re.search(r'frame=\s*(\d+)', line)
                if match:
                    self.render_progress.emit(min(int(match.group(1)) / total_frames, 1.0))

            self._process.wait()

            if self._process.returncode == 0:
                logger.info(f"Video creation successful: {output_file}")
                self.render_done.emit()
            else:
                logger.error(f"FFmpeg failed with return code {self._process.returncode}")
                logger.error("FFmpeg stderr:\n" + "".join(stderr_output))
                self.render_failed.emit("error_video_failed")

        except Exception as e:
            logger.exception("Exception occurred while running FFmpeg")
            self.render_failed.emit(str(e))
        finally:
            if os.path.exists(filelist_path):
                os.remove(filelist_path)


class AboutDialog(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle(t("about"))
        layout = QVBoxLayout(self)
        layout.setContentsMargins(56, 28, 56, 24)
        layout.setSpacing(4)
        layout.addWidget(LogoTile(88), alignment=Qt.AlignmentFlag.AlignCenter)
        layout.addSpacing(12)
        for role, string in (("title", APP_NAME), ("", t("version", version=APP_VERSION)), ("small", APP_COPYRIGHT)):
            layout.addWidget(text(role, text=string), alignment=Qt.AlignmentFlag.AlignCenter)
        layout.addSpacing(14)
        close = QPushButton(t("close"), clicked=self.accept)
        layout.addWidget(close, alignment=Qt.AlignmentFlag.AlignCenter)
        layout.setSizeConstraint(QVBoxLayout.SizeConstraint.SetFixedSize)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.folder_path = None
        self.image_paths = []
        self.state = "empty"  # empty | ready | busy | done
        self.encoder_state = "ready" if ffmpeg_manager.is_ffmpeg_available() else "missing"  # or "downloading"
        self.encoder_status = None  # (text key, arguments) shown instead of the usual hint
        self.create_after_download = False

        self.encoder = Encoder()
        self.encoder.download_progress.connect(self._on_download_progress)
        self.encoder.download_done.connect(self._on_download_done)
        self.encoder.download_failed.connect(self._on_download_failed)
        self.encoder.render_progress.connect(self._on_render_progress)
        self.encoder.render_done.connect(lambda: self._set_state("done"))
        self.encoder.render_failed.connect(self._on_render_failed)

        self.setWindowTitle(APP_NAME)
        self.setAcceptDrops(True)
        self._system_family = QFontDatabase.systemFont(QFontDatabase.SystemFont.GeneralFont).family()
        self._build_actions()
        self._build_window()
        self._apply_language()
        QApplication.styleHints().colorSchemeChanged.connect(self._apply_theme)
        self.resize(900, 600)
        self.player.setFocus()

        if self.encoder_state == "missing":
            self._download_encoder()

    # --- Layout ---------------------------------------------------------

    def _build_actions(self):
        def action(slot, shortcut=None, role=QAction.MenuRole.NoRole):
            item = QAction(self, triggered=lambda: slot(), menuRole=role)
            if shortcut:
                item.setShortcut(QKeySequence(shortcut))
            self.addAction(item)
            return item

        self.open_action = action(self.browse_folder, "Ctrl+O")
        self.create_action = action(self.create_video, "Ctrl+Return")
        self.about_action = action(lambda: AboutDialog(self).exec(), role=QAction.MenuRole.AboutRole)
        self.github_action = action(lambda: open_url(GITHUB_URL))
        self.coffee_action = action(lambda: open_url(COFFEE_URL))
        if sys.platform == "darwin":
            # Elsewhere the footer links cover the same ground without a menu bar
            self.file_menu = self.menuBar().addMenu("")
            self.file_menu.addActions([self.open_action, self.create_action])
            self.help_menu = self.menuBar().addMenu("")
            self.help_menu.addActions([self.about_action, self.github_action, self.coffee_action])

    def _build_window(self):
        root = QWidget(objectName="window")
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(20, 14, 20, 8)
        layout.setSpacing(0)
        layout.addLayout(self._build_header())
        layout.addSpacing(12)
        body = QHBoxLayout()
        body.setSpacing(22)
        self.player = Player()
        self.player.browse.connect(self.browse_folder)
        body.addWidget(self.player, 1)
        body.addWidget(self._build_sidebar())
        layout.addLayout(body, 1)
        layout.addSpacing(6)
        layout.addLayout(self._build_footer())

    def _build_header(self):
        header = QHBoxLayout()
        header.setSpacing(10)
        header.addWidget(LogoTile(32))
        header.addWidget(text("title", text=APP_NAME))
        header.addStretch()
        self.language_button = QPushButton()
        self.language_button.setProperty("kind", "menu")
        menu = QMenu(self.language_button)
        group = QActionGroup(menu)
        for code, name in LANGUAGES.items():
            item = QAction(name, group, checkable=True, checked=code == get_language())
            item.triggered.connect(lambda _checked, code=code: self.change_language(code))
            menu.addAction(item)
        self.language_button.setMenu(menu)
        header.addWidget(self.language_button)
        return header

    def _build_sidebar(self):
        side = QWidget()
        side.setFixedWidth(SIDEBAR_WIDTH)
        layout = QVBoxLayout(side)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        def add(widget, space_before=0):
            layout.addSpacing(space_before)
            layout.addWidget(widget)
            return widget

        self.photos_label = add(text("small"))
        self.folder_label = add(text("strong"), 3)
        self.count_label = add(text("small", wordWrap=True), 1)
        self.browse_button = add(QPushButton(clicked=self.browse_folder), 9)

        self.fps_label = add(text("small"), 18)
        self.fps_choice = add(SegmentedControl(["24", "30"], "30"), 6)
        self.quality_label = add(text("small"), 14)
        self.quality_choice = add(SegmentedControl(list(video.QUALITY_MAP), "Full HD"), 6)
        for choice in (self.fps_choice, self.quality_choice):
            choice.changed.connect(self._on_setting)

        row = QHBoxLayout()
        self.length_label = text("small")
        self.length_value = text("strong")
        row.addWidget(self.length_label)
        row.addStretch()
        row.addWidget(self.length_value)
        layout.addSpacing(14)
        layout.addLayout(row)

        layout.addStretch()
        # Buy Me a Coffee button (hidden until a video is nearly done)
        self.coffee_button = QLabel(cursor=Qt.CursorShape.PointingHandCursor)
        pixmap = QPixmap(get_resource_path("buymeacoffee.png")).scaledToHeight(
            int(36 * self.devicePixelRatioF()), Qt.TransformationMode.SmoothTransformation)
        pixmap.setDevicePixelRatio(self.devicePixelRatioF())
        self.coffee_button.setPixmap(pixmap)
        self.coffee_button.mousePressEvent = lambda _event: open_url(COFFEE_URL)
        self.coffee_button.hide()
        layout.addWidget(self.coffee_button, alignment=Qt.AlignmentFlag.AlignCenter)
        layout.addStretch()

        self.status_label = add(text("small", wordWrap=True))
        self.show_button = add(QPushButton(clicked=lambda: show_folder(self.folder_path)), 8)
        self.create_button = add(QPushButton(clicked=self.create_video), 8)
        for button in (self.show_button, self.create_button):
            button.setProperty("tall", True)
        return side

    def _build_footer(self):
        footer = QHBoxLayout()
        footer.setSpacing(2)

        def link(action, string=""):
            button = QPushButton(string, clicked=action.trigger)
            button.setProperty("kind", "link")
            footer.addWidget(button)
            return button

        link(self.about_action, f"{APP_COPYRIGHT}  ·  {APP_VERSION}")
        footer.addStretch()
        self.github_link = link(self.github_action)
        self.coffee_link = link(self.coffee_action)
        return footer

    # --- Theme and language ---------------------------------------------

    def _apply_theme(self, *_args):
        dark = QApplication.styleHints().colorScheme() == Qt.ColorScheme.Dark
        colors = theme.DARK if dark else theme.LIGHT
        QApplication.instance().setStyleSheet(theme.stylesheet(dark))
        for choice in (self.fps_choice, self.quality_choice):
            choice.set_colors(colors["control"], colors["selected"])

    def change_language(self, code):
        set_language(code)
        self._apply_language()

    def _apply_language(self):
        """Set every text that does not depend on the current state."""
        font = QFont()
        font.setFamilies(theme.font_families(self._system_family, get_language()))
        QApplication.setFont(font)
        self._apply_theme()

        self.language_button.setText(f"{LANGUAGES[get_language()]}  ▾")
        self.photos_label.setText(t("photos_label"))
        self.fps_label.setText(t("fps_label"))
        self.quality_label.setText(t("quality_label"))
        self.length_label.setText(t("length_label"))
        self.show_button.setText(t("show_in_folder"))
        for item, key in ((self.open_action, "choose_folder"), (self.create_action, "create_video"),
                          (self.about_action, "about"), (self.github_action, "github"),
                          (self.coffee_action, "buymeacoffee")):
            item.setText(t(key))
        self.github_link.setText(t("github"))
        self.coffee_link.setText(t("buymeacoffee"))
        if sys.platform == "darwin":
            self.file_menu.setTitle(t("menu_file"))
            self.help_menu.setTitle(t("menu_help"))
        self.player.refresh_text()
        self._refresh()

    # --- State ----------------------------------------------------------

    def _set_state(self, state):
        self.state = state
        self.player.set_locked(state == "busy")
        if state == "done":
            self.player.seek(1)
        self._refresh()

    def _refresh(self):
        """Sync the sidebar with the current state."""
        busy = self.state == "busy"
        count = len(self.image_paths)
        name = (os.path.basename(self.folder_path) or self.folder_path) if self.folder_path else t("no_folder")
        self.folder_label.setText(self.folder_label.fontMetrics().elidedText(
            name, Qt.TextElideMode.ElideMiddle, SIDEBAR_WIDTH))
        self.folder_label.setToolTip(self.folder_path or "")
        self.count_label.setText(t("photo_count", count=count) if self.folder_path else t("formats_hint"))
        self.length_value.setText(t("seconds", value=f"{count / self._fps():.1f}") if count else "–")
        self.browse_button.setText(t("change_folder" if self.folder_path else "choose_folder"))
        self.browse_button.setEnabled(not busy)
        self.open_action.setEnabled(not busy)
        self.fps_choice.setEnabled(not busy)
        self.quality_choice.setEnabled(not busy)

        can_create = self.state in ("ready", "done") and self.encoder_state != "downloading"
        self.create_button.setEnabled(can_create)
        self.create_action.setEnabled(can_create)
        if not busy:
            self.create_button.setText(t("create_video"))
            self.coffee_button.setVisible(self.state == "done")
        self.show_button.setVisible(self.state == "done")
        if self.encoder_status:
            key, kwargs = self.encoder_status
            self.status_label.setText(t(key, **kwargs))
        else:
            self.status_label.setText(t("saved" if self.state == "done" else "output_hint"))

        # Yellow marks the next step: choose, then create, then open the result
        self._set_primary({"empty": self.browse_button, "ready": self.create_button, "done": self.show_button}
                          .get(self.state))

    def _set_primary(self, primary):
        for button in (self.browse_button, self.create_button, self.show_button):
            button.setProperty("kind", "primary" if button is primary and button.isEnabled() else "")
            button.style().unpolish(button)
            button.style().polish(button)

    def _fps(self):
        return int(self.fps_choice.value())

    def _on_setting(self, _value):
        self.player.set_fps(self._fps())
        if self.state == "done":
            self.state = "ready"  # The saved video no longer matches the settings
        self._refresh()

    # --- Choosing photos ------------------------------------------------

    def browse_folder(self):
        folder = QFileDialog.getExistingDirectory(self, t("choose_folder"), self.folder_path or "")
        if folder:
            self.open_folder(folder)

    def open_folder(self, folder):
        self.folder_path = os.path.normpath(folder)
        try:
            self.image_paths = video.collect_images(self.folder_path)
        except OSError as e:
            logger.error("Could not read folder %s: %s", folder, e)
            self.image_paths = []
        self._set_state("ready" if self.image_paths else "empty")
        self.player.load(self.image_paths)

    def _dragged_folder(self, event):
        if self.state != "busy":
            for url in event.mimeData().urls():
                if os.path.isdir(url.toLocalFile()):
                    return url.toLocalFile()
        return None

    def dragEnterEvent(self, event):
        if self._dragged_folder(event):
            event.acceptProposedAction()
            self.player.set_dropping(True)

    def dragLeaveEvent(self, _event):
        self.player.set_dropping(False)

    def dropEvent(self, event):
        self.player.set_dropping(False)
        folder = self._dragged_folder(event)
        if folder:
            event.acceptProposedAction()
            self.open_folder(folder)

    # --- Video encoder --------------------------------------------------

    def _download_encoder(self):
        if ffmpeg_manager.get_download_url() is None:
            self.encoder_status = ("platform_not_supported", {})
        else:
            self.encoder_state = "downloading"
            self.encoder_status = ("downloading_ffmpeg", {})
            self.encoder.download()
        self._refresh()

    def _on_download_progress(self, percent):
        self.encoder_status = ("downloading_progress", {"percent": percent})
        self.status_label.setText(t("downloading_progress", percent=percent))

    def _on_download_done(self):
        self.encoder_state = "ready"
        self.encoder_status = None
        self._refresh()
        if self.create_after_download:
            self.create_after_download = False
            self.create_video()

    def _on_download_failed(self, error):
        self.encoder_state = "missing"
        self.encoder_status = ("download_failed", {"error": error})
        self.create_after_download = False
        self._refresh()

    # --- Creating the video ---------------------------------------------

    def create_video(self):
        if self.state not in ("ready", "done") or self.encoder_state == "downloading":
            return
        if self.encoder_state == "missing":
            # The first download failed: try again, then carry on
            self.create_after_download = True
            self._download_encoder()
            return
        logger.info(f"Creating a timelapse in folder: {self.folder_path}")
        self._set_state("busy")
        self._on_render_progress(0)
        self.encoder.render(self.image_paths, self._fps(), video.QUALITY_MAP[self.quality_choice.value()],
                            os.path.join(self.folder_path, OUTPUT_NAME))

    def _on_render_progress(self, progress):
        """Light up the film strip as photos are encoded."""
        self.player.glide_to(progress)
        self.create_button.setText(t("creating", percent=int(progress * 100)))
        self.coffee_button.setVisible(progress >= 0.6)

    def _on_render_failed(self, error):
        self._set_state("ready")
        QMessageBox.critical(self, t("error_title"), t(error))

    def closeEvent(self, event):
        self.encoder.stop()
        super().closeEvent(event)


def show_folder(path):
    """Open a folder in the file manager."""
    QDesktopServices.openUrl(QUrl.fromLocalFile(path))


def create_app():
    # Windows taskbar icon fix
    if sys.platform == "win32":
        try:
            import ctypes
            myappid = f"chungtran4078.makerlapse.{APP_VERSION}"
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(myappid)
        except Exception as e:
            logger.warning("Could not set AppUserModelID for Windows: %s", e)
    elif sys.platform == "linux":
        create_linux_desktop_file()

    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setDesktopFileName("makerlapse")
    app.setStyle("Fusion")
    if sys.platform != "darwin" or not getattr(sys, "frozen", False):
        # The macOS bundle already has its own Dock icon
        app.setWindowIcon(QIcon(get_resource_path("icon.ico" if sys.platform == "win32" else "icon.png")))
    return app


def run():
    app = create_app()
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    run()
