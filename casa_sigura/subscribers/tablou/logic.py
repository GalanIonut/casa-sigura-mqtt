"""Logica „Tablou electric”: deconectarea automată a consumatorilor (spec §5.5).

Starea e evaluată complet la fiecare mesaj; evenimentele apar doar la schimbări,
deci republicarea periodică nu produce zgomot în jurnal.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from casa_sigura.common.catalog import DEFAULT_ESSENTIALS, display_name
from casa_sigura.common.events import Event, info, warn
from casa_sigura.common.messages import parse_bool, parse_consumer
from casa_sigura.common.topics import Topics

DEFAULT_MAX_POWER_W = 3500


@dataclass
class ConsumerState:
    slug: str
    putere_w: int
    pornit: bool  # cerut de casă (comutatorul din publisher)
    conectat: bool = True  # releul din tablou

    @property
    def load_w(self) -> int:
        return self.putere_w if self.pornit and self.conectat else 0


class PanelController:
    def __init__(
        self,
        max_power_w: int = DEFAULT_MAX_POWER_W,
        essentials: Iterable[str] = DEFAULT_ESSENTIALS,
        auto_reconnect: bool = False,
    ) -> None:
        self.max_power_w = max_power_w
        self.essentials: set[str] = set(essentials)
        self.auto_reconnect = auto_reconnect
        self.present: bool | None = None
        self.consumers: dict[str, ConsumerState] = {}
        self._essential_overload = False

    # ---- intrări -------------------------------------------------------------------
    def handle_message(self, topics: Topics, topic: str, payload: bytes, now: float) -> list[Event]:
        slug = topics.consumer_from_topic(topic)
        if slug is not None:
            reading = parse_consumer(payload)
            if reading is None:
                return [warn(f"Mesaj invalid ignorat pe {topic}")]
            return self.on_consumer(slug, reading.pornit, reading.putere_w)
        if topic == topics.prezenta:
            present = parse_bool(payload)
            if present is None:
                return [warn(f"Mesaj invalid ignorat pe {topic}")]
            return self.on_presence(present)
        return []

    def on_consumer(self, slug: str, pornit: bool, putere_w: int) -> list[Event]:
        events: list[Event] = []
        current = self.consumers.get(slug)
        if current is None:
            self.consumers[slug] = ConsumerState(slug, putere_w, pornit)
            events.append(info(f"Consumator nou: {display_name(slug)} ({putere_w} W)."))
        elif current.pornit != pornit or current.putere_w != putere_w:
            current.pornit, current.putere_w = pornit, putere_w
            stare = "pornit" if pornit else "oprit"
            events.append(info(f"{display_name(slug)} a fost {stare} în casă ({putere_w} W)."))
        else:
            return self._evaluate()
        return events + self._evaluate()

    def on_presence(self, present: bool) -> list[Event]:
        if present == self.present:
            return self._evaluate()
        self.present = present
        text = "Cineva a venit acasă." if present else "Nu mai este nimeni acasă."
        return [info(text), *self._evaluate()]

    def reconnect(self, slug: str) -> list[Event]:
        c = self.consumers.get(slug)
        if c is None or c.conectat:
            return []
        name = display_name(slug)
        if self.present is False and slug not in self.essentials:
            return [warn(f"Reconectare refuzată pentru {name}: nu este nimeni acasă.")]
        if c.pornit and self.total_load_w() + c.putere_w > self.max_power_w:
            return [warn(f"Reconectare refuzată pentru {name}: s-ar depăși {self.max_power_w} W.")]
        c.conectat = True
        return [info(f"{name} a fost reconectat manual."), *self._evaluate()]

    def set_max_power_w(self, watts: int) -> list[Event]:
        self.max_power_w = watts
        return [info(f"Putere maximă: {watts} W."), *self._evaluate()]

    def set_essential(self, slug: str, essential: bool) -> list[Event]:
        if essential:
            self.essentials.add(slug)
        else:
            self.essentials.discard(slug)
        return self._evaluate()

    def set_auto_reconnect(self, enabled: bool) -> list[Event]:
        self.auto_reconnect = enabled
        return self._evaluate()

    # ---- stare ----------------------------------------------------------------------
    def total_load_w(self) -> int:
        return sum(c.load_w for c in self.consumers.values())

    def _cut(self, c: ConsumerState, reason: str) -> Event:
        c.conectat = False
        return warn(f"{display_name(c.slug)} a fost DECONECTAT ({reason}).")

    def _evaluate(self) -> list[Event]:
        events: list[Event] = []
        # 1. Nimeni acasă → tot ce nu e esențial și e PORNIT se taie. Un consumator oprit
        #    rămâne conectat; dacă pornește cât casa e goală, mesajul lui re-evaluează și îl taie.
        if self.present is False:
            for c in sorted(self.consumers.values(), key=lambda c: c.slug):
                if c.conectat and c.pornit and c.slug not in self.essentials:
                    events.append(self._cut(c, "nu este nimeni acasă"))
        # 2. Suprasarcină → se taie cel mai mare consumator neesențial, până se încadrează.
        while self.total_load_w() > self.max_power_w:
            candidates = [
                c for c in self.consumers.values() if c.load_w > 0 and c.slug not in self.essentials
            ]
            if not candidates:
                break
            biggest = min(candidates, key=lambda c: (-c.putere_w, c.slug))
            events.append(
                self._cut(biggest, f"suprasarcină: {self.total_load_w()} W > {self.max_power_w} W")
            )
        overloaded = self.total_load_w() > self.max_power_w
        if overloaded and not self._essential_overload:
            events.append(
                warn(
                    f"Suprasarcină pe consumatori esențiali: {self.total_load_w()} W > "
                    f"{self.max_power_w} W (nu se taie automat)."
                )
            )
        self._essential_overload = overloaded
        # 3. Reconectare automată, dacă e activă și cauza a dispărut.
        if self.auto_reconnect and self.present is not False:
            for c in sorted(self.consumers.values(), key=lambda c: (c.putere_w, c.slug)):
                if c.conectat:
                    continue
                extra = c.putere_w if c.pornit else 0
                if self.total_load_w() + extra <= self.max_power_w:
                    c.conectat = True
                    events.append(info(f"{display_name(c.slug)} a fost reconectat automat."))
        return events
