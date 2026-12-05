"""Evenimentele produse de logica aplicațiilor și afișate în jurnal."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

Level = Literal["info", "warn", "alarm"]


@dataclass(frozen=True)
class Event:
    level: Level
    text: str


def info(text: str) -> Event:
    return Event("info", text)


def warn(text: str) -> Event:
    return Event("warn", text)


def alarm(text: str) -> Event:
    return Event("alarm", text)
