# 🎬 MakerLapse

<p align="center">
  <img src="src/resources/icon.png" width="128" alt="MakerLapse Icon">
</p>

A free, cross-platform app to create timelapse videos from photos in just a few clicks.

---

## ✨ Features

- Supports **PNG, JPG, JPEG** images
- Auto-sorts images by filename (natural sort) — no naming pattern required
- Choose **24 or 30 FPS**, perfect for Reels, TikTok, YouTube Shorts
- Select quality: **HD**, **Full HD**, or **2K**
- Simple, lightweight, and easy-to-use interface
- **Real-time progress bar** during video creation
- No extra software needed — ffmpeg is auto-downloaded on first use

---

## 🚀 How to Use

1. Open the app
2. Select the folder containing your photos
3. Pick FPS (24 or 30) and quality
4. Click **"Create Video"**
5. Done! `timelapse.mp4` will be created in your photo folder

---

## 📦 Download

Go to [**Releases**](../../releases) and download the latest version for your platform:

| Platform | File |
|----------|------|
| macOS    | `MakerLapse-macos.zip` |
| Windows  | `MakerLapse-windows.exe` |
| Linux    | `MakerLapse-linux` |

> **macOS note:** On first launch, right-click the app → Open, then click "Open" in the dialog.

---

## 🛠 Development

```bash
# Install dependencies
uv sync

# Run
make run

# Build (macOS, py2app)
make build

# Build (cross-platform, PyInstaller)
pyinstaller MakerLapse.spec
```

### Release

```bash
./release.sh          # bump patch (1.0.0 → 1.0.1)
./release.sh minor    # bump minor (1.0.0 → 1.1.0)
./release.sh major    # bump major (1.0.0 → 2.0.0)
```

This will bump the version, commit, tag, and push. GitHub Actions will automatically build and create a release.

---

## ☕ Support

If you find this app useful, consider buying me a coffee! 🙏

👉 [**Buy Me a Coffee**](https://buymeacoffee.com/chungtran4078)

---

## 📝 License

[MIT](LICENSE) — Made with ❤️ by **chungtran4078**
