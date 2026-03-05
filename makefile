.PHONY: run install build dmg

run:
	.venv/bin/python main.py

install:
	uv sync

build:
	rm -rf build dist
	.venv/bin/python setup.py py2app

dmg:
	rm -f dist/MakerLapse.dmg
	rm -rf dist/dmg
	mkdir -p dist/dmg
	cp -R "dist/MakerLapse.app" dist/dmg/
	ln -s /Applications dist/dmg/Applications
	hdiutil create -volname "MakerLapse" -srcfolder dist/dmg -ov -format UDZO dist/MakerLapse.dmg
	rm -rf dist/dmg
	@echo "✅ DMG created: dist/MakerLapse.dmg"

clear-cache:
	rm -rf ~/.makerlapse/bin && echo "Cache cleared"