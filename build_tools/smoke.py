"""Verificare de fum: executabilul pornește și rămâne deschis (nu crapă la import/Tk).

Utilizare: python -m build_tools.smoke <cale-executabil> [secunde]
"""

from __future__ import annotations

import subprocess
import sys

OUTPUT_TAIL = 2000


class SmokeError(Exception):
    """Procesul s-a terminat înainte de timp (orice cod de ieșire)."""


def check_stays_open(cmd: list[str], seconds: float = 10.0) -> None:
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    try:
        code = proc.wait(timeout=seconds)
    except subprocess.TimeoutExpired:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=5)
        if proc.stdout is not None:
            proc.stdout.close()
        return
    output = proc.stdout.read().decode("utf-8", errors="replace") if proc.stdout else ""
    if proc.stdout is not None:
        proc.stdout.close()
    raise SmokeError(
        f"{cmd[0]} s-a închis după mai puțin de {seconds:g} s (cod {code}).\n"
        + output[-OUTPUT_TAIL:]
    )


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if not args:
        print("utilizare: python -m build_tools.smoke <executabil> [secunde]", file=sys.stderr)
        return 2
    seconds = float(args[1]) if len(args) > 1 else 10.0
    try:
        check_stays_open([args[0]], seconds)
    except SmokeError as exc:
        print(f"EȘEC: {exc}", file=sys.stderr)
        return 1
    print(f"OK {args[0]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
