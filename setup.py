from setuptools import setup

APP = ['main.py']
DATA_FILES = []
OPTIONS = {
    'argv_emulation': False,
    'packages': ['tkinter', 'customtkinter', 'PIL'],
    'resources': ['src/resources/icon.png', 'src/resources/buymeacoffee.png'],
    'iconfile': 'src/resources/icon.icns',
    'plist': {
        'CFBundleName': 'Maker Lapse',
        'CFBundleDisplayName': 'Maker Lapse',
        'CFBundleVersion': '1.0.0',
        'CFBundleShortVersionString': '1.0.0',
        'NSHumanReadableCopyright': '© chungtran4078',
    },
}

setup(
    app=APP,
    name='Maker Lapse',
    options={'py2app': OPTIONS},
    setup_requires=['py2app'],
)
