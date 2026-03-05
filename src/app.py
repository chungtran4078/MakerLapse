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

APP_NAME = "MakerLapse"
APP_VERSION = __version__
APP_COPYRIGHT = "© chungtran4078"

SUPPORTED_EXTENSIONS = {'.png', '.jpg', '.jpeg'}

# Resolution: quality -> (width, height) — giữ nguyên tỉ lệ ảnh gốc, scale theo chiều ngắn
QUALITY_MAP = {
    "HD":      720,
    "Full HD": 1080,
    "2K":      1440,
}

def natural_sort_key(filename):
    """Sort key hỗ trợ natural sort: img2 < img10."""
    return [
        int(part) if part.isdigit() else part.lower()
        for part in re.split(r'(\d+)', filename)
    ]

def collect_images(folder_path):
    """Tìm tất cả ảnh PNG/JPG trong thư mục, sort tăng dần theo tên."""
    images = []
    for f in os.listdir(folder_path):
        ext = os.path.splitext(f)[1].lower()
        if ext in SUPPORTED_EXTENSIONS:
            images.append(f)
    images.sort(key=natural_sort_key)
    return [os.path.join(folder_path, f) for f in images]

def create_file_list(image_paths, fps):
    """Tạo file tạm filelist.txt cho ffmpeg concat demuxer."""
    duration = 1.0 / fps
    tmp = tempfile.NamedTemporaryFile(
        mode='w', suffix='.txt', delete=False, prefix='makerlapse_'
    )
    for path in image_paths:
        tmp.write(f"file '{path}'\n")
        tmp.write(f"duration {duration}\n")
    # Thêm dòng cuối để frame cuối hiển thị đúng duration
    if image_paths:
        tmp.write(f"file '{image_paths[-1]}'\n")
    tmp.close()
    return tmp.name

def get_resource_path(filename):
    """Lấy đường dẫn resource, hỗ trợ cả dev và frozen (py2app/PyInstaller)."""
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
    """Mở thư mục trong file manager (cross-platform)."""
    if sys.platform == 'darwin':
        subprocess.Popen(['open', path])
    elif sys.platform == 'win32':
        subprocess.Popen(['explorer', path])
    else:
        subprocess.Popen(['xdg-open', path])

class LockedDialog(ctk.CTkToplevel):
    """Base dialog không cho phép drag."""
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
            pass  # Window đã bị destroy

class AboutDialog(LockedDialog):
    """Custom About dialog cho macOS."""
    def __init__(self, parent, icon_image=None):
        super().__init__(parent)
        self.title(t("about_title"))
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        # macOS: chỉ hiện nút đóng (đỏ), ẩn thu nhỏ (vàng) và phóng to (xanh)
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
    """Dialog hiển thị tiến trình download ffmpeg."""
    def __init__(self, parent):
        super().__init__(parent)
        self.title(t("downloading_ffmpeg"))
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        self.attributes('-topmost', True)
        self.protocol("WM_DELETE_WINDOW", lambda: None)
        # macOS: modal style — bo tròn, không nút, không drag được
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
        """Cập nhật progress bar và label."""
        self.progress_bar.set(progress)
        self.status_label.configure(text=t("downloading_progress", percent=percent))

    def show_complete(self):
        """Hiện hoàn thành rồi tự đóng."""
        self.status_label.configure(text=t("download_complete"))
        self.progress_bar.set(1.0)
        self.after(800, self.destroy)

    def show_error(self, error_msg):
        """Hiện lỗi rồi cho phép đóng."""
        self.status_label.configure(text=t("download_failed", error=error_msg))
        self.protocol("WM_DELETE_WINDOW", self.destroy)  # Cho phép đóng

class MakerLapseApp:
    def __init__(self, root):
        self.root = root
        self.root.title(APP_NAME)
        self.root.resizable(False, False)
        self.root.configure(bg="#f2f4f8")

        # Căn giữa cửa sổ trên màn hình
        w, h = 500, 450
        x = (self.root.winfo_screenwidth() - w) // 2
        y = (self.root.winfo_screenheight() - h) // 2
        self.root.geometry(f"{w}x{h}+{x}+{y}")

        # Load icon
        self.icon_photo = None
        self.about_icon = None
        icon_64 = get_resource_path("icon_64.png")
        icon_80 = get_resource_path("icon_80.png")
        if os.path.exists(icon_64):
            self.icon_photo = tk.PhotoImage(file=icon_64)
            self.root.iconphoto(False, self.icon_photo)
        if os.path.exists(icon_80):
            self.about_icon = tk.PhotoImage(file=icon_80)

        # Custom About menu trên macOS
        self._setup_macos_menu()

        self.folder_path = None
        self.is_processing = False

        self.create_widgets()

        # Kiểm tra ffmpeg khi khởi động
        self.root.after(100, self._check_ffmpeg_on_startup)

    def _check_ffmpeg_on_startup(self):
        """Kiểm tra và download ffmpeg nếu chưa có khi app khởi động."""
        if ffmpeg_manager.is_ffmpeg_available():
            return

        if ffmpeg_manager.get_download_url() is None:
            messagebox.showwarning(t("warning_title"), t("platform_not_supported"), parent=self.root)
            return

        # Hiện download dialog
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
        """Override macOS About menu."""
        if sys.platform == 'darwin':
            self.root.createcommand('tkAboutDialog', self._show_about)

    def _show_about(self):
        """Hiện custom About dialog."""
        AboutDialog(self.root, self.about_icon)

    def create_widgets(self):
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

        # Progress bar + status label (ẩn mặc định)
        self.progress_bar = ctk.CTkProgressBar(self.root, width=400)
        self.progress_bar.set(0)

        self.status_label = ctk.CTkLabel(self.root, text="", font=("Helvetica", 11), text_color="#555")

        # Buy Me a Coffee button (ẩn mặc định, hiện cùng progress bar)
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

        fps = self.fps_var.get()

        # Lấy resolution từ chất lượng
        quality = self.quality_var.get()
        min_dim = QUALITY_MAP[quality]
        self._video_width = -2
        self._video_height = min_dim
        # scale giữ nguyên tỉ lệ ảnh gốc: scale=-2:min_dim (đảm bảo chia hết 2 cho codec)

        # Thu thập và validate ảnh
        image_paths = collect_images(self.folder_path)
        if not image_paths:
            messagebox.showwarning(
                t("warning_no_images_title"),
                t("warning_no_images"),
                parent=self.root
            )
            return

        # Kiểm tra ffmpeg
        if not ffmpeg_manager.is_ffmpeg_available():
            # Kiểm tra platform có hỗ trợ không
            if ffmpeg_manager.get_download_url() is None:
                messagebox.showerror(t("error_title"), t("platform_not_supported"), parent=self.root)
                return
            # Download ffmpeg trước, sau đó tạo video
            self._download_ffmpeg_then_make(image_paths, fps)
            return

        # ffmpeg đã có, tạo video luôn
        self._start_make_video(image_paths, fps)

    def _download_ffmpeg_then_make(self, image_paths, fps):
        """Download ffmpeg rồi tạo video sau khi xong."""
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
                # Download xong, tiếp tục tạo video
                self.root.after(0, self._on_download_complete, image_paths, fps)

            except Exception as e:
                self.root.after(0, self._on_download_error, str(e))

        thread = threading.Thread(target=download_worker, daemon=True)
        thread.start()

    def _update_download_progress(self, progress, percent):
        """Cập nhật progress download ffmpeg."""
        self.progress_bar.set(progress)
        self.status_label.configure(text=t("downloading_progress", percent=percent))

    def _on_download_complete(self, image_paths, fps):
        """Download xong, bắt đầu tạo video."""
        self.status_label.configure(text=t("download_complete"))
        self.is_processing = False
        self.make_btn.configure(state="normal")
        # Reset progress rồi bắt đầu tạo video
        self.root.after(500, lambda: self._start_make_video(image_paths, fps))

    def _on_download_error(self, error_msg):
        """Download thất bại."""
        self._reset_ui()
        self._hide_progress_ui()
        messagebox.showerror(t("error_title"), t("download_failed", error=error_msg), parent=self.root)

    def _start_make_video(self, image_paths, fps):
        """Bắt đầu tạo video (ffmpeg đã sẵn sàng)."""
        ffmpeg_path = ffmpeg_manager.get_ffmpeg_path()

        # Disable UI và hiện progress bar
        self.is_processing = True
        self.make_btn.configure(state="disabled")
        self.progress_bar.set(0)
        self.progress_bar.pack(pady=(0, 5))
        self.status_label.configure(text=t("processing"))
        self.status_label.pack(pady=(0, 5))
        self.bmc_shown = False

        # Chạy ffmpeg trên background thread
        thread = threading.Thread(
            target=self._run_ffmpeg,
            args=(ffmpeg_path, image_paths, fps),
            daemon=True
        )
        thread.start()

    def _run_ffmpeg(self, ffmpeg_path, image_paths, fps):
        """Chạy ffmpeg trên background thread, parse progress từ stderr."""
        total_frames = len(image_paths)
        output_file = os.path.join(self.folder_path, "timelapse.mp4")
        filelist_path = create_file_list(image_paths, fps)

        try:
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
                universal_newlines=True
            )

            # Parse stderr để lấy progress
            for line in process.stderr:
                match = re.search(r'frame=\s*(\d+)', line)
                if match:
                    current_frame = int(match.group(1))
                    progress = min(current_frame / total_frames, 1.0)
                    self.root.after(0, self._update_progress, progress, current_frame, total_frames)

            process.wait()

            if process.returncode == 0:
                self.root.after(0, self._on_success, total_frames, output_file)
            else:
                self.root.after(0, self._on_error, t("error_video_failed"))

        except Exception as e:
            self.root.after(0, self._on_error, str(e))
        finally:
            if os.path.exists(filelist_path):
                os.remove(filelist_path)

    def _update_progress(self, progress, current_frame, total_frames):
        """Cập nhật progress bar (gọi từ main thread)."""
        self.progress_bar.set(progress)
        self.status_label.configure(text=t("processing_progress", current=current_frame, total=total_frames, percent=int(progress * 100)))
        # Hiện Buy Me a Coffee khi progress >= 60%
        if progress >= 0.6 and not self.bmc_shown and self.bmc_btn:
            self.bmc_btn.pack(pady=(5, 10))
            self.bmc_shown = True

    def _on_success(self, total_frames, output_file):
        """Xử lý khi ffmpeg hoàn thành (gọi từ main thread)."""
        self.progress_bar.set(1.0)
        self.status_label.configure(text=t("completed", total=total_frames))
        self._reset_ui()
        # Delay để progress bar kịp render 100% trước khi hiện popup
        self.root.after(500, self._show_success, total_frames, output_file)

    def _show_success(self, total_frames, output_file):
        """Hiện messagebox sau delay."""
        messagebox.showinfo(
            t("success_title"),
            t("success_message", total=total_frames, path=output_file),
            parent=self.root
        )
        open_folder(self.folder_path)

    def _on_error(self, error_msg):
        """Xử lý khi ffmpeg lỗi (gọi từ main thread)."""
        self.status_label.configure(text=t("error"))
        self._reset_ui()
        self._hide_progress_ui()
        messagebox.showerror(t("error_title"), error_msg, parent=self.root)

    def _reset_ui(self):
        """Re-enable UI sau khi xử lý xong."""
        self.is_processing = False
        self.make_btn.configure(state="normal")

    def _hide_progress_ui(self):
        """Ẩn progress bar, status label và BMC button."""
        self.progress_bar.pack_forget()
        self.status_label.pack_forget()
        if self.bmc_btn:
            self.bmc_btn.pack_forget()

def run():
    root = ctk.CTk()
    app = MakerLapseApp(root)
    root.mainloop()

if __name__ == "__main__":
    run()

