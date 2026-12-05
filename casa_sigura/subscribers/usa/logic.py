"""Logica „Ușa”: încuiere automată (spec §5.5). Fără GUI, fără MQTT.

Reacționează doar la SCHIMBĂRI de valoare, ca republicarea periodică a acelorași
date să nu anuleze o acțiune manuală (ex. descuierea).
"""

from __future__ import annotations

from casa_sigura.common.events import Event, alarm, info, warn
from casa_sigura.common.messages import parse_bool, parse_door_open
from casa_sigura.common.topics import Topics

DEFAULT_OPEN_ALARM_S = 30.0


class DoorController:
    def __init__(self, open_alarm_s: float = DEFAULT_OPEN_ALARM_S) -> None:
        self.open_alarm_s = open_alarm_s
        self.locked = False
        self.alarm = False
        self.door_open: bool | None = None
        self.present: bool | None = None
        self._opened_at: float | None = None

    @property
    def opened_at(self) -> float | None:
        """Momentul (monotonic) la care s-a deschis ușa; None dacă e închisă."""
        return self._opened_at

    def handle_message(self, topics: Topics, topic: str, payload: bytes, now: float) -> list[Event]:
        if topic == topics.usa:
            is_open = parse_door_open(payload)
            if is_open is None:
                return [warn(f"Mesaj invalid ignorat pe {topic}")]
            return self.on_door(is_open, now)
        if topic == topics.prezenta:
            present = parse_bool(payload)
            if present is None:
                return [warn(f"Mesaj invalid ignorat pe {topic}")]
            return self.on_presence(present, now)
        return []

    def on_door(self, is_open: bool, now: float) -> list[Event]:
        if is_open == self.door_open:
            return []
        self.door_open = is_open
        if is_open:
            self._opened_at = now
            if self.locked:
                self.locked = False
                return [info("Ușa a fost deschisă, deci încuietoarea este acum descuiată.")]
            return [info("Ușa s-a deschis.")]
        self._opened_at = None
        events = [info("Ușa s-a închis.")]
        if self.alarm:
            self.alarm = False
            events += self._lock("ușa s-a închis după alarmă")
        elif self.present is False:
            events += self._lock("nu este nimeni acasă")
        return events

    def on_presence(self, present: bool, now: float) -> list[Event]:
        if present == self.present:
            return []
        self.present = present
        if present:
            return [info("Cineva a venit acasă.")]
        events = [info("Nu mai este nimeni acasă.")]
        if self.door_open is False:
            events += self._lock("nu este nimeni acasă")
        elif self.door_open:
            events.append(warn("Nu este nimeni acasă, dar ușa este deschisă."))
        return events

    def tick(self, now: float) -> list[Event]:
        if (
            self.door_open
            and self._opened_at is not None
            and not self.alarm
            and now - self._opened_at >= self.open_alarm_s
        ):
            self.alarm = True
            return [alarm(f"ALARMĂ: ușa este deschisă de peste {self.open_alarm_s:g} s.")]
        return []

    def unlock_manual(self, now: float) -> list[Event]:
        if not self.locked:
            return [info("Ușa este deja descuiată.")]
        self.locked = False
        return [info("Ușa a fost descuiată manual.")]

    def lock_manual(self, now: float) -> list[Event]:
        if self.door_open:
            return [warn("Nu se poate încuia: ușa este deschisă.")]
        if self.locked:
            return [info("Ușa este deja încuiată.")]
        return self._lock("comandă manuală")

    def set_open_alarm_s(self, seconds: float, now: float) -> list[Event]:
        self.open_alarm_s = seconds
        return [info(f"Prag alarmă ușă deschisă: {seconds:g} s."), *self.tick(now)]

    def _lock(self, reason: str) -> list[Event]:
        if self.locked:
            return []
        self.locked = True
        return [info(f"Ușa a fost încuiată automat ({reason}).")]
