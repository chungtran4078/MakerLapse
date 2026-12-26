"""Finding photos and building the ffmpeg command."""
import os
import re
import subprocess
import sys
import tempfile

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
    # ffmpeg reads the list as UTF-8 on every platform.
    tmp = tempfile.NamedTemporaryFile(
        mode='w', suffix='.txt', delete=False, prefix='makerlapse_', encoding='utf-8'
    )

    def entry(path):
        return "file '{}'\n".format(path.replace("'", "'\\''"))

    for path in image_paths:
        tmp.write(entry(path))
        tmp.write(f"duration {duration}\n")
    # Append last frame entry so it displays for the correct duration
    if image_paths:
        tmp.write(entry(image_paths[-1]))
    tmp.close()
    return tmp.name


def popen_kwargs():
    """Platform-specific options for starting ffmpeg."""
    if sys.platform == "win32":
        return {"creationflags": subprocess.CREATE_NO_WINDOW}  # No console window
    if sys.platform == "linux" and getattr(sys, "frozen", False):
        # PyInstaller points this at the app's own libraries. ffmpeg needs the system's.
        env = dict(os.environ)
        original = env.pop("LD_LIBRARY_PATH_ORIG", None)
        env.pop("LD_LIBRARY_PATH", None)
        if original is not None:
            env["LD_LIBRARY_PATH"] = original
        return {"env": env}
    return {}


def sample(items, limit):
    """Pick at most `limit` items, evenly spread, keeping the first and last."""
    if len(items) <= limit:
        return list(items)
    return [items[round(i * (len(items) - 1) / (limit - 1))] for i in range(limit)]


def render_command(ffmpeg_path, filelist_path, min_dim, fps, output_file):
    """Build the command that creates the final video."""
    return [
        ffmpeg_path,
        "-y",
        "-f", "concat",
        "-safe", "0",
        "-i", filelist_path,
        # scale=-2 keeps the aspect ratio and a width the codec accepts
        "-vf", f"scale=-2:{min_dim}",
        # Without -r, ffmpeg falls back to 25 fps and drops photos
        "-r", str(fps),
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        output_file,
    ]
