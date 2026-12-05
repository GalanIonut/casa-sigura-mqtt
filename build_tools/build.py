"""Construiește executabilele pentru sistemul curent și verifică fiecare la pornire.

Utilizare (din rădăcina repo-ului, cu `pip install -r requirements-build.txt`):
    python -m build_tools.build                 # toate cele 4
    python -m build_tools.build --only CasaSigura-Usa
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from build_tools.apps import APPS, ROOT, PackagedApp, executable_path, pyinstaller_args
from build_tools.smoke import SmokeError, check_stays_open


def build(app: PackagedApp) -> Path:
    import PyInstaller.__main__  # import târziu: PyInstaller e doar în requirements-build

    cwd = Path.cwd()
    os.chdir(ROOT)
    try:
        PyInstaller.__main__.run(pyinstaller_args(app, sys.platform))
    finally:
        os.chdir(cwd)
    return executable_path(ROOT / "dist", app, sys.platform)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", choices=[a.name for a in APPS], help="o singură aplicație")
    args = parser.parse_args(argv)
    selected = [a for a in APPS if args.only in (None, a.name)]
    built = [(app, build(app)) for app in selected]
    for app, exe in built:
        try:
            check_stays_open([str(exe)])
        except SmokeError as exc:
            print(f"EȘEC {app.name}: {exc}", file=sys.stderr)
            return 1
        print(f"OK {app.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
