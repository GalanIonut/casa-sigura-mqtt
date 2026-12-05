from casa_sigura.common.messages import STATUS_OFFLINE, STATUS_ONLINE, encode_reading
from casa_sigura.common.topics import Topics
from casa_sigura.subscribers.centrala.logic import BoilerController

T = Topics()


def _ok(b: BoilerController, now: float = 0, amb: float = 22, water: float = 50) -> None:
    b.on_ambient(amb, now)
    b.on_water(water, now)


def test_starts_stopped_waiting_for_data() -> None:
    b = BoilerController()
    assert b.running is False
    assert "date" in b.reason


def test_runs_when_both_readings_valid() -> None:
    b = BoilerController()
    b.on_ambient(22, 0)
    assert b.running is False
    events = b.on_water(50, 0)
    assert b.running is True
    assert events


def test_ambient_over_threshold_stops_with_hysteresis() -> None:
    b = BoilerController(amb_max=30, hysteresis=2)
    _ok(b)
    b.on_ambient(31, 1)
    assert b.running is False and "ambient" in b.reason
    b.on_ambient(29, 2)
    assert b.running is False  # încă în histerezis
    b.on_ambient(28, 3)
    assert b.running is True


def test_exactly_at_threshold_does_not_stop() -> None:
    b = BoilerController(amb_max=30)
    _ok(b, amb=30)
    assert b.running is True


def test_water_over_threshold_stops() -> None:
    b = BoilerController(water_max=75)
    _ok(b)
    b.on_water(76, 1)
    assert b.running is False and "ap" in b.reason
    b.on_water(73, 2)
    assert b.running is True


def test_restart_needs_both_below_hysteresis() -> None:
    b = BoilerController(amb_max=30, water_max=75, hysteresis=2)
    _ok(b)
    b.on_ambient(35, 1)
    b.on_water(85, 1)
    b.on_ambient(20, 2)
    assert b.running is False
    b.on_water(74, 3)
    assert b.running is False
    b.on_water(73, 4)
    assert b.running is True


def test_stale_data_stops_failsafe() -> None:
    b = BoilerController(timeout_s=60)
    _ok(b, now=0)
    assert b.tick(59) == []
    events = b.tick(61)
    assert b.running is False and "lipsă" in b.reason.lower()
    assert events
    _ok(b, now=62)
    assert b.running is True


def test_flags_for_leds_overheated_and_data_missing() -> None:
    b = BoilerController(timeout_s=60)
    assert b.data_missing is True and b.overheated is False
    _ok(b, now=0)
    assert b.data_missing is False
    b.on_ambient(35, 1)
    assert b.overheated is True and b.running is False
    b.on_ambient(22, 2)
    assert b.overheated is False
    b.tick(70)
    assert b.data_missing is True


def test_one_sensor_stale_stops() -> None:
    b = BoilerController(timeout_s=60)
    _ok(b, now=0)
    b.on_ambient(22, 50)
    b.tick(61)
    assert b.running is False
    assert "apă" in b.reason


def test_house_offline_stops_and_online_restores() -> None:
    b = BoilerController()
    _ok(b, now=0)
    b.on_house_status(False, 1)
    assert b.running is False and "deconectat" in b.reason
    b.on_house_status(True, 2)
    assert b.running is True


def test_repeated_same_values_emit_no_events() -> None:
    b = BoilerController()
    _ok(b)
    for t in range(1, 5):
        assert b.on_ambient(22, t) == []
        assert b.on_water(50, t) == []


def test_changing_threshold_reevaluates() -> None:
    b = BoilerController(amb_max=30)
    _ok(b, amb=27)
    b.set_thresholds(amb_max=25, water_max=75, hysteresis=2, now=1)
    assert b.running is False


def test_handle_message_routes_and_ignores_garbage() -> None:
    b = BoilerController()
    b.handle_message(T, T.ambient, encode_reading(22.0, "C"), now=0)
    b.handle_message(T, T.apa_calda, encode_reading(50.0, "C"), now=0)
    assert b.running is True
    events = b.handle_message(T, T.ambient, b'{"valoare": "fierbinte"}', now=1)
    assert [e.level for e in events] == ["warn"]
    assert b.running is True
    b.handle_message(T, T.status, STATUS_OFFLINE, now=2)
    assert b.running is False
    b.handle_message(T, T.status, STATUS_ONLINE, now=3)
    assert b.running is True
