<p align="center">
  <img src="src/resources/logo.svg" width="112" alt="MakerLapse logo">
</p>

<h1 align="center">MakerLapse</h1>

<p align="center">
  Turn a folder of photos into a timelapse video.<br>
  Free, open source, and made for macOS, Windows and Linux.
</p>

<p align="center">
  <a href="../../releases/latest"><img src="https://img.shields.io/github/v/release/chungtran4078/MakerLapse?color=FFC53D&labelColor=17213A" alt="Latest release"></a>
  <a href="../../actions/workflows/release.yml"><img src="https://github.com/chungtran4078/MakerLapse/actions/workflows/release.yml/badge.svg?branch=main" alt="Build status"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-5AA9E6?labelColor=17213A" alt="MIT license"></a>
</p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="screenshots/screenshot-dark.png">
    <img src="screenshots/screenshot.png" width="800" alt="MakerLapse previewing 50 photos of a 3D print, with the film strip lit up to the current photo">
  </picture>
</p>

## Features

- **Preview before you export.** Play your photos at the real speed, or drag along the film strip to check any moment.
- **Drag and drop.** Drop a folder on the window. Photos are sorted by filename, and `img2` comes before `img10`.
- **24 or 30 FPS** in **HD**, **Full HD** or **2K**, always in the original aspect ratio.
- **Progress you can see.** The film strip lights up as your photos are encoded.
- **Six languages:** English, Tiếng Việt, 简体中文, 日本語, 한국어 and Русский.
- **Light and dark mode**, following your system.

<table>
  <tr>
    <td width="62%"><img src="screenshots/creating.png" alt="MakerLapse creating a video, 47 percent done"></td>
    <td width="38%"><img src="screenshots/output.gif" alt="The finished timelapse of a 3D print"></td>
  </tr>
  <tr>
    <td align="center"><em>Creating a video</em></td>
    <td align="center"><em>The result</em></td>
  </tr>
</table>

## Download

Get the latest version from [**Releases**](../../releases/latest):

| Platform | File |
|----------|------|
| macOS 12 or later, Apple silicon | `MakerLapse-macos-arm64.zip` |
| macOS 12 or later, Intel | `MakerLapse-macos-x64.zip` |
| Windows 10 or later | `MakerLapse-windows-x64.exe` |
| Linux x64 (Ubuntu 22.04 or later, or similar) | `MakerLapse-linux-x64.tar.gz` |
| Linux ARM64 (Ubuntu 22.04 or later, or similar) | `MakerLapse-linux-arm64.tar.gz` |

MakerLapse uses [ffmpeg](https://ffmpeg.org) to create videos and downloads it the first time you open the app, so you need an internet connection once.

### First launch

The builds are not signed with a developer certificate, so your system may warn you the first time.

- **macOS:** try to open the app once, then go to **System Settings → Privacy & Security** and click **Open Anyway**. On macOS 14 or earlier you can also right-click the app and choose **Open**. If it still does not open, run:

  ```bash
  xattr -rd com.apple.quarantine MakerLapse.app
  ```

- **Windows:** if SmartScreen appears, click **More info**, then **Run anyway**.
- **Linux:** unpack the archive and run the file inside:

  ```bash
  tar -xzf MakerLapse-linux-x64.tar.gz
  ./MakerLapse-linux-x64
  ```

## How to use

1. Drop a folder of PNG or JPG photos on the window, or click **Choose folder**.
2. Pick the frames per second and the quality.
3. Click **Create video**.

The video is saved as `timelapse.mp4` in the photo folder. An existing `timelapse.mp4` there is replaced.

| Shortcut | Action |
|----------|--------|
| <kbd>Ctrl</kbd>/<kbd>⌘</kbd> + <kbd>O</kbd> | Choose a folder |
| <kbd>Ctrl</kbd>/<kbd>⌘</kbd> + <kbd>Enter</kbd> | Create the video |
| <kbd>Space</kbd> | Play or pause the preview |
| <kbd>←</kbd> <kbd>→</kbd> | Previous or next photo |

## Languages

MakerLapse starts in your system language. Change it any time from the menu in the top right corner.

<p align="center">
  <img src="screenshots/languages.png" width="800" alt="MakerLapse in English, Vietnamese, Chinese, Japanese, Korean and Russian">
</p>

To add a language, copy the `en` block in [`src/i18n.py`](src/i18n.py), translate it, and add its name to `LANGUAGES`.

## Development

MakerLapse is written in Python with [PySide6](https://doc.qt.io/qtforpython-6/). You need [uv](https://docs.astral.sh/uv/).

```bash
make install   # install dependencies
make run       # run the app
make build     # build with PyInstaller into dist/ (clears build/ and dist/ first)
make dmg       # macOS: package the build as a .dmg
make test      # test downloads, then create a real video through the app
make icons     # regenerate every icon from src/logo.py
```

Every push builds and tests the app on Windows, macOS and Linux. To publish a release, set the new version in `src/version.py` and `pyproject.toml`, then push a matching tag such as `v0.2.0`.

## Support

If MakerLapse is useful to you, you can [**buy me a coffee**](https://chungtran4078.github.io/donate/), or use a Vietnamese bank transfer:

<img src="https://img.vietqr.io/image/mbbank-1122227879-qr_only.jpg?addInfo=buy%20chungtran%20a%20coffee" width="150" alt="VietQR code to buy chungtran4078 a coffee">

## License

[MIT](LICENSE). Made by [**chungtran4078**](https://github.com/chungtran4078).

PySide6 and Qt are used under the LGPLv3.
