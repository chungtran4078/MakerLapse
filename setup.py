from setuptools import setup

# Read version from src/version.py
_version_info = {}
exec(open('src/version.py').read(), _version_info)
APP_VERSION = _version_info['__version__']

APP = ['main.py']
DATA_FILES = []
OPTIONS = {
    'argv_emulation': False,
    'packages': ['tkinter', 'customtkinter'],
    'excludes': ['PIL', 'Pillow', 'numpy', 'scipy', 'matplotlib', 'PyQt5', 'PyQt6', 'PySide6'],
    'resources': [
        'src/resources/icon.png',
        'src/resources/icon_64.png',
        'src/resources/icon_80.png',
        'src/resources/buymeacoffee.png',
        # 'src/resources/logo.png',
    ],
    'iconfile': 'src/resources/icon.icns',
    'plist': {
        'CFBundleName': 'MakerLapse',
        'CFBundleDisplayName': 'MakerLapse',
        'CFBundleVersion': APP_VERSION,
        'CFBundleShortVersionString': APP_VERSION,
        'NSHumanReadableCopyright': '© chungtran4078',
    },
}

setup(
    app=APP,
    name='MakerLapse',
    data_files=DATA_FILES,
    options={'py2app': OPTIONS},
    install_requires=[],
)
