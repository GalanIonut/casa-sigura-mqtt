"""Fixture `broker`: pornește un Mosquitto real pe un port liber (skip dacă lipsește)."""

from __future__ import annotations

import faulthandler
import os
import shutil
import socket
import subprocess
import sys
import time
import weakref
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest

from casa_sigura.common.config import BrokerSettings
from casa_sigura.common.mqtt_link import LinkEvent, MqttLink

_CANDIDATES = [
    "/opt/homebrew/sbin/mosquitto",
    "/usr/local/sbin/mosquitto",
    "/usr/sbin/mosquitto",
    r"C:\Program Files\mosquitto\mosquitto.exe",
    r"C:\Program Files (x86)\mosquitto\mosquitto.exe",
]


def find_mosquitto() -> str | None:
    env = os.environ.get("MOSQUITTO_BIN")
    if env and Path(env).exists():
        return env
    found = shutil.which("mosquitto")
    if found:
        return found
    return next((c for c in _CANDIDATES if Path(c).exists()), None)


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def port_open(port: int) -> bool:
    with socket.socket() as s:
        s.settimeout(0.2)
        return s.connect_ex(("127.0.0.1", port)) == 0


class Broker:
    def __init__(self, binary: str, workdir: Path) -> None:
        self.binary = binary
        self.port = free_port()
        self.log = workdir / "mosquitto.log"
        self.proc: subprocess.Popen[bytes] | None = None

    @property
    def settings(self) -> BrokerSettings:
        return BrokerSettings("127.0.0.1", self.port, "test/casa")

    def start(self) -> None:
        with self.log.open("ab") as log:
            self.proc = subprocess.Popen(
                # Fără fișier de config: Mosquitto 2 ascultă doar pe localhost și acceptă
                # clienți anonimi. (Pe Ubuntu, AppArmor nu-l lasă să citească config din /tmp.)
                [self.binary, "-p", str(self.port), *(["-v"] if _DIAG else [])],
                stdout=log,
                stderr=subprocess.STDOUT,
            )
        deadline = time.monotonic() + 10
        while not port_open(self.port):
            if self.proc.poll() is not None or time.monotonic() > deadline:
                raise RuntimeError(f"Mosquitto nu a pornit: {self.log.read_text(errors='replace')}")
            time.sleep(0.05)

    def stop(self) -> None:
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait(timeout=5)
        self.proc = None


@pytest.fixture
def broker(tmp_path: Path) -> Iterator[Broker]:
    binary = find_mosquitto()
    if binary is None:
        pytest.skip("mosquitto nu este instalat")
    b = Broker(binary, tmp_path)
    b.start()
    try:
        yield b
    finally:
        b.stop()
        if _DIAG:
            print(b.log.read_text(errors="replace"), file=sys.stderr)


_DIAG = bool(os.environ.get("CASA_DIAG"))


@pytest.fixture(autouse=True)
def _diag_watchdog() -> Iterator[None]:
    """DIAG T-018: stivele tuturor thread-urilor dacă un test durează > 5 s."""
    if _DIAG:
        faulthandler.dump_traceback_later(5, repeat=True, file=sys.stderr)
    yield
    if _DIAG:
        faulthandler.cancel_dump_traceback_later()


def wait_for(
    link: MqttLink,
    predicate: Callable[[LinkEvent], bool],
    timeout: float = 8.0,
    pump: Callable[[], None] | None = None,
) -> list[LinkEvent]:
    """Golește evenimentele până apare unul care satisface predicatul; altfel eșuează."""
    seen: list[LinkEvent] = []
    pending = _pending.setdefault(link, [])
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if pump:
            pump()
        pending.extend(link.poll())
        while pending:
            ev = pending.pop(0)
            seen.append(ev)
            if predicate(ev):
                return seen  # evenimentele rămase stau în `pending` pentru apelul următor
        time.sleep(0.02)
    raise AssertionError(f"Evenimentul așteptat nu a apărut. Văzute: {seen}")


def drain(link: MqttLink) -> list[LinkEvent]:
    """Toate evenimentele disponibile acum (inclusiv cele păstrate de `wait_for`)."""
    events = _pending.pop(link, []) + link.poll()
    return events


_pending: weakref.WeakKeyDictionary[MqttLink, list[LinkEvent]] = weakref.WeakKeyDictionary()
