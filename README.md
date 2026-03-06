# 🎬 MakerLapse

<p align="center">
  <img src="src/resources/icon.png" width="128" alt="MakerLapse Icon">
</p>

A free, cross-platform app to create timelapse videos from photos in just a few clicks.

---
<p align="center">
  <img src="screenshots/screenshot.png" width="70%" alt="MakerLapse Screenshot">
  <br/><span style="font-style: italic;">Screenshot</span>
</p>

## ✨ Features

- Supports **PNG, JPG, JPEG** images
- Auto-sorts images by filename (natural sort) — no naming pattern required
- Choose **24 or 30 FPS**, perfect for Reels, TikTok, YouTube Shorts
- Select quality: **HD**, **Full HD**, or **2K**
- Simple, lightweight, and easy-to-use interface
- **Real-time progress bar** during video creation
- No extra software needed

---
<p align="center">
  <img src="screenshots/output.gif" width="50%" alt="MakerLapse Output">
  <br/><span style="font-style: italic;">Output video</span>
</p>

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

> **macOS note:** On first launch, right-click the app → Open, then click "Open" in the dialog. If app still can't open, try to run `xattr -rd com.apple.quarantine MakerLapse.app`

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

---

## ☕ Support

If you find this app useful, consider buying me a coffee! 🙏

👉 [**Buy Me a Coffee**](https://buymeacoffee.com/chungtran4078)

or Vietnam bank:

<img src="https://img.vietqr.io/image/mbbank-1122227879-qr_only.jpg?addInfo=buy%20chungtran%20a%20coffee" width="150" alt="buy chungtran a coffee">

---

## 📝 License

[MIT](LICENSE) — Made with ❤️ by **chungtran4078**
