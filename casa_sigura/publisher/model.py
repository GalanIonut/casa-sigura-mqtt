"""Modelul publisher-ului „Casa”: starea senzorilor simulați și mesajele de publicat."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass, field, fields

from casa_sigura.common.catalog import CONSUMERS
from casa_sigura.common.messages import encode_consumer, encode_reading, now_iso
from casa_sigura.common.topics import Topics

SENSORS: tuple[str, ...] = ("ambient", "apa_calda", "usa", "prezenta", "consum")

SENSOR_LABELS: dict[str, str] = {
    "ambient": "Temperatură ambientală",
    "apa_calda": "Temperatură apă caldă",
    "usa": "Ușă",
    "prezenta": "Prezență",
    "consum": "Consumatori",
}

AMBIENT_RANGE = (0.0, 60.0)
WATER_RANGE = (20.0, 100.0)
INTERVAL_RANGE = (1, 30)


def _default_consumers() -> dict[str, bool]:
    return {c.slug: c.slug in ("frigider", "tv") for c in CONSUMERS}


@dataclass
class HouseState:
    temp_ambient: float = 22.0
    temp_water: float = 50.0
    door_open: bool = False
    present: bool = True
    consumers: dict[str, bool] = field(default_factory=_default_consumers)


@dataclass
class PublishSettings:
    interval_s: int = 5
    qos: int = 1
    retain: bool = True
    active: set[str] = field(default_factory=lambda: set(SENSORS))


@dataclass(frozen=True)
class OutMessage:
    topic: str
    payload: bytes


def messages_for(
    state: HouseState,
    settings: PublishSettings,
    topics: Topics,
    sensors: Iterable[str] | None = None,
    now: str | None = None,
) -> list[OutMessage]:
    """Mesajele pentru senzorii ceruți (implicit toți), filtrați după cei activi."""
    ts = now or now_iso()
    wanted = set(SENSORS if sensors is None else sensors) & settings.active
    out: list[OutMessage] = []
    if "ambient" in wanted:
        out.append(OutMessage(topics.ambient, encode_reading(state.temp_ambient, "C", ts)))
    if "apa_calda" in wanted:
        out.append(OutMessage(topics.apa_calda, encode_reading(state.temp_water, "C", ts)))
    if "usa" in wanted:
        door = "deschisa" if state.door_open else "inchisa"
        out.append(OutMessage(topics.usa, encode_reading(door, ts=ts)))
    if "prezenta" in wanted:
        out.append(OutMessage(topics.prezenta, encode_reading(state.present, ts=ts)))
    if "consum" in wanted:
        for c in CONSUMERS:
            pornit = state.consumers.get(c.slug, False)
            out.append(OutMessage(topics.consum(c.slug), encode_consumer(pornit, c.putere_w, ts)))
    return out


# ---- scenarii demo (spec §5.4) ---------------------------------------------------------
def _normal(s: HouseState) -> None:
    default = HouseState()
    for f in fields(HouseState):
        setattr(s, f.name, getattr(default, f.name))


def _overheat(s: HouseState) -> None:
    s.temp_ambient = 35.0
    s.temp_water = 85.0


def _away(s: HouseState) -> None:
    s.door_open = False
    s.present = False


def _overload(s: HouseState) -> None:
    s.present = True
    for slug in s.consumers:
        s.consumers[slug] = slug in ("fier_de_calcat", "aragaz", "aer_conditionat", "frigider")


SCENARIOS: dict[str, Callable[[HouseState], None]] = {
    "Normal": _normal,
    "Supraîncălzire": _overheat,
    "Plecat de acasă": _away,
    "Suprasarcină": _overload,
}
