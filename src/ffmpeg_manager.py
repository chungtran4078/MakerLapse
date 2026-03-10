"""
FFmpeg Manager - Auto-download and cache ffmpeg binary.
Supports macOS, Windows, Linux (x64, arm64).
"""
import os
import sys
import platform
import stat
import zipfile
import tarfile
import urllib.request
import urllib.error
import shutil
import tempfile
import ssl
from .logger import get_logger

logger = get_logger(__name__)

# Cache directory
FFMPEG_DIR = os.path.join(os.path.expanduser("~"), ".makerlapse", "bin")

# Download URLs per platform + architecture
DOWNLOAD_URLS = {
    # macOS (evermeet.cx - universal binary, supports both Intel and Apple Silicon)
    ("darwin", "x86_64"):  "https://evermeet.cx/ffmpeg/getrelease/zip",
    ("darwin", "arm64"):   "https://evermeet.cx/ffmpeg/getrelease/zip",

    # Windows (BtbN GitHub releases)
    ("win32", "amd64"):    "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-win64-gpl.zip",

    # Linux (johnvansickle.com static builds)
    ("linux", "x86_64"):   "https://johnvansickle.com/ffmpeg/releases/ffmpeg-release-amd64-static.tar.xz",
    ("linux", "aarch64"):  "https://johnvansickle.com/ffmpeg/releases/ffmpeg-release-arm64-static.tar.xz",
}

# Aliases for different machine names
MACHINE_ALIASES = {
    "x86_64": "x86_64",
    "AMD64": "amd64",
    "aarch64": "aarch64",
    "arm64": "arm64",
}


def get_ffmpeg_dir():
    """Directory containing the ffmpeg binary."""
    return FFMPEG_DIR


def get_ffmpeg_filename():
    """FFmpeg filename for the current OS."""
    if sys.platform == "win32":
        return "ffmpeg.exe"
    return "ffmpeg"


def get_ffmpeg_path():
    """Full path to the ffmpeg binary."""
    # When app is frozen (py2app/PyInstaller), check resource bundle first
    if getattr(sys, 'frozen', False):
        base_path = os.path.abspath(os.path.dirname(sys.argv[0]))
        bundled = os.path.join(base_path, get_ffmpeg_filename())
        if os.path.exists(bundled):
            return bundled

    return os.path.join(FFMPEG_DIR, get_ffmpeg_filename())


def is_ffmpeg_available():
    """Check if ffmpeg is available and executable."""
    path = get_ffmpeg_path()
    return os.path.exists(path) and os.access(path, os.X_OK)


def get_platform_key():
    """Detect OS + architecture, return key for DOWNLOAD_URLS."""
    plat = sys.platform  # darwin, win32, linux
    machine = platform.machine()  # x86_64, arm64, AMD64, aarch64

    # Normalize machine name
    normalized = MACHINE_ALIASES.get(machine, machine)

    key = (plat, normalized)
    if key in DOWNLOAD_URLS:
        return key

    return None


def get_download_url():
    """Get ffmpeg download URL for the current platform."""
    key = get_platform_key()
    if key is None:
        return None
    return DOWNLOAD_URLS[key]


def download_ffmpeg(progress_callback=None):
    """
    Download ffmpeg static build and save to cache.

    Args:
        progress_callback: function(downloaded_bytes, total_bytes) - called to update progress

    Returns:
        str: Path to the ffmpeg binary

    Raises:
        RuntimeError: If platform is not supported or download failed
    """
    url = get_download_url()
    if url is None:
        key = get_platform_key()
        raise RuntimeError(
            f"Platform not supported: {sys.platform} / {platform.machine()}"
        )

    # Create cache directory
    os.makedirs(FFMPEG_DIR, exist_ok=True)

    # Create temp directory for download
    tmp_dir = tempfile.mkdtemp(prefix="makerlapse_dl_")

    try:
        # Determine download filename
        if url.endswith(".tar.xz"):
            archive_name = "ffmpeg.tar.xz"
        else:
            archive_name = "ffmpeg.zip"

        archive_path = os.path.join(tmp_dir, archive_name)

        # Download with progress callback
        _download_file(url, archive_path, progress_callback)

        # Extract ffmpeg binary
        ffmpeg_binary = _extract_ffmpeg(archive_path, tmp_dir)

        # Copy to cache directory
        dest_path = get_ffmpeg_path()
        shutil.copy2(ffmpeg_binary, dest_path)

        # Chmod +x on Unix
        if sys.platform != "win32":
            st = os.stat(dest_path)
            os.chmod(dest_path, st.st_mode | stat.S_IEXEC | stat.S_IXGRP | stat.S_IXOTH)

        logger.info(f"FFmpeg downloaded and installed at {dest_path}")
        return dest_path
        
    except Exception as e:
        logger.exception("Error downloading or extracting FFmpeg")
        raise

    finally:
        # Clean up temp directory
        shutil.rmtree(tmp_dir, ignore_errors=True)


def _download_file(url, dest_path, progress_callback=None):
    """Download file from URL with progress callback."""
    req = urllib.request.Request(url, headers={"User-Agent": "MakerLapse/1.0"})
    
    try:
        response = urllib.request.urlopen(req)
    except urllib.error.URLError as e:
        if "CERTIFICATE_VERIFY_FAILED" in str(e.reason):
            logger.warning("Certificate verify failed, falling back to unverified context.")
            # Fallback to unverified context if certificates are missing
            ctx = ssl.create_default_context()
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE
            response = urllib.request.urlopen(req, context=ctx)
        else:
            raise
    total_size = int(response.headers.get("Content-Length", 0))
    downloaded = 0
    block_size = 64 * 1024  # 64KB

    with open(dest_path, "wb") as f:
        while True:
            chunk = response.read(block_size)
            if not chunk:
                break
            f.write(chunk)
            downloaded += len(chunk)
            if progress_callback:
                progress_callback(downloaded, total_size)


def _extract_ffmpeg(archive_path, extract_dir):
    """
    Extract ffmpeg binary from archive.
    Returns path to the extracted ffmpeg binary.
    """
    ffmpeg_name = get_ffmpeg_filename()

    if archive_path.endswith(".zip"):
        with zipfile.ZipFile(archive_path, 'r') as zf:
            # Find ffmpeg binary in archive
            for name in zf.namelist():
                basename = os.path.basename(name)
                if basename == ffmpeg_name:
                    # Extract specific file
                    zf.extract(name, extract_dir)
                    return os.path.join(extract_dir, name)

            # If not found in subfolder, extract all
            zf.extractall(extract_dir)
            # Search again
            for root, dirs, files in os.walk(extract_dir):
                if ffmpeg_name in files:
                    return os.path.join(root, ffmpeg_name)

    elif archive_path.endswith(".tar.xz"):
        with tarfile.open(archive_path, 'r:xz') as tf:
            for member in tf.getmembers():
                if os.path.basename(member.name) == ffmpeg_name:
                    tf.extract(member, extract_dir)
                    return os.path.join(extract_dir, member.name)

            # Extract all if not found
            tf.extractall(extract_dir)
            for root, dirs, files in os.walk(extract_dir):
                if ffmpeg_name in files:
                    return os.path.join(root, ffmpeg_name)

    raise RuntimeError(f"Could not find {ffmpeg_name} in downloaded archive")
