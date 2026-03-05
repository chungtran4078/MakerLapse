import customtkinter as ctk
import tkinter as tk
from tkinter import filedialog, messagebox
from PIL import Image, ImageTk
import subprocess
import os
import sys
import re
import tempfile
import threading
import webbrowser
from .i18n import t

APP_NAME = "Maker Lapse"
APP_VERSION = "1.0.0"
APP_COPYRIGHT = "© chungtran4078"

SUPPORTED_EXTENSIONS = {'.png', '.jpg', '.jpeg'}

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
        base_path = os.path.abspath(os.path.dirname(sys.argv[0]))
        return os.path.join(base_path, filename)
    else:
        return os.path.abspath(os.path.join("src/resources", filename))

def get_ffmpeg_path():
    return get_resource_path("ffmpeg")

def get_icon_path():
    return get_resource_path("icon.png")

class AboutDialog(ctk.CTkToplevel):
    """Custom About dialog cho macOS."""
    def __init__(self, parent, icon_image=None):
        super().__init__(parent)
        self.title(t("about_title"))
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        w, h = 300, 280
        x = parent.winfo_x() + (parent.winfo_width() - w) // 2
        y = parent.winfo_y() + (parent.winfo_height() - h) // 2
        self.geometry(f"{w}x{h}+{x}+{y}")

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


class MakerLapseApp:
    def __init__(self, root):
        self.root = root
        self.root.title(APP_NAME)
        self.root.resizable(False, False)
        self.root.configure(bg="#f2f4f8")

        # Căn giữa cửa sổ trên màn hình
        w, h = 500, 400
        x = (self.root.winfo_screenwidth() - w) // 2
        y = (self.root.winfo_screenheight() - h) // 2
        self.root.geometry(f"{w}x{h}+{x}+{y}")

        # Load icon
        self.icon_photo = None
        self.about_icon = None
        icon_path = get_icon_path()
        if os.path.exists(icon_path):
            icon_img = Image.open(icon_path)
            # Icon cho window
            self.icon_photo = ImageTk.PhotoImage(icon_img.resize((64, 64)))
            self.root.iconphoto(False, self.icon_photo)
            # Icon cho About dialog
            self.about_icon = ctk.CTkImage(icon_img, size=(80, 80))

        # Custom About menu trên macOS
        self._setup_macos_menu()

        self.folder_path = None
        self.is_processing = False

        self.create_widgets()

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

        fps_frame = ctk.CTkFrame(self.root, fg_color="transparent")
        fps_frame.pack(pady=(15, 5), expand=False)

        self.fps_var = ctk.IntVar(value=30)

        fps_label = ctk.CTkLabel(fps_frame, text=t("fps_label"), font=("Helvetica", 12), text_color="#333")
        fps_label.pack(side="left", padx=(0, 10))

        fps_24 = ctk.CTkRadioButton(fps_frame, text="24", variable=self.fps_var, value=24, font=("Helvetica", 12), width=60)
        fps_24.pack(side="left", padx=(0, 10))

        fps_30 = ctk.CTkRadioButton(fps_frame, text="30", variable=self.fps_var, value=30, font=("Helvetica", 12), width=60)
        fps_30.pack(side="left")

        self.make_btn = ctk.CTkButton(self.root, text=t("create_video_button"), command=self.make_timelapse, font=("Helvetica", 13, "bold"), text_color="black", corner_radius=8, width=200)
        self.make_btn.pack(pady=20)

        # Progress bar + status label (ẩn mặc định)
        self.progress_bar = ctk.CTkProgressBar(self.root, width=400)
        self.progress_bar.set(0)

        self.status_label = ctk.CTkLabel(self.root, text="", font=("Helvetica", 11), text_color="#555")

        # Buy Me a Coffee button (ẩn mặc định, hiện cùng progress bar)
        self.bmc_btn = None
        bmc_path = get_resource_path("buymeacoffee.png")
        if os.path.exists(bmc_path):
            bmc_img = Image.open(bmc_path)
            self.bmc_image = ctk.CTkImage(bmc_img, size=(180, 50))
            self.bmc_btn = ctk.CTkButton(
                self.root,
                image=self.bmc_image,
                text="",
                fg_color="transparent",
                hover_color=("gray90", "gray20"),
                command=lambda: webbrowser.open("https://buymeacoffee.com/chungtran4078"),
                width=180,
                height=50,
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

        # Thu thập và validate ảnh
        image_paths = collect_images(self.folder_path)
        if not image_paths:
            messagebox.showwarning(
                t("warning_no_images_title"),
                t("warning_no_images"),
                parent=self.root
            )
            return

        ffmpeg_path = get_ffmpeg_path()
        if not os.path.exists(ffmpeg_path):
            messagebox.showerror(t("error_title"), t("error_ffmpeg_not_found", path=ffmpeg_path), parent=self.root)
            return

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
                    "-vf", "scale=1080:1920",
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
        subprocess.Popen(["open", self.folder_path])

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

