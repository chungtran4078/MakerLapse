.PHONY: run install test build dmg icons clear-cache

run:
	uv run python main.py

install:
	uv sync

test:
	uv run python tests/download.py
	uv run python tests/smoke.py build/screens

build:
	rm -rf build dist
	uv run pyinstaller --noconfirm MakerLapse.spec

icons:
	uv run --with pillow tools/make_icons.py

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