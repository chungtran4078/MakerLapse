import customtkinter as ctk
from tkinter import filedialog, messagebox
import subprocess
import os
import sys

def get_ffmpeg_path():
    if getattr(sys, 'frozen', False):
        base_path = os.path.abspath(os.path.dirname(sys.argv[0]))
        return os.path.join(base_path, "ffmpeg")  # Đã sửa cho đúng vị trí
    else:
        return os.path.abspath("src/resources/ffmpeg")

class MakerLapseApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Maker Lapse")
        self.root.geometry("500x300")
        self.root.configure(bg="#f2f4f8")

        self.folder_path = None

        self.create_widgets()

    def create_widgets(self):
        title = ctk.CTkLabel(self.root, text="🎬 Maker Lapse", font=("Helvetica", 20, "bold"), text_color="#333")
        title.pack(pady=(20, 10))

        desc = ctk.CTkLabel(self.root, text="Chọn thư mục chứa ảnh photo*.png", font=("Helvetica", 12), text_color="#555")
        desc.pack(pady=5)

        btn_browse = ctk.CTkButton(self.root, text="📁 Chọn thư mục", command=self.browse_folder, font=("Helvetica", 11), text_color="black", corner_radius=8, width=200)
        btn_browse.pack(pady=5)

        self.fps_label = ctk.CTkLabel(self.root, text="FPS:", font=("Helvetica", 12), text_color="#333")
        self.fps_label.pack(pady=(15, 5))

        self.fps_entry = ctk.CTkEntry(self.root, font=("Helvetica", 12), justify="center")
        self.fps_entry.insert(0, "30")
        self.fps_entry.pack(pady=5, ipadx=20)

        make_btn = ctk.CTkButton(self.root, text="Make", command=self.make_timelapse, font=("Helvetica", 13, "bold"), text_color="black", corner_radius=8, width=200)
        make_btn.pack(pady=20)

    def browse_folder(self):
        folder_selected = filedialog.askdirectory()
        if folder_selected:
            self.folder_path = folder_selected
            messagebox.showinfo("Đã chọn", f"Đường dẫn:\n{self.folder_path}")

    def make_timelapse(self):
        if not self.folder_path:
            messagebox.showwarning("Cảnh báo", "Vui lòng chọn thư mục ảnh trước.")
            return

        try:
            fps = int(self.fps_entry.get())
        except ValueError:
            messagebox.showwarning("Lỗi", "FPS phải là một số nguyên.")
            return

        ffmpeg_path = get_ffmpeg_path()
        output_file = os.path.join(self.folder_path, "timelapse.mp4")

        if not os.path.exists(ffmpeg_path):
            messagebox.showerror("Error", f"Không tìm thấy ffmpeg tại {ffmpeg_path}")
            return

        try:
            subprocess.run([
                ffmpeg_path,
                "-y",  # Ghi đè file nếu đã tồn tại
                "-framerate", str(fps),
                "-pattern_type", "glob",
                "-i", os.path.join(self.folder_path, "photo*.png"),
                "-vf", "scale=1080:1920",
                "-c:v", "libx264",
                "-pix_fmt", "yuv420p",
                output_file
            ], check=True)
            messagebox.showinfo("Thành công", f"Đã tạo video tại:\n{output_file}")
            subprocess.run(["open", self.folder_path])
        except subprocess.CalledProcessError:
            messagebox.showerror("Lỗi", "Tạo video thất bại")

def run():
    root = ctk.CTk()
    app = MakerLapseApp(root)
    root.mainloop()

if __name__ == "__main__":
    run()
