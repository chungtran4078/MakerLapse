# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller spec file for MakerLapse.
Supports macOS, Windows, and Linux.

Usage:
    pyinstaller MakerLapse.spec
"""
import sys
import os

# Read version from src/version.py
_version_info = {}
exec(open('src/version.py').read(), _version_info)
APP_VERSION = _version_info['__version__']

block_cipher = None

# Detect platform
is_mac = sys.platform == 'darwin'
is_win = sys.platform == 'win32'

# Icon per platform
if is_mac:
    icon_file = 'src/resources/icon.icns'
elif is_win:
    icon_file = 'src/resources/icon.ico'
else:
    icon_file = None

# Resources to bundle
datas = [
    ('src/resources/icon.png', 'resources'),
    ('src/resources/icon_64.png', 'resources'),
    ('src/resources/icon_80.png', 'resources'),
    ('src/resources/buymeacoffee.png', 'resources'),
    # ('src/resources/logo.png', 'resources'),
]

# Add icon files if available
if os.path.exists('src/resources/icon.icns'):
    datas.append(('src/resources/icon.icns', 'resources'))
if os.path.exists('src/resources/icon.ico'):
    datas.append(('src/resources/icon.ico', 'resources'))

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=datas,
    hiddenimports=['customtkinter'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['PIL', 'Pillow', 'numpy', 'scipy', 'matplotlib', 'PyQt5', 'PyQt6', 'PySide6'],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='MakerLapse',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,   # GUI app, no terminal window
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=icon_file,
)

# macOS: create .app bundle
if is_mac:
    app = BUNDLE(
        exe,
        name='MakerLapse.app',
        icon='src/resources/icon.icns',
        bundle_identifier='com.chungtran4078.makerlapse',
        info_plist={
            'CFBundleName': 'MakerLapse',
            'CFBundleDisplayName': 'MakerLapse',
            'CFBundleVersion': APP_VERSION,
            'CFBundleShortVersionString': APP_VERSION,
            'NSHumanReadableCopyright': '© chungtran4078',
            'NSHighResolutionCapable': True,
        },
    )
