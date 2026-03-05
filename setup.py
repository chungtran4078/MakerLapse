from setuptools import setup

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
    ],
    'iconfile': 'src/resources/icon.icns',
    'plist': {
        'CFBundleName': 'MakerLapse',
        'CFBundleDisplayName': 'MakerLapse',
        'CFBundleVersion': '1.0.0',
        'CFBundleShortVersionString': '1.0.0',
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
