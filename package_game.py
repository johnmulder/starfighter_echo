"""Build on the target desktop OS and smoke-test a freshly unpacked copy."""

import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from echo.version import VERSION

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"
GAME = "Starfighter Echo"
SYSTEM = {"darwin": "macOS", "linux": "Linux", "win32": "Windows"}[sys.platform]


def verify_assets(source: Path, bundled: Path) -> None:
    """Catch missing, stale and damaged files, including rarely played dialogue."""
    expected = {p.relative_to(source) for p in source.rglob("*") if p.is_file()}
    actual = {p.relative_to(bundled) for p in bundled.rglob("*") if p.is_file()}
    if expected != actual:
        raise RuntimeError(
            f"Missing assets: {expected - actual}. Extra assets: {actual - expected}"
        )
    for name in sorted(expected):
        if (source / name).read_bytes() != (bundled / name).read_bytes():
            raise RuntimeError(f"Asset changed during packaging: {name}")
    print(f"Verified {len(expected)} assets", flush=True)


def archive_and_extract(folder: Path, staging: Path, target: Path) -> Path:
    """Preserve Mac bundle metadata and Linux permissions and shared library links."""
    arch = platform.machine().lower()
    name = staging / f"Starfighter-Echo-{VERSION}-{SYSTEM}-{arch}"
    if sys.platform == "darwin":
        archive = staging / (name.name + ".zip")
        subprocess.run(
            ["ditto", "-c", "-k", "--sequesterRsrc", "--keepParent", folder, archive], check=True
        )
        subprocess.run(["ditto", "-x", "-k", archive, target], check=True)
    elif sys.platform == "win32":
        archive = Path(shutil.make_archive(str(name), "zip", folder.parent, folder.name))
        shutil.unpack_archive(archive, target)
    else:
        archive = Path(shutil.make_archive(str(name), "gztar", folder.parent, folder.name))
        shutil.unpack_archive(archive, target, filter="data")
    return archive


def verify_game(folder: Path) -> None:
    if sys.platform == "darwin":
        subprocess.run(["codesign", "--verify", "--deep", "--strict", folder], check=True)
        launcher = folder / "Contents" / "MacOS" / GAME
        resources = folder / "Contents" / "Resources"
    else:
        launcher = folder / (GAME + ".exe" if sys.platform == "win32" else GAME)
        resources = folder / "_internal"
    verify_assets(ROOT / "echo/assets", resources / "echo/assets")
    subprocess.run(
        [launcher, "--smoke-test"],
        cwd=folder.parent,
        env=dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy"),
        check=True,
        timeout=120,
    )


def main() -> None:
    subprocess.run(
        [
            sys.executable,
            "-m",
            "PyInstaller",
            "--noconfirm",
            "--log-level",
            "WARN",
            "starfighter.spec",
        ],
        cwd=ROOT,
        env=dict(os.environ, PYINSTALLER_CONFIG_DIR=str(ROOT / "build/pyinstaller")),
        check=True,
    )
    folder = DIST / (GAME + ".app" if sys.platform == "darwin" else GAME)
    # Publish only after testing the actual archive, away from the source assets.
    with TemporaryDirectory(dir=DIST) as stage, TemporaryDirectory() as unpacked:
        target = Path(unpacked) / "Mara & Kit – 朝"
        archive = archive_and_extract(folder, Path(stage), target)
        verify_game(target / folder.name)
        result = archive.replace(DIST / archive.name)
    print(f"Verified {result}")


if __name__ == "__main__":
    main()
