"""Logica „Centrală”: oprirea la supraîncălzire, cu histerezis și fail-safe (spec §5.5)."""

from __future__ import annotations

from casa_sigura.common.events import Event, alarm, info, warn
from casa_sigura.common.messages import parse_float, parse_status_online
from casa_sigura.common.topics import Topics

DEFAULT_AMB_MAX = 30.0
DEFAULT_WATER_MAX = 75.0
DEFAULT_HYSTERESIS = 2.0
DEFAULT_TIMEOUT_S = 60.0

WAITING = "așteaptă date de la senzori"


class BoilerController:
    def __init__(
        self,
        amb_max: float = DEFAULT_AMB_MAX,
        water_max: float = DEFAULT_WATER_MAX,
        hysteresis: float = DEFAULT_HYSTERESIS,
        timeout_s: float = DEFAULT_TIMEOUT_S,
    ) -> None:
        self.amb_max = amb_max
        self.water_max = water_max
        self.hysteresis = hysteresis
        self.timeout_s = timeout_s
        self.ambient: float | None = None
        self.water: float | None = None
        self.house_online: bool | None = None
        self.running = False
        self.reason = WAITING
        self._amb_at = 0.0
        self._water_at = 0.0
        self._overheat: str | None = None
        self.data_missing = True  # lipsește o temperatură sau un senzor a tăcut prea mult

    @property
    def overheated(self) -> bool:
        return self._overheat is not None

    def handle_message(self, topics: Topics, topic: str, payload: bytes, now: float) -> list[Event]:
        if topic in (topics.ambient, topics.apa_calda):
            value = parse_float(payload)
            if value is None:
                return [warn(f"Mesaj invalid ignorat pe {topic}")]
            if topic == topics.ambient:
                return self.on_ambient(value, now)
            return self.on_water(value, now)
        if topic == topics.status:
            online = parse_status_online(payload)
            if online is None:
                return [warn(f"Mesaj invalid ignorat pe {topic}")]
            return self.on_house_status(online, now)
        return []

    def on_ambient(self, value: float, now: float) -> list[Event]:
        self.ambient, self._amb_at = value, now
        return self._evaluate(now)

    def on_water(self, value: float, now: float) -> list[Event]:
        self.water, self._water_at = value, now
        return self._evaluate(now)

    def on_house_status(self, online: bool, now: float) -> list[Event]:
        self.house_online = online
        return self._evaluate(now)

    def tick(self, now: float) -> list[Event]:
        return self._evaluate(now)

    def set_thresholds(
        self, amb_max: float, water_max: float, hysteresis: float, now: float
    ) -> list[Event]:
        self.amb_max, self.water_max, self.hysteresis = amb_max, water_max, hysteresis
        msg = (
            f"Praguri: ambient {amb_max:g} °C, apă caldă {water_max:g} °C, "
            f"histerezis {hysteresis:g} °C."
        )
        return [info(msg), *self._evaluate(now)]

    def set_timeout_s(self, seconds: float, now: float) -> list[Event]:
        self.timeout_s = seconds
        return [info(f"Timeout lipsă date: {seconds:g} s."), *self._evaluate(now)]

    def _update_overheat(self) -> None:
        amb, water = self.ambient, self.water
        if amb is not None and amb > self.amb_max:
            self._overheat = f"temperatura ambientală peste {self.amb_max:g} °C"
        elif water is not None and water > self.water_max:
            self._overheat = f"temperatura apei calde peste {self.water_max:g} °C"
        elif self._overheat is not None:
            cool_amb = amb is None or amb <= self.amb_max - self.hysteresis
            cool_water = water is None or water <= self.water_max - self.hysteresis
            if cool_amb and cool_water:
                self._overheat = None

    def _stale_sensor(self, now: float) -> str | None:
        if now - self._amb_at > self.timeout_s:
            return "temperatură ambientală"
        if now - self._water_at > self.timeout_s:
            return "apă caldă"
        return None

    def _evaluate(self, now: float) -> list[Event]:
        self._update_overheat()
        stale = None if self.ambient is None or self.water is None else self._stale_sensor(now)
        self.data_missing = self.ambient is None or self.water is None or stale is not None
        if self.house_online is False:
            running, reason = False, "casa este deconectată (fail-safe)"
        elif self.ambient is None or self.water is None:
            running, reason = False, WAITING
        elif stale is not None:
            running, reason = False, f"lipsă date de la senzorul {stale} (fail-safe)"
        elif self._overheat is not None:
            running, reason = False, self._overheat
        else:
            running, reason = True, "funcționare normală"
        if (running, reason) == (self.running, self.reason):
            return []
        self.running, self.reason = running, reason
        if running:
            return [info("Centrala a PORNIT.")]
        if self._overheat is not None and reason == self._overheat:
            return [alarm(f"Centrala a fost OPRITĂ: {reason}.")]
        return [warn(f"Centrala este OPRITĂ: {reason}.")]
