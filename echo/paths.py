"""Locate the player's saves and carry older profiles to the native data folder."""

import os
import sys
from pathlib import Path
from shutil import copy2
from tempfile import TemporaryDirectory


def _data_home(variable: str, fallback: Path) -> Path:
    root = Path(os.environ.get(variable, ""))
    return root if root.is_absolute() else fallback


def _copy_profile(source: Path, target: Path) -> None:
    """Leave linked profiles in place to keep every save accessible."""
    if source.is_symlink() or source.is_junction():
        raise OSError("Linked profile entry")
    if source.is_dir():
        target.mkdir(mode=0o700)
        for child in source.iterdir():
            _copy_profile(child, target / child.name)
    elif source.is_file():
        copy2(source, target)
    else:
        raise OSError("Unsupported profile entry")


def profile_directory() -> Path:
    """Prefer native saves, keeping the original profile usable if copying fails."""
    home = Path.home()
    legacy = home / "Library" / "Application Support" / "Starfighter Echo"
    if sys.platform == "darwin":
        return legacy
    if sys.platform == "win32":
        native = _data_home("LOCALAPPDATA", home / "AppData" / "Local") / "Starfighter Echo"
    else:
        native = _data_home("XDG_DATA_HOME", home / ".local" / "share") / "starfighter-echo"

    try:
        if native.is_dir() or not legacy.is_dir():
            return native
        if native.resolve().is_relative_to(legacy.resolve()):
            return legacy
        native.parent.mkdir(parents=True, exist_ok=True)
        # Stage on the same volume. A failed copy must never win on the next launch.
        with TemporaryDirectory(dir=native.parent) as folder:
            staged = Path(folder) / native.name
            _copy_profile(legacy, staged)
            try:
                staged.rename(native)
            except OSError:
                # A concurrent launch may already have installed a complete profile.
                if not native.is_dir():
                    return legacy
    except OSError:
        return legacy
    return native
