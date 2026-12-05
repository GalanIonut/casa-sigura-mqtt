"""Setările conexiunii la broker: validare, salvare și încărcare."""

from __future__ import annotations

import contextlib
import json
import math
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


def validate_settings(host: str, port: str, prefix: str) -> BrokerSettings:
    """Validează textul din câmpurile GUI. Aruncă ValueError cu un mesaj pentru utilizator."""
    host = host.strip()
    if not host or any(ch.isspace() for ch in host):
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
