"""Check extraction and the failure modes that must block an archive upload."""

import sys
import tomllib
from pathlib import Path

import pytest

from echo.version import VERSION
from package_game import ROOT, archive_and_extract, verify_assets


def test_release_version_matches_metadata() -> None:
    project = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]
    assert VERSION.replace("-beta.", "b") == project["version"]


def test_native_archive_round_trip(tmp_path: Path) -> None:
    folder = tmp_path / "Starfighter Echo"
    folder.mkdir()
    launcher = folder / "Game"
    launcher.write_bytes(b"launcher")
    launcher.chmod(0o755)
    if sys.platform == "linux":
        (folder / "link").symlink_to(launcher.name)
    target = tmp_path / "Fresh copy – 朝"
    archive = archive_and_extract(folder, tmp_path, target)
    extracted = target / folder.name
    assert archive.is_file()
    assert VERSION in archive.name
    verify_assets(folder, extracted)
    if sys.platform == "linux":
        assert archive.name.endswith(".tar.gz")
        assert (extracted / "link").readlink() == Path(launcher.name)
        assert (extracted / launcher.name).stat().st_mode & 0o100
    else:
        assert archive.suffix == ".zip"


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
