"""Check extraction and the failure modes that must block an archive upload."""

import sys
import tomllib
from pathlib import Path
from subprocess import CalledProcessError
from unittest.mock import patch

import pytest

import package_game
from echo.version import VERSION
from package_game import ROOT, archive_and_extract, verify_assets


def test_release_version_matches_metadata() -> None:
    project = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]
    assert VERSION.replace("-beta.", "b") == project["version"]
    assert VERSION in (ROOT / "PLAYTESTER.txt").read_text(encoding="utf-8").splitlines()[0]


def test_native_archive_round_trip(tmp_path: Path) -> None:
    folder = tmp_path / "Starfighter Echo"
    folder.mkdir()
    launcher = folder / "Game"
    launcher.write_bytes(b"launcher")
    launcher.chmod(0o755)
    if sys.platform != "win32":
        (folder / "link").symlink_to(launcher.name)
    target = tmp_path / "Fresh copy – 朝"
    archive = archive_and_extract(folder, tmp_path, target)
    extracted = target / folder.name
    assert archive.is_file()
    assert VERSION in archive.name
    verify_assets(folder, extracted)
    guide = (target if sys.platform == "darwin" else extracted) / package_game.GUIDE
    assert guide.read_text(encoding="utf-8") == package_game.launch_guide(False)
    if sys.platform == "darwin":
        assert not (extracted / package_game.GUIDE).exists()
    if sys.platform != "win32":
        assert (extracted / "link").readlink() == Path(launcher.name)
        assert (extracted / launcher.name).stat().st_mode & 0o100
    if sys.platform == "linux":
        assert archive.name.endswith(".tar.gz")
    else:
        assert archive.suffix == ".zip"


@pytest.mark.parametrize(
    "platform, launcher, signature, publisher",
    [
        ("darwin", "Starfighter Echo.app", "ad hoc", "Developer ID signed and notarized"),
        ("win32", "Starfighter Echo.exe", "unsigned", "publisher signed and timestamped"),
        ("linux", './"Starfighter Echo"', "unsigned", ""),
    ],
)
def test_guide_matches_platform_and_signing(
    platform: str, launcher: str, signature: str, publisher: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(sys, "platform", platform)
    guide = package_game.launch_guide(False)
    assert VERSION in guide and launcher in guide and signature in guide
    assert "hosted playtest" in guide and "back up" in guide
    if publisher:
        signed = package_game.launch_guide(True)
        assert publisher in signed and signature not in signed and publisher not in guide


@pytest.mark.parametrize("replacement", [None, b"wrong build"])
def test_archive_rejects_missing_or_stale_guide(
    tmp_path: Path, replacement: bytes | None, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(sys, "platform", "win32")
    folder = tmp_path / package_game.GAME
    folder.mkdir()
    target = tmp_path / "unpacked"
    if replacement:
        (target / folder.name).mkdir(parents=True)
        (target / folder.name / package_game.GUIDE).write_bytes(replacement)
    with (
        patch("package_game.shutil.unpack_archive"),
        pytest.raises(RuntimeError, match="START HERE"),
    ):
        archive_and_extract(folder, tmp_path, target)


def test_reject_incomplete_stale_and_changed_assets(tmp_path: Path) -> None:
    source, bundled = tmp_path / "source", tmp_path / "copy"
    source.mkdir()
    bundled.mkdir()
    (source / "line.flac").write_bytes(b"first")
    with pytest.raises(RuntimeError, match="Missing assets.*line.flac"):
        verify_assets(source, bundled)
    (bundled / "line.flac").write_bytes(b"other")
    with pytest.raises(RuntimeError, match="Asset changed.*line.flac"):
        verify_assets(source, bundled)
    (bundled / "line.flac").write_bytes(b"first")
    (bundled / "stale").touch()
    with pytest.raises(RuntimeError, match="Extra assets.*stale"):
        verify_assets(source, bundled)


def test_signing_is_explicit_and_requires_credentials(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ECHO_MAC_IDENTITY", "-")
    monkeypatch.delenv("ECHO_NOTARY_PROFILE", raising=False)
    monkeypatch.setattr(sys, "platform", "darwin")
    assert "ECHO_MAC_IDENTITY" not in package_game.build_environment(False)
    with pytest.raises(ValueError, match="Developer ID"):
        package_game.build_environment(True)
    monkeypatch.setenv("ECHO_MAC_IDENTITY", "Developer ID Application:   ")
    with pytest.raises(ValueError, match="Developer ID"):
        package_game.build_environment(True)
    name = "Developer ID Application: Test"
    monkeypatch.setenv("ECHO_MAC_IDENTITY", name)
    with pytest.raises(ValueError, match="ECHO_NOTARY_PROFILE"):
        package_game.build_environment(True)
    monkeypatch.setenv("ECHO_NOTARY_PROFILE", "beta")
    environment = package_game.build_environment(True)
    assert environment["ECHO_MAC_IDENTITY"] == name
    assert environment["PYINSTALLER_STRICT_BUNDLE_CODESIGN_ERROR"] == "1"
    monkeypatch.setattr(sys, "platform", "linux")
    with pytest.raises(ValueError, match="requires macOS or Windows"):
        package_game.build_environment(True)


def test_notarize_before_stapling_and_validate_after_extract(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(sys, "platform", "darwin")
    monkeypatch.setenv("ECHO_NOTARY_PROFILE", "beta")
    folder = tmp_path / "Test.app"
    extracted = tmp_path / "unpacked/Test.app"
    with patch("package_game.subprocess.run") as run:
        run.return_value.stdout = b'{"status":"Invalid","id":"example"}'
        with pytest.raises(RuntimeError, match="example"):
            package_game.sign_game(folder, tmp_path)
        assert run.call_count == 3
        run.reset_mock()
        run.return_value.stdout = b'{"status":"Accepted"}'
        package_game.sign_game(folder, tmp_path)
        package_game.verify_publisher(extracted)
        verify, archive, submit, staple, check, assess = [c.args[0] for c in run.call_args_list]
        assert verify[0] == "codesign" and archive[0] == "ditto"
        assert archive[-1] == submit[3] and submit[4:7] == ["--keychain-profile", "beta", "--wait"]
        assert staple == ["xcrun", "stapler", "staple", folder]
        assert check == ["xcrun", "stapler", "validate", extracted]
        assert assess[0] == "spctl" and assess[-1] == extracted
        assert all(c.kwargs["check"] for c in run.call_args_list)


def test_windows_signature_and_timestamp_are_required(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.setenv("ECHO_WINDOWS_CERT", "bad")
    with pytest.raises(ValueError, match="thumbprint"):
        package_game.build_environment(True)
    monkeypatch.setenv("ECHO_WINDOWS_CERT", "f" * 40)
    for url in (
        "http://example.org",
        "https://user@example.org",
        "https://example.org:",
        "https://example.org:0",
        "https://example.org:65536",
        "https://example.org:no-port",
    ):
        monkeypatch.setenv("ECHO_TIMESTAMP_URL", url)
        with pytest.raises(ValueError, match="HTTPS"):
            package_game.build_environment(True)
    monkeypatch.setenv("ECHO_TIMESTAMP_URL", "https://example.org:8443")
    package_game.build_environment(True)
    monkeypatch.setenv("ECHO_TIMESTAMP_URL", "https://example.org")
    package_game.build_environment(True)
    with patch("package_game.subprocess.run") as run:
        package_game.sign_game(tmp_path, tmp_path)
        package_game.verify_publisher(tmp_path)
        sign, check = [c.args[0] for c in run.call_args_list]
        assert sign[:4] == ["signtool", "sign", "/sha1", "f" * 40]
        assert sign[4:-1] == ["/fd", "SHA256", "/tr", "https://example.org", "/td", "SHA256"]
        assert check == ["signtool", "verify", "/pa", "/tw", tmp_path / "Starfighter Echo.exe"]
        assert all(c.kwargs["check"] for c in run.call_args_list)


def test_failed_signing_blocks_archive(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(package_game, "DIST", tmp_path)
    monkeypatch.setattr(sys, "argv", ["package_game.py", "--sign"])
    with (
        patch("package_game.build_environment", return_value={}),
        patch("package_game.subprocess.run") as build,
        patch("package_game.sign_game", side_effect=CalledProcessError(1, "sign")),
        patch("package_game.archive_and_extract") as archive,
        pytest.raises(CalledProcessError),
    ):
        package_game.main()
    archive.assert_not_called()
    command = build.call_args.args[0]
    assert command[command.index("--distpath") + 1] == tmp_path / "signed"
