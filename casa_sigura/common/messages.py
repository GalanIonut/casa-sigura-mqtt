"""Formatul mesajelor (JSON, spec §5.3) și parsarea lor robustă.

Toate funcțiile `parse_*` întorc None pentru orice payload invalid; nu aruncă niciodată.
Acceptă și payload-uri „brute” (ex. `42.5`, `true`, `deschisa`) trimise manual cu mosquitto_pub.
"""

from __future__ import annotations

import json
import math
import unicodedata
from dataclasses import dataclass
from datetime import datetime
from typing import Any

STATUS_ONLINE = b"online"
STATUS_OFFLINE = b"offline"

MAX_POWER_W = 100_000  # orice consumator casnic real e mult sub această valoare

_MISSING = object()


@dataclass(frozen=True)
class ConsumerReading:
    pornit: bool
    putere_w: int


def now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def encode_reading(
    valoare: float | bool | str, unitate: str | None = None, ts: str | None = None
) -> bytes:
    data: dict[str, Any] = {"valoare": valoare}
    if unitate is not None:
        data["unitate"] = unitate
    data["ts"] = ts if ts is not None else now_iso()
    return json.dumps(data, ensure_ascii=False).encode("utf-8")


def encode_consumer(pornit: bool, putere_w: int, ts: str | None = None) -> bytes:
    data = {"pornit": pornit, "putere_w": putere_w, "ts": ts if ts is not None else now_iso()}
    return json.dumps(data, ensure_ascii=False).encode("utf-8")


def _decode_json(payload: bytes) -> Any:
    try:
        text = payload.decode("utf-8").strip()
    except UnicodeDecodeError:
        return _MISSING
    if not text:
        return _MISSING
    try:
        return json.loads(text)
    except ValueError:
        return text  # text brut, ex. `deschisa`


def _value(payload: bytes) -> Any:
    data = _decode_json(payload)
    if isinstance(data, dict):
        return data.get("valoare", _MISSING)
    return data


def _finite_number(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    number = float(value)
    return number if math.isfinite(number) else None


def parse_float(payload: bytes) -> float | None:
    return _finite_number(_value(payload))


def parse_bool(payload: bytes) -> bool | None:
    value = _value(payload)
    return value if isinstance(value, bool) else None


def _plain(text: str) -> str:
    """Litere mici, fără diacritice: „Închisă” → „inchisa”."""
    decomposed = unicodedata.normalize("NFKD", text.strip().lower())
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch))


def parse_door_open(payload: bytes) -> bool | None:
    value = _value(payload)
    if not isinstance(value, str):
        return None
    plain = _plain(value)
    if plain == "deschisa":
        return True
    if plain == "inchisa":
        return False
    return None


def parse_consumer(payload: bytes) -> ConsumerReading | None:
    data = _decode_json(payload)
    if not isinstance(data, dict):
        return None
    pornit = data.get("pornit")
    putere = _finite_number(data.get("putere_w"))
    if not isinstance(pornit, bool) or putere is None:
        return None
    if putere < 0 or putere > MAX_POWER_W:
        return None
    return ConsumerReading(pornit=pornit, putere_w=round(putere))


def parse_status_online(payload: bytes) -> bool | None:
    try:
        text = payload.decode("utf-8").strip().lower()
    except UnicodeDecodeError:
        return None
    if text == "online":
        return True
    if text == "offline":
        return False
    return None
