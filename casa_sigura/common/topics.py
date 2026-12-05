"""Topicurile MQTT folosite de toate aplicațiile (spec §5.3)."""

from __future__ import annotations

DEFAULT_PREFIX = "idi13/casa1"


def normalize_prefix(prefix: str) -> str:
    """Curăță prefixul (spații, `/` la capete) și îl validează.

    Aruncă ValueError dacă prefixul e gol, conține wildcard-uri sau niveluri goale.
    """
    cleaned = prefix.strip().strip("/")
    if not cleaned:
        raise ValueError("Prefixul nu poate fi gol.")
    if "#" in cleaned or "+" in cleaned:
        raise ValueError("Prefixul nu poate conține '#' sau '+'.")
    if any(not part.strip() for part in cleaned.split("/")):
        raise ValueError("Prefixul nu poate avea niveluri goale (ex. 'a//b').")
    return cleaned


class Topics:
    """Toate topicurile pentru un prefix dat."""

    def __init__(self, prefix: str = DEFAULT_PREFIX) -> None:
        self.prefix = normalize_prefix(prefix)
        p = self.prefix
        self.ambient = f"{p}/temperatura/ambient"
        self.apa_calda = f"{p}/temperatura/apa_calda"
        self.usa = f"{p}/usa/stare"
        self.prezenta = f"{p}/prezenta"
        self.status = f"{p}/status"
        self._consum_base = f"{p}/consum/"
        self.consum_wildcard = f"{p}/consum/+"
        self.temperatura_wildcard = f"{p}/temperatura/#"
        self.all_wildcard = f"{p}/#"

    def consum(self, slug: str) -> str:
        if not slug or any(ch in slug for ch in "/#+"):
            raise ValueError(f"Nume de consumator invalid: {slug!r}")
        return self._consum_base + slug

    def consumer_from_topic(self, topic: str) -> str | None:
        """Extrage numele consumatorului din `{p}/consum/<nume>`; None dacă nu se potrivește."""
        if not topic.startswith(self._consum_base):
            return None
        slug = topic[len(self._consum_base) :]
        if not slug or "/" in slug:
            return None
        return slug
