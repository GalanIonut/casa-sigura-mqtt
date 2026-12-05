from casa_sigura.common.messages import encode_reading
from casa_sigura.common.topics import Topics
from casa_sigura.subscribers.usa.logic import DoorController

T = Topics()


def test_door_starts_unlocked_and_unknown() -> None:
    d = DoorController()
    assert d.locked is False and d.alarm is False
    assert d.door_open is None and d.present is None


def test_door_closed_and_nobody_home_locks() -> None:
    d = DoorController()
    d.on_door(False, now=0)
    assert d.locked is False
    events = d.on_presence(False, now=1)
    assert d.locked is True
    assert any("încuiat" in e.text.lower() for e in events)


def test_presence_false_first_then_door_closes_locks() -> None:
    d = DoorController()
    d.on_door(True, now=0)
    d.on_presence(False, now=1)
    assert d.locked is False  # ușa e deschisă, nu se poate încuia
    d.on_door(False, now=2)
    assert d.locked is True


def test_door_open_too_long_raises_alarm_once() -> None:
    d = DoorController(open_alarm_s=30)
    d.on_door(True, now=100)
    assert d.tick(now=129) == []
    events = d.tick(now=130)
    assert d.alarm is True
    assert [e.level for e in events] == ["alarm"]
    assert d.tick(now=200) == []  # o singură alarmă


def test_closing_after_alarm_locks_and_clears_alarm() -> None:
    d = DoorController(open_alarm_s=30)
    d.on_presence(True, now=0)
    d.on_door(True, now=0)
    d.tick(now=31)
    d.on_door(False, now=40)
    assert d.alarm is False
    assert d.locked is True


def test_closing_before_alarm_with_someone_home_does_not_lock() -> None:
    d = DoorController()
    d.on_presence(True, now=0)
    d.on_door(True, now=0)
    d.on_door(False, now=5)
    assert d.locked is False


def test_opening_unlocks() -> None:
    d = DoorController()
    d.on_door(False, now=0)
    d.on_presence(False, now=0)
    assert d.locked
    d.on_door(True, now=10)
    assert d.locked is False


def test_door_manual_unlock_survives_repeated_presence() -> None:
    d = DoorController()
    d.on_door(False, now=0)
    d.on_presence(False, now=0)
    d.unlock_manual(now=1)
    assert d.locked is False
    for t in range(2, 20):  # republicare periodică a acelorași valori
        assert d.on_presence(False, now=t) == []
        assert d.on_door(False, now=t) == []
        d.tick(now=t)
    assert d.locked is False


def test_manual_lock_refused_while_open() -> None:
    d = DoorController()
    d.on_door(True, now=0)
    events = d.lock_manual(now=1)
    assert d.locked is False
    assert events[0].level == "warn"
    d.on_door(False, now=2)
    d.lock_manual(now=3)
    assert d.locked is True


def test_changing_threshold_applies_immediately() -> None:
    d = DoorController(open_alarm_s=60)
    d.on_door(True, now=0)
    assert d.tick(now=20) == []
    events = d.set_open_alarm_s(10, now=20)
    assert d.alarm is True and events


def test_handle_message_routes_topics() -> None:
    d = DoorController()
    d.handle_message(T, T.usa, encode_reading("inchisa"), now=0)
    d.handle_message(T, T.prezenta, encode_reading(False), now=0)
    assert d.locked is True


def test_door_controller_ignores_garbage() -> None:
    d = DoorController()
    events = d.handle_message(T, T.usa, b"{gunoi", now=0)
    assert [e.level for e in events] == ["warn"]
    assert d.door_open is None
    assert d.handle_message(T, "alt/topic", b"x", now=0) == []
