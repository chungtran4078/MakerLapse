import tkinter as tk
from tkinter import filedialog, messagebox
import subprocess
import os
import sys

def get_ffmpeg_path():
    if getattr(sys, 'frozen', False):
        # Khi đóng gói .app, ffmpeg nằm trong Resources/
        base_path = os.path.abspath(os.path.dirname(sys.argv[0]))
        return os.path.join(base_path, "..", "Resources", "ffmpeg")
    else:
        # Khi chạy script bình thường
        return os.path.abspath("src/resources/ffmpeg")



def create_timelapse(image_dir):
    output_file = os.path.join(image_dir, "timelapse.mp4")
    ffmpeg_path = get_ffmpeg_path()

    if not os.path.exists(ffmpeg_path):
        messagebox.showerror("Error", f"Không tìm thấy ffmpeg tại {ffmpeg_path}")
        return

    # Kiểm tra xem file output có tồn tại không, nếu có thì xóa nó đi
    if os.path.exists(output_file):
        os.remove(output_file)

    try:
        subprocess.run([
            ffmpeg_path,
            "-framerate", "30",
            "-pattern_type", "glob",
            "-i", os.path.join(image_dir, "photo*.png"),
            "-vf", "scale=1080:1920",
            "-c:v", "libx264",
            "-pix_fmt", "yuv420p",
            output_file
        ], check=True)
        messagebox.showinfo("Thành công", f"Đã tạo video tại:\n{output_file}")
        subprocess.run(["open", image_dir])
    except subprocess.CalledProcessError:
        messagebox.showerror("Lỗi", "Tạo video thất bại")


def browse_and_run():
    folder_selected = filedialog.askdirectory()
    if folder_selected:
        create_timelapse(folder_selected)

def run():
    root = tk.Tk()
    root.title("Timelapse Generator")
    root.geometry("400x200")

    label = tk.Label(root, text="Chọn thư mục chứa ảnh photo*.png", font=("Arial", 14))
    label.pack(pady=20)

    btn = tk.Button(root, text="Chọn thư mục và tạo video", command=browse_and_run, font=("Arial", 12))
    btn.pack()

    root.mainloop()
