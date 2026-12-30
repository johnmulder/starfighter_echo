"""Build on the target desktop OS and smoke-test a freshly unpacked copy."""

import json
import os
import platform
import re
import shutil
import subprocess
import sys
from argparse import ArgumentParser
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit
from zipfile import ZipFile

from echo.version import VERSION

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"
GAME = "Starfighter Echo"
GUIDE = "START HERE.txt"
SYSTEM = {"darwin": "macOS", "linux": "Linux", "win32": "Windows"}[sys.platform]


def build_environment(sign: bool) -> dict[str, str]:
    """Keep a routine build local, even on a configured release machine."""
    env = dict(os.environ, PYINSTALLER_CONFIG_DIR=str(ROOT / "build/pyinstaller"))
    if sys.platform == "darwin":
        env["PYINSTALLER_STRICT_BUNDLE_CODESIGN_ERROR"] = "1"
    if not sign:
        env.pop("ECHO_MAC_IDENTITY", None)
    elif sys.platform == "darwin":
        identity = env.get("ECHO_MAC_IDENTITY", "").strip()
        if not identity.startswith("Developer ID Application: "):
            raise ValueError("Set ECHO_MAC_IDENTITY to the Developer ID Application name")
        env["ECHO_MAC_IDENTITY"] = identity
        if not env.get("ECHO_NOTARY_PROFILE", "").strip():
            raise ValueError("Set ECHO_NOTARY_PROFILE to a notarytool keychain profile")
    elif sys.platform == "win32":
        if not re.fullmatch("[a-fA-F0-9]{40}", env.get("ECHO_WINDOWS_CERT", "")):
            raise ValueError("Set ECHO_WINDOWS_CERT to the signing certificate thumbprint")
        message = "Set ECHO_TIMESTAMP_URL to an HTTPS timestamp server"
        try:
            url = urlsplit(env.get("ECHO_TIMESTAMP_URL", ""))
            port = url.port  # urlsplit alone accepts nonnumeric and out-of-range ports.
        except ValueError:
            raise ValueError(message) from None
        if (
            url.scheme != "https"
            or not url.hostname
            or url.username is not None
            or port == 0
            or url.netloc.endswith(":")
        ):
            raise ValueError(message)
    else:
        raise ValueError("--sign requires macOS or Windows")
    return env


def zip_app(folder: Path, archive: Path) -> None:
    subprocess.run(
        ["ditto", "-c", "-k", "--sequesterRsrc", "--keepParent", folder, archive], check=True
    )


def sign_game(folder: Path, staging: Path) -> None:
    """Use installed credentials only. Never ship a failed or pending submission."""
    if sys.platform == "darwin":
        # PyInstaller signs nested binaries and the app with the configured identity.
        subprocess.run(["codesign", "--verify", "--deep", "--strict", folder], check=True)
        upload = staging / "submission.zip"
        zip_app(folder, upload)
        result = subprocess.run(
            [
                "xcrun",
                "notarytool",
                "submit",
                upload,
                "--keychain-profile",
                os.environ["ECHO_NOTARY_PROFILE"],
                "--wait",
                "--output-format",
                "json",
            ],
            capture_output=True,
            check=True,
        )
        submission = json.loads(result.stdout)
        if submission.get("status") != "Accepted":
            raise RuntimeError(f"Notarization failed. Check submission {submission.get('id')}")
        subprocess.run(["xcrun", "stapler", "staple", folder], check=True)
    elif sys.platform == "win32":
        subprocess.run(
            [
                "signtool",
                "sign",
                "/sha1",
                os.environ["ECHO_WINDOWS_CERT"],
                "/fd",
                "SHA256",
                "/tr",
                os.environ["ECHO_TIMESTAMP_URL"],
                "/td",
                "SHA256",
                folder / (GAME + ".exe"),
            ],
            check=True,
        )


def verify_publisher(folder: Path) -> None:
    if sys.platform == "darwin":
        subprocess.run(["xcrun", "stapler", "validate", folder], check=True)
        subprocess.run(["spctl", "--assess", "--type", "execute", folder], check=True)
    elif sys.platform == "win32":
        subprocess.run(["signtool", "verify", "/pa", "/tw", folder / (GAME + ".exe")], check=True)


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


def launch_guide(sign: bool) -> str:
    """Keep the first launch instructions local to the downloaded platform."""
    if sys.platform == "darwin":
        launch = "Unzip the download and open Starfighter Echo.app in Finder."
        signature = (
            "The app is Developer ID signed and notarized."
            if sign
            else "The app has an ad hoc signature and is not notarized."
        )
        saves = "~/Library/Application Support/Starfighter Echo/"
    elif sys.platform == "win32":
        launch = (
            "Choose Extract All on the ZIP. Open Starfighter Echo.exe in the\n"
            "extracted folder. Keep _internal beside it."
        )
        signature = (
            "The publisher signed and timestamped the launcher."
            if sign
            else "The launcher is unsigned."
        )
        saves = r"%LOCALAPPDATA%\Starfighter Echo"
    else:
        launch = (
            'Extract the tar.gz. In the extracted folder, run ./"Starfighter Echo"\n'
            "in a terminal. Keep _internal beside the executable."
        )
        signature = "The Linux archive is unsigned."
        saves = "~/.local/share/starfighter-echo/ or $XDG_DATA_HOME/starfighter-echo/"
    return f"""{GAME}   /   {VERSION}

{launch}
{signature}
If launch is blocked, stop and leave security settings in place.

Play offline with the keyboard. Use the arrows to move, Z to select
and Esc to go back. Open Settings for Remap controls and Flight assists.
For a hosted playtest, follow the handout before starting a flight.

Before upgrading, close the game and back up your pilot folder.
{saves}
"""


def archive_and_extract(folder: Path, staging: Path, target: Path, *, sign: bool = False) -> Path:
    """Preserve Mac bundle metadata and Linux permissions and shared library links."""
    arch = platform.machine().lower()
    name = staging / f"Starfighter-Echo-{VERSION}-{SYSTEM}-{arch}"
    guide = launch_guide(sign).encode("utf-8")
    if sys.platform == "darwin":
        archive = staging / (name.name + ".zip")
        zip_app(folder, archive)
        # Add the guide beside the bundle without touching signed files.
        with ZipFile(archive, "a") as bundle:
            bundle.writestr(GUIDE, guide)
        subprocess.run(["ditto", "-x", "-k", archive, target], check=True)
        extracted = target / GUIDE
    else:
        (folder / GUIDE).write_bytes(guide)
        if sys.platform == "win32":
            archive = Path(shutil.make_archive(str(name), "zip", folder.parent, folder.name))
            shutil.unpack_archive(archive, target)
        else:
            archive = Path(shutil.make_archive(str(name), "gztar", folder.parent, folder.name))
            shutil.unpack_archive(archive, target, filter="data")
        extracted = target / folder.name / GUIDE
    if not extracted.is_file() or extracted.read_bytes() != guide:
        raise RuntimeError(f"Missing or incorrect {GUIDE}")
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
    parser = ArgumentParser(allow_abbrev=False)
    parser.add_argument(
        "--sign",
        action="store_true",
        help="Use publisher credentials and submit the app to Apple or timestamp on Windows.",
    )
    sign = parser.parse_args().sign
    env = build_environment(sign)
    dist = DIST / "signed" if sign else DIST
    dist.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            sys.executable,
            "-m",
            "PyInstaller",
            "--noconfirm",
            "--log-level",
            "WARN",
            "--distpath",
            dist,
            "starfighter.spec",
        ],
        cwd=ROOT,
        env=env,
        check=True,
    )
    folder = dist / (GAME + ".app" if sys.platform == "darwin" else GAME)
    # Publish only after testing the actual archive, away from the source assets.
    with TemporaryDirectory(dir=dist) as stage, TemporaryDirectory() as unpacked:
        if sign:
            sign_game(folder, Path(stage))
        target = Path(unpacked) / "Mara & Kit – 朝"
        archive = archive_and_extract(folder, Path(stage), target, sign=sign)
        if sign:
            verify_publisher(target / folder.name)
        verify_game(target / folder.name)
        result = archive.replace(dist / archive.name)
    print(f"Verified {result}")


if __name__ == "__main__":
    main()
