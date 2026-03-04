import customtkinter as ctk
from tkinter import filedialog, messagebox
import subprocess
import os
import sys
import re
import tempfile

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

def get_ffmpeg_path():
    if getattr(sys, 'frozen', False):
        base_path = os.path.abspath(os.path.dirname(sys.argv[0]))
        return os.path.join(base_path, "ffmpeg")
    else:
        return os.path.abspath("src/resources/ffmpeg")

class MakerLapseApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Maker Lapse")
        self.root.resizable(False, False)
        self.root.configure(bg="#f2f4f8")

        # Căn giữa cửa sổ trên màn hình
        w, h = 500, 350
        x = (self.root.winfo_screenwidth() - w) // 2
        y = (self.root.winfo_screenheight() - h) // 2
        self.root.geometry(f"{w}x{h}+{x}+{y}")

        self.folder_path = None

        self.create_widgets()

    def create_widgets(self):
        title = ctk.CTkLabel(self.root, text="🎬 Maker Lapse", font=("Helvetica", 20, "bold"), text_color="#333")
        title.pack(pady=(20, 10))

        desc = ctk.CTkLabel(self.root, text="Chọn thư mục chứa ảnh (PNG, JPG, JPEG)", font=("Helvetica", 12), text_color="#555")
        desc.pack(pady=5)

        btn_browse = ctk.CTkButton(self.root, text="📁 Chọn thư mục", command=self.browse_folder, font=("Helvetica", 11), text_color="black", corner_radius=8, width=200)
        btn_browse.pack(pady=5)

        self.folder_label = ctk.CTkLabel(self.root, text="", font=("Helvetica", 11), text_color="#007AFF", wraplength=450)
        self.folder_label.pack(pady=(0, 5))

        fps_frame = ctk.CTkFrame(self.root, fg_color="transparent")
        fps_frame.pack(pady=(15, 5), expand=False)

        self.fps_var = ctk.IntVar(value=30)

        fps_label = ctk.CTkLabel(fps_frame, text="FPS:", font=("Helvetica", 12), text_color="#333")
        fps_label.pack(side="left", padx=(0, 10))

        fps_24 = ctk.CTkRadioButton(fps_frame, text="24", variable=self.fps_var, value=24, font=("Helvetica", 12), width=60)
        fps_24.pack(side="left", padx=(0, 10))

        fps_30 = ctk.CTkRadioButton(fps_frame, text="30", variable=self.fps_var, value=30, font=("Helvetica", 12), width=60)
        fps_30.pack(side="left")

        make_btn = ctk.CTkButton(self.root, text="Tạo Video", command=self.make_timelapse, font=("Helvetica", 13, "bold"), text_color="black", corner_radius=8, width=200)
        make_btn.pack(pady=20)

    def browse_folder(self):
        folder_selected = filedialog.askdirectory()
        if folder_selected:
            self.folder_path = folder_selected
            self.folder_label.configure(text=f"Thư mục: {self.folder_path}")

    def make_timelapse(self):
        if not self.folder_path:
            messagebox.showwarning("Cảnh báo", "Vui lòng chọn thư mục ảnh trước.")
            return

        fps = self.fps_var.get()

        # Thu thập và validate ảnh
        image_paths = collect_images(self.folder_path)
        if not image_paths:
            messagebox.showwarning(
                "Không tìm thấy ảnh",
                "Thư mục không chứa ảnh PNG hoặc JPG nào."
            )
            return

        ffmpeg_path = get_ffmpeg_path()
        output_file = os.path.join(self.folder_path, "timelapse.mp4")

        if not os.path.exists(ffmpeg_path):
            messagebox.showerror("Error", f"Không tìm thấy ffmpeg tại {ffmpeg_path}")
            return

        # Tạo file list cho concat demuxer
        filelist_path = create_file_list(image_paths, fps)

        try:
            subprocess.run([
                ffmpeg_path,
                "-y",
                "-f", "concat",
                "-safe", "0",
                "-i", filelist_path,
                "-vf", "scale=1080:1920",
                "-c:v", "libx264",
                "-pix_fmt", "yuv420p",
                output_file
            ], check=True)
            messagebox.showinfo(
                "Thành công",
                f"Đã tạo video từ {len(image_paths)} ảnh tại:\n{output_file}"
            )
            subprocess.run(["open", self.folder_path])
        except subprocess.CalledProcessError:
            messagebox.showerror("Lỗi", "Tạo video thất bại")
        finally:
            # Dọn file tạm
            if os.path.exists(filelist_path):
                os.remove(filelist_path)

def run():
    root = ctk.CTk()
    app = MakerLapseApp(root)
    root.mainloop()

if __name__ == "__main__":
    run()
