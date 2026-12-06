import json
import random

from casa_sigura.common.topics import Topics
from casa_sigura.publisher.model import (
    SCENARIOS,
    SENSORS,
    SIM_AMBIENT_RANGE,
    SIM_WATER_RANGE,
    HouseState,
    PublishSettings,
    acquire,
    messages_for,
)
from casa_sigura.subscribers.centrala.logic import BoilerController
from casa_sigura.subscribers.tablou.logic import PanelController
from casa_sigura.subscribers.usa.logic import DoorController

T = Topics()


def _feed(controller, msgs, now: float = 0.0) -> None:  # type: ignore[no-untyped-def]
    for m in msgs:
        controller.handle_message(T, m.topic, m.payload, now)


def test_default_state_matches_spec() -> None:
    s = HouseState()
    assert s.temp_ambient == 22.0 and s.temp_water == 50.0
    assert s.door_open is False and s.present is True
    assert {k for k, v in s.consumers.items() if v} == {"frigider", "tv"}
    assert set(s.consumers) == {"fier_de_calcat", "aragaz", "aer_conditionat", "tv", "frigider"}


def test_default_publish_settings() -> None:
    p = PublishSettings()
    assert (p.interval_s, p.qos, p.retain) == (5, 1, True)
    assert p.active == set(SENSORS)


def test_messages_for_all_sensors() -> None:
    msgs = messages_for(HouseState(), PublishSettings(), T, now="t")
    topics = [m.topic for m in msgs]
    assert topics[:4] == [T.ambient, T.apa_calda, T.usa, T.prezenta]
    assert len(msgs) == 4 + 5
    by_topic = {m.topic: json.loads(m.payload) for m in msgs}
    assert by_topic[T.ambient] == {"valoare": 22.0, "unitate": "C", "ts": "t"}
    assert by_topic[T.usa]["valoare"] == "inchisa"
    assert by_topic[T.consum("fier_de_calcat")] == {"pornit": False, "putere_w": 2000, "ts": "t"}


def test_inactive_sensors_not_published() -> None:
    settings = PublishSettings(active={"ambient", "consum"})
    msgs = messages_for(HouseState(), settings, T)
    assert T.apa_calda not in {m.topic for m in msgs}
    assert T.usa not in {m.topic for m in msgs}
    assert len(msgs) == 1 + 5


def test_messages_for_subset() -> None:
    msgs = messages_for(HouseState(), PublishSettings(), T, sensors=["usa"])
    assert [m.topic for m in msgs] == [T.usa]
    settings = PublishSettings(active={"ambient"})
    assert messages_for(HouseState(), settings, T, sensors=["usa"]) == []


def test_scenario_names() -> None:
    assert list(SCENARIOS) == ["Normal", "Supraîncălzire", "Plecat de acasă", "Suprasarcină"]


def test_scenario_overheat_stops_boiler() -> None:
    s = HouseState()
    SCENARIOS["Supraîncălzire"](s)
    b = BoilerController()
    _feed(b, messages_for(s, PublishSettings(), T))
    assert b.running is False


def test_scenario_normal_runs_boiler_and_keeps_door_unlocked() -> None:
    s = HouseState()
    SCENARIOS["Supraîncălzire"](s)
    SCENARIOS["Normal"](s)
    assert s == HouseState()
    b, d = BoilerController(), DoorController()
    msgs = messages_for(s, PublishSettings(), T)
    _feed(b, msgs)
    _feed(d, msgs)
    assert b.running is True
    assert d.locked is False


def test_scenario_away_locks_door_and_cuts_consumers() -> None:
    s = HouseState()
    SCENARIOS["Plecat de acasă"](s)
    d, p = DoorController(), PanelController()
    msgs = messages_for(s, PublishSettings(), T)
    _feed(d, msgs)
    _feed(p, msgs)
    assert d.locked is True
    # Se taie tot ce e pornit și neesențial (televizorul); frigiderul rămâne.
    assert {slug for slug, c in p.consumers.items() if not c.conectat} == {"tv"}
    assert p.total_load_w() == 150


def test_scenario_overload_trips_panel() -> None:
    s = HouseState()
    SCENARIOS["Suprasarcină"](s)
    p = PanelController()
    _feed(p, messages_for(s, PublishSettings(), T))
    assert p.total_load_w() <= 3500
    assert p.consumers["fier_de_calcat"].conectat is False


# ---- achiziție aleatoare (modul Simulare) -----------------------------------------------
def test_acquire_stays_in_measurement_domain() -> None:
    rng = random.Random(1)
    s = HouseState()
    for _ in range(2000):
        acquire(s, rng)
        assert SIM_AMBIENT_RANGE[0] <= s.temp_ambient <= SIM_AMBIENT_RANGE[1]
        assert SIM_WATER_RANGE[0] <= s.temp_water <= SIM_WATER_RANGE[1]
        assert s.consumers["frigider"] is True


def test_acquire_changes_values_in_small_steps() -> None:
    rng = random.Random(2)
    s = HouseState()
    seen_amb, seen_door, seen_consumers = set(), set(), set()
    for _ in range(300):
        before = (s.temp_ambient, s.temp_water)
        acquire(s, rng)
        assert abs(s.temp_ambient - before[0]) <= 1.5 + 1e-9
        assert abs(s.temp_water - before[1]) <= 4.0 + 1e-9
        seen_amb.add(s.temp_ambient)
        seen_door.add(s.door_open)
        seen_consumers.add(tuple(sorted(s.consumers.items())))
    assert len(seen_amb) > 50  # chiar se schimbă
    assert seen_door == {True, False}
    assert len(seen_consumers) > 5


def test_acquire_is_deterministic_with_seed() -> None:
    a, b = HouseState(), HouseState()
    ra, rb = random.Random(42), random.Random(42)
    for _ in range(50):
        acquire(a, ra)
        acquire(b, rb)
    assert a == b


def test_acquire_brings_out_of_range_values_back_into_domain() -> None:
    s = HouseState(temp_ambient=55.0, temp_water=99.0)
    acquire(s, random.Random(3))
    assert s.temp_ambient <= SIM_AMBIENT_RANGE[1]
    assert s.temp_water <= SIM_WATER_RANGE[1]


def test_random_data_drives_subscribers_without_errors() -> None:
    """O oră de date aleatoare (720 de cicluri) prin logica celor 3 subscriberi."""
    rng = random.Random(7)
    s = HouseState()
    d, p, b = DoorController(), PanelController(), BoilerController()
    now = 0.0
    for _ in range(720):
        acquire(s, rng)
        msgs = messages_for(s, PublishSettings(), T)
        for ctrl in (d, p, b):
            _feed(ctrl, msgs, now)
        d.tick(now)
        b.tick(now)
        assert p.total_load_w() <= p.max_power_w  # tabloul ține mereu sarcina sub limită
        now += 5.0
    assert b.ambient is not None and b.water is not None
