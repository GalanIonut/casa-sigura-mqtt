from casa_sigura.common.messages import encode_consumer, encode_reading
from casa_sigura.common.topics import Topics
from casa_sigura.subscribers.tablou.logic import PanelController

T = Topics()


def _house(p: PanelController, on: set[str]) -> None:
    for slug, w in [
        ("fier_de_calcat", 2000),
        ("aragaz", 1500),
        ("aer_conditionat", 1200),
        ("tv", 150),
        ("frigider", 150),
    ]:
        p.on_consumer(slug, slug in on, w)


def test_load_counts_only_on_and_connected() -> None:
    p = PanelController()
    p.on_presence(True)
    _house(p, {"tv", "frigider"})
    assert p.total_load_w() == 300


def test_overload_cuts_biggest_first() -> None:
    p = PanelController(max_power_w=3500)
    p.on_presence(True)
    _house(p, {"fier_de_calcat", "aragaz", "aer_conditionat", "frigider"})  # 4850 W
    assert p.consumers["fier_de_calcat"].conectat is False
    assert p.consumers["aragaz"].conectat is True
    assert p.total_load_w() == 2850


def test_overload_cuts_several_until_under_limit() -> None:
    p = PanelController(max_power_w=1000)
    p.on_presence(True)
    _house(p, {"fier_de_calcat", "aragaz", "aer_conditionat", "frigider"})
    assert p.total_load_w() == 150
    assert p.consumers["frigider"].conectat is True


def test_essential_never_cut_and_warns_once() -> None:
    p = PanelController(max_power_w=100)
    p.on_presence(True)
    events = p.on_consumer("frigider", True, 150)
    assert p.consumers["frigider"].conectat is True
    assert any(e.level == "warn" for e in events)
    assert p.on_consumer("frigider", True, 150) == []


def test_nobody_home_cuts_switched_on_non_essential() -> None:
    p = PanelController()
    p.on_presence(True)
    _house(p, {"tv", "frigider", "aragaz"})
    p.on_presence(False)
    cut = {s for s, c in p.consumers.items() if not c.conectat}
    assert cut == {"tv", "aragaz"}  # cele oprite nu au de ce fi tăiate
    assert p.total_load_w() == 150  # rămâne doar frigiderul


def test_switching_on_while_nobody_home_is_cut_immediately() -> None:
    p = PanelController()
    p.on_presence(True)
    _house(p, {"frigider"})
    p.on_presence(False)
    events = p.on_consumer("fier_de_calcat", True, 2000)
    assert p.consumers["fier_de_calcat"].conectat is False
    assert any("nu este nimeni acasă" in e.text for e in events)


def test_demo_order_away_then_overload_still_shows_overload() -> None:
    """Ordinea din README: Plecat de acasă → Normal → Suprasarcină taie fierul (suprasarcină)."""
    p = PanelController(max_power_w=3500)
    p.on_presence(True)
    _house(p, {"tv", "frigider"})  # Normal
    p.on_presence(False)  # Plecat de acasă
    _house(p, {"frigider"})
    p.on_presence(True)  # Normal
    _house(p, {"tv", "frigider"})
    events = p.on_presence(True)
    for slug, w in [("fier_de_calcat", 2000), ("aragaz", 1500), ("aer_conditionat", 1200)]:
        events += p.on_consumer(slug, True, w)  # Suprasarcină
    events += p.on_consumer("tv", False, 150)
    assert p.consumers["fier_de_calcat"].conectat is False
    assert any("suprasarcină" in e.text for e in events)
    assert p.total_load_w() == 2850


def test_manual_reconnect_refused_when_nobody_home() -> None:
    p = PanelController()
    _house(p, {"tv"})
    p.on_presence(False)
    events = p.reconnect("tv")
    assert p.consumers["tv"].conectat is False
    assert events[0].level == "warn"


def test_manual_reconnect_refused_when_it_would_overload() -> None:
    p = PanelController(max_power_w=3500)
    p.on_presence(True)
    _house(p, {"fier_de_calcat", "aragaz", "aer_conditionat", "frigider"})
    events = p.reconnect("fier_de_calcat")
    assert p.consumers["fier_de_calcat"].conectat is False
    assert events[0].level == "warn"


def test_manual_reconnect_allowed_when_cause_gone() -> None:
    p = PanelController(max_power_w=3500)
    p.on_presence(True)
    _house(p, {"fier_de_calcat", "aragaz", "aer_conditionat", "frigider"})
    p.on_consumer("aragaz", False, 1500)
    p.on_consumer("aer_conditionat", False, 1200)
    p.reconnect("fier_de_calcat")
    assert p.consumers["fier_de_calcat"].conectat is True
    assert p.total_load_w() == 2150


def test_auto_reconnect_restores_when_cause_gone() -> None:
    p = PanelController(auto_reconnect=True)
    p.on_presence(True)
    _house(p, {"tv", "frigider"})
    p.on_presence(False)
    assert p.consumers["tv"].conectat is False
    p.on_presence(True)
    assert p.consumers["tv"].conectat is True


def test_without_auto_reconnect_stays_cut() -> None:
    p = PanelController(auto_reconnect=False)
    p.on_presence(True)
    _house(p, {"tv"})
    p.on_presence(False)
    p.on_presence(True)
    assert p.consumers["tv"].conectat is False


def test_lowering_max_power_reevaluates() -> None:
    p = PanelController(max_power_w=5000)
    p.on_presence(True)
    _house(p, {"fier_de_calcat", "aragaz"})
    assert p.total_load_w() == 3500
    p.set_max_power_w(2500)
    assert p.consumers["fier_de_calcat"].conectat is False


def test_marking_essential_protects_from_cut() -> None:
    p = PanelController()
    p.set_essential("tv", True)
    p.on_presence(True)
    _house(p, {"tv"})
    p.on_presence(False)
    assert p.consumers["tv"].conectat is True


def test_panel_repeated_messages_emit_no_events() -> None:
    p = PanelController()
    p.on_presence(True)
    _house(p, {"fier_de_calcat", "aragaz", "aer_conditionat", "frigider"})
    for _ in range(5):
        assert p.on_presence(True) == []
        for slug, w in [
            ("fier_de_calcat", 2000),
            ("aragaz", 1500),
            ("aer_conditionat", 1200),
            ("tv", 150),
            ("frigider", 150),
        ]:
            on = slug != "tv"
            assert p.on_consumer(slug, on, w) == []


def test_handle_message_routes_and_ignores_garbage() -> None:
    p = PanelController()
    p.handle_message(T, T.consum("tv"), encode_consumer(True, 150), now=0)
    p.handle_message(T, T.prezenta, encode_reading(True), now=0)
    assert p.total_load_w() == 150
    events = p.handle_message(T, T.consum("tv"), b'{"pornit": "poate"}', now=0)
    assert [e.level for e in events] == ["warn"]
    assert p.handle_message(T, "altceva", b"x", now=0) == []
