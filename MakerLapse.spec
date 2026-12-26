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
    ('src/resources/buymeacoffee.png', 'resources'),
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
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['tkinter', 'PIL', 'numpy', 'PySide6.QtNetwork', 'PySide6.QtQml', 'PySide6.QtQuick'],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

# Qt parts the app never uses: software OpenGL, PDF, QML, virtual keyboard, Qt's own translations
UNUSED_QT = ('opengl32sw', 'Qt6Pdf', 'QtPdf', 'Qt6Quick', 'QtQuick', 'Qt6Qml', 'QtQml', 'VirtualKeyboard',
             'virtualkeyboard', 'qpdf', 'PySide6/translations', 'PySide6/Qt/translations')


def is_used(entry):
    name = entry[0].replace('\\', '/')
    return not any(part in name for part in UNUSED_QT)


a.binaries = [entry for entry in a.binaries if is_used(entry)]
a.datas = [entry for entry in a.datas if is_used(entry)]

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    # macOS keeps files inside the .app, so it opens without unpacking first.
    # Windows and Linux ship as a single file.
    *([] if is_mac else [a.binaries, a.datas]),
    exclude_binaries=is_mac,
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
        COLLECT(exe, a.binaries, a.datas, name='MakerLapse'),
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
