import customtkinter as ctk
import tkinter as tk
from tkinter import filedialog, messagebox
import subprocess
import os
import sys
import re
import tempfile
import threading
import webbrowser
from .i18n import t
from . import ffmpeg_manager
from .version import __version__
from .logger import get_logger

logger = get_logger(__name__)

APP_NAME = "MakerLapse"
APP_VERSION = __version__
APP_COPYRIGHT = "© chungtran4078"

SUPPORTED_EXTENSIONS = {'.png', '.jpg', '.jpeg'}

# Resolution: quality -> min dimension — preserves original aspect ratio, scales by shortest side
QUALITY_MAP = {
    "HD":      720,
    "Full HD": 1080,
    "2K":      1440,
}

def natural_sort_key(filename):
    """Sort key for natural sorting: img2 < img10."""
    return [
        int(part) if part.isdigit() else part.lower()
        for part in re.split(r'(\d+)', filename)
    ]

def collect_images(folder_path):
    """Find all PNG/JPG images in a folder, sorted by name ascending."""
    images = []
    for f in os.listdir(folder_path):
        ext = os.path.splitext(f)[1].lower()
        if ext in SUPPORTED_EXTENSIONS:
            images.append(f)
    images.sort(key=natural_sort_key)
    return [os.path.join(folder_path, f) for f in images]

def create_file_list(image_paths, fps):
    """Create a temporary filelist.txt for ffmpeg concat demuxer."""
    duration = 1.0 / fps
    tmp = tempfile.NamedTemporaryFile(
        mode='w', suffix='.txt', delete=False, prefix='makerlapse_'
    )
    for path in image_paths:
        tmp.write(f"file '{path}'\n")
        tmp.write(f"duration {duration}\n")
    # Append last frame entry so it displays for the correct duration
    if image_paths:
        tmp.write(f"file '{image_paths[-1]}'\n")
    tmp.close()
    return tmp.name

def get_resource_path(filename):
    """Get resource path, supports both dev and frozen (py2app/PyInstaller) modes."""
    if getattr(sys, 'frozen', False):
        # PyInstaller: resources extracted to sys._MEIPASS/resources/
        base_path = getattr(sys, '_MEIPASS', os.path.abspath(os.path.dirname(sys.argv[0])))
        path = os.path.join(base_path, 'resources', filename)
        if os.path.exists(path):
            return path
        # Fallback: py2app puts resources next to executable
        return os.path.join(os.path.abspath(os.path.dirname(sys.argv[0])), filename)
    else:
        return os.path.abspath(os.path.join("src/resources", filename))

def get_icon_path():
    return get_resource_path("icon.png")

def open_folder(path):
    """Open folder in file manager (cross-platform)."""
    norm_path = os.path.normpath(path)
    if sys.platform == 'darwin':
        subprocess.Popen(['open', norm_path])
    elif sys.platform == 'win32':
        os.startfile(norm_path)
    else:
        subprocess.Popen(['xdg-open', norm_path])

class LockedDialog(ctk.CTkToplevel):
    """Base dialog that prevents dragging."""
    def _lock_position(self, x, y):
        self._locked_x = x
        self._locked_y = y
        self._check_position()

    def _check_position(self):
        try:
            if self.winfo_x() != self._locked_x or self.winfo_y() != self._locked_y:
                self.geometry(f"+{self._locked_x}+{self._locked_y}")
            self.after(50, self._check_position)
        except Exception:
            pass  # Window already destroyed

class AboutDialog(LockedDialog):
    """Custom About dialog for macOS."""
    def __init__(self, parent, icon_image=None):
        super().__init__(parent)
        self.title(t("about_title"))
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        # macOS: show only close button (red), hide minimize (yellow) and zoom (green)
        if sys.platform == 'darwin':
            self.tk.call("::tk::unsupported::MacWindowStyle", "style", self._w, "document", "closeBox")

        w, h = 300, 280
        x = parent.winfo_x() + (parent.winfo_width() - w) // 2
        y = parent.winfo_y() + (parent.winfo_height() - h) // 2
        self.geometry(f"{w}x{h}+{x}+{y}")
        self._lock_position(x, y)

        # Icon
        if icon_image:
            icon_label = ctk.CTkLabel(self, image=icon_image, text="")
            icon_label.pack(pady=(20, 10))

        # App name
        name_label = ctk.CTkLabel(self, text=APP_NAME, font=("Helvetica", 18, "bold"), text_color="#333")
        name_label.pack(pady=(0, 5))

        # Version
        ver_label = ctk.CTkLabel(self, text=f"Version {APP_VERSION} ({APP_VERSION})", font=("Helvetica", 12), text_color="#666")
        ver_label.pack(pady=(0, 5))

        # Copyright
        copy_label = ctk.CTkLabel(self, text=APP_COPYRIGHT, font=("Helvetica", 11), text_color="#888")
        copy_label.pack(pady=(0, 15))

        # OK button
        ok_btn = ctk.CTkButton(self, text="OK", command=self.destroy, width=80, corner_radius=8)
        ok_btn.pack(pady=(5, 20))


class FFmpegDownloadDialog(LockedDialog):
    """Dialog showing ffmpeg download progress."""
    def __init__(self, parent):
        super().__init__(parent)
        self.title(t("downloading_ffmpeg"))
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        self.attributes('-topmost', True)
        self.protocol("WM_DELETE_WINDOW", lambda: None)
        # macOS: modal style — rounded, no buttons, not draggable
        if sys.platform == 'darwin':
            self.tk.call("::tk::unsupported::MacWindowStyle", "style", self._w, "modal", "")

        w, h = 400, 120
        x = parent.winfo_x() + (parent.winfo_width() - w) // 2
        y = parent.winfo_y() + (parent.winfo_height() - h) // 2
        self.geometry(f"{w}x{h}+{x}+{y}")
        self._lock_position(x, y)

        self.status_label = ctk.CTkLabel(self, text=t("downloading_ffmpeg"), font=("Helvetica", 12))
        self.status_label.pack(pady=(20, 10))

        self.progress_bar = ctk.CTkProgressBar(self, width=350)
        self.progress_bar.set(0)
        self.progress_bar.pack(pady=(0, 20))

    def update_progress(self, progress, percent):
        """Update progress bar and label."""
        self.progress_bar.set(progress)
        self.status_label.configure(text=t("downloading_progress", percent=percent))

    def show_complete(self):
        """Show completion then auto-close."""
        self.status_label.configure(text=t("download_complete"))
        self.progress_bar.set(1.0)
        self.after(800, self.destroy)

    def show_error(self, error_msg):
        """Show error and allow closing."""
        self.status_label.configure(text=t("download_failed", error=error_msg))
        self.protocol("WM_DELETE_WINDOW", self.destroy)  # Allow closing

class MakerLapseApp:
    def __init__(self, root):
        self.root = root
        self.root.title(APP_NAME)
        self.root.resizable(False, False)
        self.root.configure(bg="#f2f4f8")

        if sys.platform == "linux":
            self._setup_linux_desktop_file()

        # Center window on screen
        w, h = 500, 500
        x = (self.root.winfo_screenwidth() - w) // 2
        y = (self.root.winfo_screenheight() - h) // 2
        self.root.geometry(f"{w}x{h}+{x}+{y}")

        # Load icon
        self.icon_photo = None
        self.about_icon = None
        
        # Windows taskbar icon fix
        if sys.platform == "win32":
            try:
                import ctypes
                myappid = f"chungtran4078.makerlapse.{APP_VERSION}"
                ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(myappid)
            except Exception as e:
                logger.warning("Could not set AppUserModelID for Windows: %s", e)

        icon_64 = get_resource_path("icon_64.png")
        icon_png = get_resource_path("icon.png")
        icon_80 = get_resource_path("icon_80.png")
        icon_ico = get_resource_path("icon.ico")

        try:
            if sys.platform == "win32" and os.path.exists(icon_ico):
                # On Windows, use .ico which contains multiple resolutions
                # (16, 32, 48, 64, 128, 256) for crisp display at all sizes.
                # Do NOT call iconphoto after this — it overrides the multi-res
                # ICO with a single-res PNG, causing blurry taskbar icons.
                self.root.iconbitmap(icon_ico)
            elif os.path.exists(icon_png):
                self.icon_photo = tk.PhotoImage(file=icon_png)
                self.root.iconphoto(True, self.icon_photo)
            elif os.path.exists(icon_64):
                self.icon_photo = tk.PhotoImage(file=icon_64)
                self.root.iconphoto(True, self.icon_photo)
        except Exception as e:
            logger.warning("Could not load window icon: %s", e)

        if os.path.exists(icon_80):
            self.about_icon = tk.PhotoImage(file=icon_80)

        # Custom About menu on macOS
        self._setup_macos_menu()

        self.folder_path = None
        self.is_processing = False

        self.create_widgets()

        # Check ffmpeg on startup
        self.root.after(100, self._check_ffmpeg_on_startup)

    def _setup_linux_desktop_file(self):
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

    def _check_ffmpeg_on_startup(self):
        """Check and download ffmpeg if not available on app startup."""
        if ffmpeg_manager.is_ffmpeg_available():
            return

        if ffmpeg_manager.get_download_url() is None:
            messagebox.showwarning(t("warning_title"), t("platform_not_supported"), parent=self.root)
            return

        # Show download dialog
        dialog = FFmpegDownloadDialog(self.root)

        def download_worker():
            try:
                def on_progress(downloaded, total):
                    if total > 0:
                        progress = downloaded / total
                        percent = int(progress * 100)
                        self.root.after(0, dialog.update_progress, progress, percent)

                ffmpeg_manager.download_ffmpeg(progress_callback=on_progress)
                self.root.after(0, dialog.show_complete)

            except Exception as e:
                self.root.after(0, dialog.show_error, str(e))

        thread = threading.Thread(target=download_worker, daemon=True)
        thread.start()

    def _setup_macos_menu(self):
        """Setup macOS app menu with About, Buy Me a Coffee, and GitHub links."""
        if sys.platform == 'darwin':
            self.root.createcommand('tkAboutDialog', self._show_about)

            menubar = tk.Menu(self.root)
            app_menu = tk.Menu(menubar, name='apple')
            menubar.add_cascade(menu=app_menu)
            app_menu.add_command(label=t('menu_about'), command=self._show_about)
            app_menu.add_separator()
            app_menu.add_command(
                label=t('menu_buymeacoffee'),
                command=lambda: webbrowser.open('https://buymeacoffee.com/chungtran4078')
            )
            app_menu.add_command(
                label=t('menu_github'),
                command=lambda: webbrowser.open('https://github.com/chungtran4078/MakerLapse')
            )
            self.root.config(menu=menubar)

    def _show_about(self):
        """Show custom About dialog."""
        AboutDialog(self.root, self.about_icon)

    def create_widgets(self):
        # logo_path = get_resource_path("logo.png")
        # if os.path.exists(logo_path):
        #     self.logo_image = tk.PhotoImage(file=logo_path)
        #     title = ctk.CTkLabel(self.root, text="", image=self.logo_image)
        # else:
        title = ctk.CTkLabel(self.root, text=t("header"), font=("Helvetica", 20, "bold"), text_color="#333")
        title.pack(pady=(20, 10))

        desc = ctk.CTkLabel(self.root, text=t("description"), font=("Helvetica", 12), text_color="#555")
        desc.pack(pady=5)

        btn_browse = ctk.CTkButton(self.root, text=t("browse_button"), command=self.browse_folder, font=("Helvetica", 11), text_color="black", corner_radius=8, width=200)
        btn_browse.pack(pady=5)

        self.folder_label = ctk.CTkLabel(self.root, text="", font=("Helvetica", 11), text_color="#007AFF", wraplength=450)
        self.folder_label.pack(pady=(0, 5))

        # FPS label
        fps_label = ctk.CTkLabel(self.root, text=t("fps_label"), font=("Helvetica", 12), text_color="#333")
        fps_label.pack(pady=(10, 2))

        # FPS radio buttons
        fps_frame = ctk.CTkFrame(self.root, fg_color="transparent")
        fps_frame.pack(pady=(0, 5), expand=False)

        self.fps_var = ctk.IntVar(value=30)

        fps_24 = ctk.CTkRadioButton(fps_frame, text="24", variable=self.fps_var, value=24, font=("Helvetica", 12), width=50, radiobutton_width=16, radiobutton_height=16)
        fps_24.pack(side="left", padx=(0, 8))

        fps_30 = ctk.CTkRadioButton(fps_frame, text="30", variable=self.fps_var, value=30, font=("Helvetica", 12), width=50, radiobutton_width=16, radiobutton_height=16)
        fps_30.pack(side="left")

        # Quality label
        quality_label = ctk.CTkLabel(self.root, text=t("quality_label"), font=("Helvetica", 12), text_color="#333")
        quality_label.pack(pady=(5, 2))

        # Quality radio buttons
        quality_frame = ctk.CTkFrame(self.root, fg_color="transparent")
        quality_frame.pack(pady=(0, 5), expand=False)

        self.quality_var = ctk.StringVar(value="Full HD")

        for q in ["HD", "Full HD", "2K"]:
            rb = ctk.CTkRadioButton(quality_frame, text=q, variable=self.quality_var, value=q, font=("Helvetica", 12), width=70, radiobutton_width=16, radiobutton_height=16)
            rb.pack(side="left", padx=(0, 6))

        self.make_btn = ctk.CTkButton(self.root, text=t("create_video_button"), command=self.make_timelapse, font=("Helvetica", 13, "bold"), text_color="black", corner_radius=8, width=200)
        self.make_btn.pack(pady=15)

        # Progress bar + status label (hidden by default)
        self.progress_bar = ctk.CTkProgressBar(self.root, width=400)
        self.progress_bar.set(0)

        self.status_label = ctk.CTkLabel(self.root, text="", font=("Helvetica", 11), text_color="#555")

        # Buy Me a Coffee button (hidden by default, shown with progress bar)
        self.bmc_btn = None
        bmc_path = get_resource_path("buymeacoffee.png")
        if os.path.exists(bmc_path):
            self.bmc_image = tk.PhotoImage(file=bmc_path)
            self.bmc_btn = ctk.CTkButton(
                self.root,
                image=self.bmc_image,
                text="",
                fg_color="transparent",
                hover_color=("gray90", "gray20"),
                command=lambda: webbrowser.open("https://buymeacoffee.com/chungtran4078"),
                width=170,
                height=48,
                cursor="hand2",
            )

    def browse_folder(self):
        if self.is_processing:
            return
        folder_selected = filedialog.askdirectory()
        if folder_selected:
            self.folder_path = folder_selected
            self.folder_label.configure(text=t("folder_prefix", path=self.folder_path))

    def make_timelapse(self):
        if self.is_processing:
            return

        if not self.folder_path:
            messagebox.showwarning(t("warning_title"), t("warning_no_folder"), parent=self.root)
            return

        logger.info(f"Starting make_timelapse in folder: {self.folder_path}")

        fps = self.fps_var.get()

        # Get resolution from quality setting
        quality = self.quality_var.get()
        min_dim = QUALITY_MAP[quality]
        self._video_width = -2
        self._video_height = min_dim
        # Preserve aspect ratio: scale=-2:min_dim (ensures divisible by 2 for codec)

        # Collect and validate images
        image_paths = collect_images(self.folder_path)
        if not image_paths:
            messagebox.showwarning(
                t("warning_no_images_title"),
                t("warning_no_images"),
                parent=self.root
            )
            return

        # Check ffmpeg availability
        if not ffmpeg_manager.is_ffmpeg_available():
            # Check if platform is supported
            if ffmpeg_manager.get_download_url() is None:
                messagebox.showerror(t("error_title"), t("platform_not_supported"), parent=self.root)
                return
            # Download ffmpeg first, then create video
            self._download_ffmpeg_then_make(image_paths, fps)
            return

        # ffmpeg available, create video
        self._start_make_video(image_paths, fps)

    def _download_ffmpeg_then_make(self, image_paths, fps):
        """Download ffmpeg then create video when done."""
        self.is_processing = True
        self.make_btn.configure(state="disabled")
        self.progress_bar.set(0)
        self.progress_bar.pack(pady=(0, 5))
        self.status_label.configure(text=t("downloading_ffmpeg"))
        self.status_label.pack(pady=(0, 5))

        def download_worker():
            try:
                def on_progress(downloaded, total):
                    if total > 0:
                        progress = downloaded / total
                        percent = int(progress * 100)
                        self.root.after(0, self._update_download_progress, progress, percent)

                ffmpeg_manager.download_ffmpeg(progress_callback=on_progress)
                # Download complete, continue with video creation
                self.root.after(0, self._on_download_complete, image_paths, fps)

            except Exception as e:
                self.root.after(0, self._on_download_error, str(e))

        thread = threading.Thread(target=download_worker, daemon=True)
        thread.start()

    def _update_download_progress(self, progress, percent):
        """Update ffmpeg download progress."""
        self.progress_bar.set(progress)
        self.status_label.configure(text=t("downloading_progress", percent=percent))

    def _on_download_complete(self, image_paths, fps):
        """Download complete, start video creation."""
        self.status_label.configure(text=t("download_complete"))
        self.is_processing = False
        self.make_btn.configure(state="normal")
        # Reset progress then start video creation
        self.root.after(500, lambda: self._start_make_video(image_paths, fps))

    def _on_download_error(self, error_msg):
        """Handle download failure."""
        logger.error(f"FFmpeg download error: {error_msg}")
        self._reset_ui()
        self._hide_progress_ui()
        messagebox.showerror(t("error_title"), t("download_failed", error=error_msg), parent=self.root)

    def _start_make_video(self, image_paths, fps):
        """Start video creation (ffmpeg is ready)."""
        ffmpeg_path = ffmpeg_manager.get_ffmpeg_path()

        # Disable UI and show progress bar
        self.is_processing = True
        self.make_btn.configure(state="disabled")
        self.progress_bar.set(0)
        self.progress_bar.pack(pady=(0, 5))
        self.status_label.configure(text=t("processing"))
        self.status_label.pack(pady=(0, 5))
        self.bmc_shown = False

        # Run ffmpeg on background thread
        thread = threading.Thread(
            target=self._run_ffmpeg,
            args=(ffmpeg_path, image_paths, fps),
            daemon=True
        )
        thread.start()

    def _run_ffmpeg(self, ffmpeg_path, image_paths, fps):
        """Run ffmpeg on background thread, parse progress from stderr."""
        total_frames = len(image_paths)
        output_file = os.path.join(self.folder_path, "timelapse.mp4")
        filelist_path = create_file_list(image_paths, fps)

        logger.info(f"Running FFmpeg: {ffmpeg_path} with {total_frames} frames, FPS: {fps}")

        try:
            kwargs = {}
            if sys.platform == "win32":
                kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW

            process = subprocess.Popen(
                [
                    ffmpeg_path,
                    "-y",
                    "-f", "concat",
                    "-safe", "0",
                    "-i", filelist_path,
                    "-vf", f"scale={self._video_width}:{self._video_height}",
                    "-c:v", "libx264",
                    "-pix_fmt", "yuv420p",
                    output_file
                ],
                stderr=subprocess.PIPE,
                stdout=subprocess.PIPE,
                universal_newlines=True,
                **kwargs
            )

            stderr_output = []
            # Parse stderr for progress
            for line in process.stderr:
                stderr_output.append(line)
                match = re.search(r'frame=\s*(\d+)', line)
                if match:
                    current_frame = int(match.group(1))
                    progress = min(current_frame / total_frames, 1.0)
                    self.root.after(0, self._update_progress, progress, current_frame, total_frames)

            process.wait()

            if process.returncode == 0:
                logger.info(f"Video creation successful: {output_file}")
                self.root.after(0, self._on_success, total_frames, output_file)
            else:
                error_log = "".join(stderr_output)
                logger.error(f"FFmpeg failed with return code {process.returncode}")
                logger.error(f"FFmpeg stderr:\n{error_log}")
                self.root.after(0, self._on_error, t("error_video_failed"))

        except Exception as e:
            logger.exception("Exception occurred during _run_ffmpeg")
            self.root.after(0, self._on_error, str(e))
        finally:
            if os.path.exists(filelist_path):
                os.remove(filelist_path)

    def _update_progress(self, progress, current_frame, total_frames):
        """Update progress bar (called from main thread)."""
        self.progress_bar.set(progress)
        self.status_label.configure(text=t("processing_progress", current=current_frame, total=total_frames, percent=int(progress * 100)))
        # Show Buy Me a Coffee when progress >= 60%
        if progress >= 0.6 and not self.bmc_shown and self.bmc_btn:
            self.bmc_btn.pack(pady=(5, 10))
            self.bmc_shown = True

    def _on_success(self, total_frames, output_file):
        """Handle ffmpeg completion (called from main thread)."""
        self.progress_bar.set(1.0)
        self.status_label.configure(text=t("completed", total=total_frames))
        self._reset_ui()
        # Delay to let progress bar render 100% before showing popup
        self.root.after(500, self._show_success, total_frames, output_file)

    def _show_success(self, total_frames, output_file):
        """Show success messagebox after delay."""
        norm_output = os.path.normpath(output_file)
        messagebox.showinfo(
            t("success_title"),
            t("success_message", total=total_frames, path=norm_output),
            parent=self.root
        )
        open_folder(self.folder_path)

    def _on_error(self, error_msg):
        """Handle ffmpeg error (called from main thread)."""
        logger.error(f"Error making video: {error_msg}")
        self.status_label.configure(text=t("error"))
        self._reset_ui()
        self._hide_progress_ui()
        messagebox.showerror(t("error_title"), error_msg, parent=self.root)

    def _reset_ui(self):
        """Re-enable UI after processing."""
        self.is_processing = False
        self.make_btn.configure(state="normal")

    def _hide_progress_ui(self):
        """Hide progress bar, status label and BMC button."""
        self.progress_bar.pack_forget()
        self.status_label.pack_forget()
        if self.bmc_btn:
            self.bmc_btn.pack_forget()

def run():
    # Enable DPI awareness on Windows for crisp rendering on high-DPI displays
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass

    root = ctk.CTk(className="MakerLapse")
    app = MakerLapseApp(root)
    root.mainloop()

if __name__ == "__main__":
    run()

