"""
FFmpeg Manager - Auto-download and cache ffmpeg binary.
Supports macOS, Windows, Linux (x64, arm64).
"""
import hashlib
import os
import sys
import platform
import stat
import zipfile
import time
import urllib.error
import urllib.request
import shutil
import tempfile
import ssl

import certifi

from .logger import get_logger

logger = get_logger(__name__)

# Cache directory
FFMPEG_DIR = os.path.join(os.path.expanduser("~"), ".makerlapse", "bin")

# Download URLs per platform + architecture
DOWNLOAD_URLS = {
    # macOS and Linux (imageio-ffmpeg 0.8.2 on PyPI - a wheel is a zip with the binary inside)
    ("darwin", "x86_64"):  "https://files.pythonhosted.org/packages/9a/ba/3fec33193ac1ac28eb1a096d753955fa1db6cb09affc9eb935f3f6abbb2f/imageio_ffmpeg-0.8.2-py3-none-macosx_10_13_x86_64.whl",
    ("darwin", "arm64"):   "https://files.pythonhosted.org/packages/dc/4d/6dd3d55215c69761ffcdd5042ac761cc8b70f2777f363e0e7850336523d0/imageio_ffmpeg-0.8.2-py3-none-macosx_12_0_arm64.whl",
    ("linux", "x86_64"):   "https://files.pythonhosted.org/packages/5d/14/3b70aad546d18016d41ab45f41046ea0ab857a9b353fdf12f3f07a7a6f15/imageio_ffmpeg-0.8.2-py3-none-manylinux_2_28_x86_64.whl",
    ("linux", "aarch64"):  "https://files.pythonhosted.org/packages/1f/bb/215ed2738b3bc7ecfd2021d6017fcecfdd596615ff2ee4316e04ddd34868/imageio_ffmpeg-0.8.2-py3-none-manylinux_2_28_aarch64.whl",

    # Windows (BtbN GitHub releases)
    ("win32", "amd64"):    "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-win64-gpl.zip",
}

# Expected SHA-256 of downloads that never change. The Windows URL always
# points to the latest build, so it cannot be pinned.
SHA256 = {
    ("darwin", "x86_64"):  "f9cbd6416cf0238f0e94167d91b3326b22d4588eeae1fd788c2e7cac9fc0c7c5",
    ("darwin", "arm64"):   "113f7c0b6ea4bbc67005ddb0d8b63ed27a35b01c13c79ea9c459442f627aa4f3",
    ("linux", "x86_64"):   "4749aa8d7c46c0c194373e97d0dba0b8cee66cd1c4fcea84a91ac37d46f79dc1",
    ("linux", "aarch64"):  "adc2265a001ea60b92b11898c01e47a4d1f3ff8443d7d5992c8e907dbfe8da92",
}

# A dropped connection is retried after these waits, in seconds
RETRY_DELAYS = (2, 5)
TIMEOUT = 30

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
    # When app is frozen (PyInstaller), check resource bundle first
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
        archive_path = os.path.join(tmp_dir, "ffmpeg.zip")

        # Download with progress callback
        _download_file(url, archive_path, progress_callback)
        _verify_checksum(archive_path, SHA256.get(get_platform_key()))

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
    """Download file from URL with progress callback, retrying if the network drops."""
    for delay in (*RETRY_DELAYS, None):
        try:
            return _download_once(url, dest_path, progress_callback)
        except urllib.error.HTTPError as e:
            if e.code < 500 or delay is None:
                raise
            error = e
        except OSError as e:  # Includes URLError, timeouts and reset connections
            if delay is None or isinstance(getattr(e, "reason", None), ssl.SSLCertVerificationError):
                raise
            error = e
        logger.warning("Download interrupted (%s), trying again in %s s", error, delay)
        time.sleep(delay)


def _download_once(url, dest_path, progress_callback):
    req = urllib.request.Request(url, headers={"User-Agent": "MakerLapse/1.0"})

    # Packaged apps often cannot find the system certificates, so add certifi's
    context = ssl.create_default_context()
    context.load_verify_locations(certifi.where())
    downloaded = 0
    block_size = 64 * 1024  # 64KB

    with urllib.request.urlopen(req, context=context, timeout=TIMEOUT) as response, open(dest_path, "wb") as f:
        total_size = int(response.headers.get("Content-Length", 0))
        while True:
            chunk = response.read(block_size)
            if not chunk:
                break
            f.write(chunk)
            downloaded += len(chunk)
            if progress_callback:
                progress_callback(downloaded, total_size)

    if downloaded < total_size:
        raise ConnectionError(f"received {downloaded} of {total_size} bytes")


def _verify_checksum(path, expected):
    """Raise if the file does not match its expected SHA-256."""
    if expected is None:
        return
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(chunk)
    if digest.hexdigest() != expected:
        raise RuntimeError("Downloaded file does not match its checksum")


def _extract_ffmpeg(archive_path, extract_dir):
    """
    Extract ffmpeg binary from archive.
    Returns path to the extracted ffmpeg binary.
    """
    ffmpeg_name = get_ffmpeg_filename()

    with zipfile.ZipFile(archive_path) as zf:
        for name in zf.namelist():
            basename = os.path.basename(name)
            # PyPI wheels name the binary like "ffmpeg-linux-x86_64-v9.0.2"
            if basename == ffmpeg_name or basename.startswith(("ffmpeg-macos-", "ffmpeg-linux-")):
                return zf.extract(name, extract_dir)

    raise RuntimeError(f"Could not find {ffmpeg_name} in downloaded archive")
