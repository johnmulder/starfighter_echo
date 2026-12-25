BIN = .venv/bin
PY = $(BIN)/python
export PYGAME_HIDE_SUPPORT_PROMPT = 1
export PYINSTALLER_CONFIG_DIR = $(CURDIR)/build/pyinstaller

.PHONY: install-dev play check build
install-dev:
	uv sync --locked --group art

play:
	$(PY) run.py

check:
	$(BIN)/ruff check echo tests run.py tools
	$(BIN)/mypy echo tests tools run.py
	$(PY) -m pytest -q

build: check
	$(BIN)/pyinstaller --noconfirm --log-level WARN mac.spec
	codesign --verify --deep --strict "dist/Starfighter Echo.app"
	SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy "dist/Starfighter Echo.app/Contents/MacOS/Starfighter Echo" --smoke-test
