"""Consumatorii casnici simulați (spec §5.4)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ConsumerSpec:
    slug: str
    nume: str
    putere_w: int


CONSUMERS: tuple[ConsumerSpec, ...] = (
    ConsumerSpec("fier_de_calcat", "Fier de călcat", 2000),
    ConsumerSpec("aragaz", "Aragaz electric", 1500),
    ConsumerSpec("aer_conditionat", "Aer condiționat", 1200),
    ConsumerSpec("tv", "TV", 150),
    ConsumerSpec("frigider", "Frigider", 150),
)

DEFAULT_ESSENTIALS = frozenset({"frigider"})

_NAMES = {c.slug: c.nume for c in CONSUMERS}


def display_name(slug: str) -> str:
    return _NAMES.get(slug, slug.replace("_", " ").capitalize())
