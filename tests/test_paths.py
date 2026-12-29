"""Exercise desktop save locations and the first launch of an upgraded game."""

from pathlib import Path
from unittest.mock import patch

import pytest

import run
from echo.campaign import Progress
from echo.paths import profile_directory

LEGACY = Path("Library/Application Support/Starfighter Echo")


@pytest.mark.parametrize(
    ("system", "folder"),
    [
        ("darwin", LEGACY),
        ("win32", Path("AppData/Local/Starfighter Echo")),
        ("linux", Path(".local/share/starfighter-echo")),
    ],
)
@pytest.mark.parametrize("value", ["", "relative/data"])
def test_normal_launch_uses_home_for_missing_or_relative_roots(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, system: str, folder: Path, value: str
) -> None:
    monkeypatch.setenv("LOCALAPPDATA", value)
    monkeypatch.setenv("XDG_DATA_HOME", value)
    with (
        patch.object(Path, "home", return_value=tmp_path),
        patch("sys.platform", system),
        patch.object(run, "main") as main,
    ):
        run.launch([])
        main.assert_called_once_with(tmp_path / folder)
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize(
    ("system", "variable", "name"),
    [("linux", "XDG_DATA_HOME", "starfighter-echo"), ("win32", "LOCALAPPDATA", "Starfighter Echo")],
)
def test_upgrade_copies_whole_profile_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, system: str, variable: str, name: str
) -> None:
    root = tmp_path / "Mara & Kit – 朝"
    monkeypatch.setenv(variable, str(root))
    legacy = tmp_path / LEGACY
    Progress(cleared=5, endings=["keep"]).save(legacy / "campaign.json")
    for file in ["settings.json", "trials/1.gz", "elite/2.gz", "playtests/1.json"]:
        (legacy / file).parent.mkdir(parents=True, exist_ok=True)
        (legacy / file).write_bytes(file.encode())

    with patch.object(Path, "home", return_value=tmp_path), patch("sys.platform", system):
        native = profile_directory()
        assert native == root / name
        for path in legacy.rglob("*"):
            if path.is_file():
                assert (native / path.relative_to(legacy)).read_bytes() == path.read_bytes()
        assert Progress.load(native / "campaign.json").endings == ["keep"]
        Progress(cleared=5, endings=["burn"]).save(native / "campaign.json")
        (native / "playtests/1.json").unlink()
        assert profile_directory() == native
        assert Progress.load(native / "campaign.json").endings == ["burn"]
        assert not (native / "playtests/1.json").exists()
        assert Progress.load(legacy / "campaign.json").endings == ["keep"]
        assert (legacy / "playtests/1.json").exists()


@pytest.mark.parametrize("failure", ["disk full", "missing file"])
def test_interrupted_copy_keeps_old_profile_and_retries(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, failure: str
) -> None:
    legacy = tmp_path / LEGACY
    root = tmp_path / "data"
    monkeypatch.setenv("XDG_DATA_HOME", str(root))
    Progress(cleared=2).save(legacy / "campaign.json")

    def interrupted(source: Path, target: Path) -> None:
        target.write_bytes(b"partial")
        raise OSError("disk full")

    with patch.object(Path, "home", return_value=tmp_path), patch("sys.platform", "linux"):
        with monkeypatch.context() as fault:
            if failure == "disk full":
                fault.setattr("echo.paths.copy2", interrupted)
            else:
                # Simulate an entry disappearing after the directory listing.
                fault.setattr(Path, "is_file", lambda self: False)
            assert profile_directory() == legacy
        assert not list(root.iterdir())
        assert Progress.load(legacy / "campaign.json").cleared == 2
        assert Progress.load(profile_directory() / "campaign.json").cleared == 2


def test_migration_does_not_recurse_into_its_own_destination(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    legacy = tmp_path / LEGACY
    legacy.mkdir(parents=True)
    monkeypatch.setenv("XDG_DATA_HOME", str(legacy / "data"))
    with patch.object(Path, "home", return_value=tmp_path), patch("sys.platform", "linux"):
        assert profile_directory() == legacy
    assert not list(legacy.iterdir())


def test_linked_profile_data_stays_in_place(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    legacy = tmp_path / LEGACY
    legacy.mkdir(parents=True)
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    try:
        (legacy / "elite").symlink_to(tmp_path, target_is_directory=True)
    except OSError:
        # Some Windows accounts can only create junctions.
        monkeypatch.setattr(Path, "is_junction", lambda self: self == legacy)
    with patch.object(Path, "home", return_value=tmp_path), patch("sys.platform", "linux"):
        assert profile_directory() == legacy
    assert not (tmp_path / "data/starfighter-echo").exists()


@pytest.mark.parametrize("other_launch", [False, True])
def test_rename_failure_preserves_existing_data(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, other_launch: bool
) -> None:
    legacy = tmp_path / LEGACY
    native = tmp_path / "data/starfighter-echo"
    monkeypatch.setenv("XDG_DATA_HOME", str(native.parent))
    Progress(cleared=3).save(legacy / "campaign.json")

    def blocked(source: Path, target: Path) -> None:
        if other_launch:
            Progress(cleared=4).save(target / "campaign.json")
        raise PermissionError

    with patch.object(Path, "home", return_value=tmp_path), patch("sys.platform", "linux"):
        monkeypatch.setattr(Path, "rename", blocked)
        assert profile_directory() == (native if other_launch else legacy)
    assert Progress.load(legacy / "campaign.json").cleared == 3
    if other_launch:
        assert Progress.load(native / "campaign.json").cleared == 4


def test_smoke_launch_is_temporary_and_never_migrates() -> None:
    with (
        patch.object(Path, "home", side_effect=AssertionError("read player profile")),
        patch.object(run, "main") as main,
    ):
        run.launch(["--smoke-test"])
        assert main.call_args.kwargs["smoke"] is True
        assert not main.call_args.args[0].exists()
