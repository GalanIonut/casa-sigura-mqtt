"""Setările conexiunii la broker: validare, salvare și încărcare."""

from __future__ import annotations

import contextlib
import ipaddress
import json
import math
import re
from dataclasses import asdict, dataclass
from pathlib import Path

from casa_sigura.common.topics import DEFAULT_PREFIX, normalize_prefix

DEFAULT_HOST = "localhost"
DEFAULT_PORT = 1883
SETTINGS_FILE = Path.home() / ".casa_sigura.json"


@dataclass(frozen=True)
class BrokerSettings:
    host: str = DEFAULT_HOST
    port: int = DEFAULT_PORT
    prefix: str = DEFAULT_PREFIX


_HOST_LABEL = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?")


def _valid_host(host: str) -> bool:
    """IP (v4/v6) sau nume de host cu etichete valide. Prinde greșeli ca `192.168.1..10`,
    `192.168.1.10:1883` sau `http://...`, care altfel ar bloca silențios conectarea."""
    try:
        ipaddress.ip_address(host)
        return True
    except ValueError:
        pass
    labels = host.removesuffix(".").split(".")
    if not host or len(host) > 253 or not all(_HOST_LABEL.fullmatch(lbl) for lbl in labels):
        return False
    # Ceva ce arată ca un IPv4 dar nu e valid (ex. 192.168.1.300) e aproape sigur o greșeală.
    return not all(lbl.isdigit() for lbl in labels)


def validate_settings(host: str, port: str, prefix: str) -> BrokerSettings:
    """Validează textul din câmpurile GUI. Aruncă ValueError cu un mesaj pentru utilizator."""
    host = host.strip()
    if not _valid_host(host):
        raise ValueError("Host invalid: scrie IP-ul brokerului (ex. 192.168.1.10) sau localhost.")
    port_text = port.strip()
    if not port_text.isdigit() or not 1 <= int(port_text) <= 65535:
        raise ValueError("Port invalid: trebuie să fie un număr între 1 și 65535 (implicit 1883).")
    try:
        clean_prefix = normalize_prefix(prefix)
    except ValueError as exc:
        raise ValueError(f"Prefix invalid: {exc}") from exc
    return BrokerSettings(host=host, port=int(port_text), prefix=clean_prefix)


def load_settings(path: Path | None = None) -> BrokerSettings:
    """Încarcă ultimele setări folosite; orice problemă → valorile implicite."""
    path = path or SETTINGS_FILE
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return validate_settings(str(data["host"]), str(data["port"]), str(data["prefix"]))
    except (OSError, ValueError, KeyError, TypeError):
        return BrokerSettings()


def save_settings(settings: BrokerSettings, path: Path | None = None) -> None:
    """Salvează setările; o eroare de scriere nu trebuie să oprească aplicația."""
    path = path or SETTINGS_FILE
    with contextlib.suppress(OSError):
        path.write_text(json.dumps(asdict(settings), indent=2), encoding="utf-8")


def parse_number(text: str, minimum: float, maximum: float, name: str) -> float:
    """Parsează un prag introdus în GUI (acceptă și virgulă zecimală)."""
    try:
        value = float(text.strip().replace(",", "."))
    except ValueError:
        raise ValueError(f"{name}: introdu un număr.") from None
    if not math.isfinite(value) or not minimum <= value <= maximum:
        raise ValueError(f"{name}: valoarea trebuie să fie între {minimum:g} și {maximum:g}.")
    return value
