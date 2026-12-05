"""Cele 4 aplicații împachetate și argumentele PyInstaller pentru fiecare sistem."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

PLATFORMS = ("win32", "darwin")


@dataclass(frozen=True)
class PackagedApp:
    name: str
    entry: Path  # relativ la ROOT


APPS: tuple[PackagedApp, ...] = (
    PackagedApp("CasaSigura-Casa", Path("casa_sigura/publisher/__main__.py")),
    PackagedApp("CasaSigura-Usa", Path("casa_sigura/subscribers/usa/__main__.py")),
    PackagedApp("CasaSigura-Tablou", Path("casa_sigura/subscribers/tablou/__main__.py")),
    PackagedApp("CasaSigura-Centrala", Path("casa_sigura/subscribers/centrala/__main__.py")),
)


def _check_platform(platform: str) -> None:
    if platform not in PLATFORMS:
        raise ValueError(f"Platformă neacceptată: {platform!r} (doar {', '.join(PLATFORMS)})")


def pyinstaller_args(app: PackagedApp, platform: str) -> list[str]:
    """Windows: un singur .exe. macOS: un bundle .app (onefile + .app nu e recomandat)."""
    _check_platform(platform)
    args = [
        "--noconfirm",
        "--clean",
        "--windowed",
        "--name",
        app.name,
        # Temele CustomTkinter (JSON) nu sunt importuri Python: trebuie incluse explicit.
        "--collect-data",
        "customtkinter",
        "--paths",
        str(ROOT),
        "--distpath",
        str(ROOT / "dist"),
        "--workpath",
        str(ROOT / "build"),
        "--specpath",
        str(ROOT / "build"),
    ]
    if platform == "win32":
        args.append("--onefile")
    args.append(str(ROOT / app.entry))
    return args


def executable_path(dist: Path, app: PackagedApp, platform: str) -> Path:
    """Fișierul care se execută efectiv (pe macOS, binarul din interiorul .app)."""
    _check_platform(platform)
    if platform == "win32":
        return dist / f"{app.name}.exe"
    return dist / f"{app.name}.app" / "Contents" / "MacOS" / app.name
