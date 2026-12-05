"""Teste pentru stratul de împachetare (M2): lista aplicațiilor, argumentele PyInstaller
și verificarea „executabilul pornește și rămâne deschis”."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

from build_tools.apps import APPS, ROOT, executable_path, pyinstaller_args
from build_tools.smoke import SmokeError, check_stays_open


def _value_after(args: list[str], flag: str) -> str:
    return args[args.index(flag) + 1]


def test_apps_are_the_four_with_existing_entries() -> None:
    assert [a.name for a in APPS] == [
        "CasaSigura-Casa",
        "CasaSigura-Usa",
        "CasaSigura-Tablou",
        "CasaSigura-Centrala",
    ]
    for app in APPS:
        assert (ROOT / app.entry).is_file(), app.entry


def test_windows_args_onefile_windowed() -> None:
    args = pyinstaller_args(APPS[1], "win32")
    assert {"--onefile", "--windowed", "--noconfirm"} <= set(args)
    assert _value_after(args, "--name") == "CasaSigura-Usa"
    assert _value_after(args, "--collect-data") == "customtkinter"
    assert args[-1] == str(ROOT / APPS[1].entry)


def test_macos_args_bundle_not_onefile() -> None:
    args = pyinstaller_args(APPS[0], "darwin")
    assert "--windowed" in args
    assert "--onefile" not in args


def test_unknown_platform_rejected() -> None:
    with pytest.raises(ValueError):
        pyinstaller_args(APPS[0], "linux")


def test_executable_path_per_platform() -> None:
    dist = Path("dist")
    assert executable_path(dist, APPS[0], "win32") == Path("dist/CasaSigura-Casa.exe")
    assert executable_path(dist, APPS[0], "darwin") == Path(
        "dist/CasaSigura-Casa.app/Contents/MacOS/CasaSigura-Casa"
    )


def test_smoke_passes_for_long_running_process() -> None:
    check_stays_open([sys.executable, "-c", "import time; time.sleep(30)"], seconds=1)


def test_smoke_fails_for_process_that_exits_cleanly() -> None:
    with pytest.raises(SmokeError):
        check_stays_open([sys.executable, "-c", "pass"], seconds=1)


def test_smoke_fails_for_crash_and_reports_output() -> None:
    with pytest.raises(SmokeError, match="boom"):
        check_stays_open([sys.executable, "-c", "raise SystemExit('boom')"], seconds=1)
