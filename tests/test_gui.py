"""Teste pe ferestrele reale (CustomTkinter) + broker Mosquitto real.

Se sar automat dacă nu există afișaj grafic (ex. server fără ecran; în CI pe Linux se
folosește xvfb).
"""

from __future__ import annotations

import gc
import json
import random
import subprocess
import sys
import threading
import time
from collections.abc import Callable, Iterator
from pathlib import Path

import customtkinter as ctk
import pytest

from casa_sigura.common.config import BrokerSettings
from casa_sigura.common.gui import GREEN, ORANGE, RED, BaseApp
from casa_sigura.common.messages import STATUS_OFFLINE, STATUS_ONLINE, encode_reading
from casa_sigura.common.mqtt_link import LinkEvent, MqttLink
from casa_sigura.common.topics import Topics
from casa_sigura.common.widgets import BarGraph, Led, StateIcon, Waveform, resolve
from casa_sigura.launcher import APPS, Launcher, command_for
from casa_sigura.publisher.app import CasaApp
from casa_sigura.publisher.model import SCENARIOS, HouseState, PublishSettings, messages_for
from casa_sigura.subscribers.centrala.app import CentralaApp
from casa_sigura.subscribers.centrala.logic import BoilerController
from casa_sigura.subscribers.tablou.app import TablouApp
from casa_sigura.subscribers.tablou.logic import PanelController
from casa_sigura.subscribers.usa.app import UsaApp
from casa_sigura.subscribers.usa.logic import DoorController
from tests.conftest import Broker, drain, wait_for


def _display_available() -> bool:
    """Verificare într-un proces separat: un `tk.Tk()` creat și distrus în procesul de test
    face Tk 9.1 pe macOS să crape la următorul `CTk()` (bug Tk, nu al aplicației)."""
    probe = "import tkinter; r = tkinter.Tk(); r.destroy()"
    try:
        result = subprocess.run([sys.executable, "-c", probe], capture_output=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return False
    return result.returncode == 0


pytestmark = [
    pytest.mark.gui,
    pytest.mark.skipif(not _display_available(), reason="fără afișaj grafic"),
]

APP_CLASSES: list[type[BaseApp]] = [CasaApp, UsaApp, TablouApp, CentralaApp]


def pump(app: BaseApp, until: Callable[[], bool] | None = None, timeout: float = 8.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        app.update()
        if until is not None and until():
            return
        time.sleep(0.02)
    if until is not None:
        raise AssertionError("Condiția GUI nu s-a îndeplinit la timp.\n" + app.log.text())


@pytest.fixture(autouse=True)
def collect_tk_garbage_on_main_thread() -> Iterator[None]:
    """După fiecare test (deci după ce `opened`/`links` au închis tot), colectează gunoiul
    ferestrelor închise AICI, pe thread-ul Tcl.

    Altfel GC-ul pornește când vrea, pe orice thread care alocă, inclusiv pe thread-ul
    paho al unui `MqttLink` din testul următor. Acolo `tkinter.font.Font.__del__` (și
    `Variable.__del__`) apelează Tcl dintr-un thread străin, iar `_tkinter` așteaptă până
    la 1 s ca interpretorul să intre în `mainloop()` — ceea ce nu se întâmplă niciodată
    (testele folosesc `update()`, iar fereastra e deja distrusă). Cu zeci de fonturi,
    clientul MQTT nu mai citea mesaje mai bine de 8 s și testele cu broker picau aleatoriu.
    Aplicațiile reale au o singură fereastră pe proces, cu `mainloop()`, deci nu sunt afectate.
    """
    yield
    gc.collect()


@pytest.fixture
def settings_path(tmp_path: Path) -> Path:
    return tmp_path / "settings.json"


@pytest.fixture
def opened() -> Iterator[list[BaseApp]]:
    apps: list[BaseApp] = []
    yield apps
    for app in apps:
        if not app._closing:
            app.on_close()


@pytest.fixture
def links() -> Iterator[list[MqttLink]]:
    created: list[MqttLink] = []
    yield created
    for link in created:
        link.disconnect()


def connect_app(app: BaseApp) -> None:
    app.conn.toggle()
    pump(app, lambda: app.conn.link_state == "connected")
    assert app.link.connected


def external(links: list[MqttLink], broker: Broker, subs: list[str]) -> MqttLink:
    link = MqttLink("test")
    links.append(link)
    link.connect(broker.settings, subs)
    wait_for(link, lambda e: e.kind == "connected")
    return link


def assert_no_internal_errors(app: BaseApp) -> None:
    assert "Eroare internă" not in app.log.text()


# ---- construire ---------------------------------------------------------------------------
@pytest.mark.parametrize("cls", APP_CLASSES)
def test_window_builds_and_closes(cls: type[BaseApp], settings_path: Path) -> None:
    app = cls(settings=BrokerSettings(), settings_path=settings_path)
    pump(app, timeout=0.3)
    assert app.conn.link_state == "disconnected"
    app.on_close()
    app.on_close()  # a doua închidere nu trebuie să arunce


def test_launcher_builds_and_commands_are_valid() -> None:
    launcher = Launcher()
    launcher.update()
    launcher.destroy()
    assert len(APPS) == 4
    for _, module, _ in APPS:
        cmd = command_for(module)
        assert cmd[1:] == ["-m", module]


def test_closed_windows_leave_no_tk_garbage_for_other_threads() -> None:
    """Regresie T-018. Testele de mai sus au închis 5 ferestre. Dacă obiectele lor Tk
    (fonturi CTk) ar rămâne de colectat, GC-ul le-ar putea finaliza pe un thread paho:
    `Font.__del__` apelează Tcl dintr-un thread străin, iar `_tkinter` așteaptă ~1 s
    `mainloop()` pentru fiecare font. Clientul MQTT stătea astfel blocat zeci de secunde."""
    took: list[float] = []

    def collect() -> None:
        start = time.monotonic()
        gc.collect()
        took.append(time.monotonic() - start)

    worker = threading.Thread(target=collect, daemon=True)
    worker.start()
    worker.join(timeout=2)
    assert took and took[0] < 0.5, "GC pe alt thread blocat de finalizatori Tk"


def test_settings_loaded_from_file(settings_path: Path) -> None:
    settings_path.write_text(
        json.dumps({"host": "10.1.2.3", "port": 1884, "prefix": "echipa/x"}), encoding="utf-8"
    )
    app = UsaApp(settings_path=settings_path)
    try:
        assert app.conn.host.get() == "10.1.2.3"
        assert app.conn.port.get() == "1884"
        assert app.topics.prefix == "echipa/x"
    finally:
        app.on_close()


@pytest.mark.parametrize(
    ("field", "value", "fragment"),
    [
        ("port", "abc", "Port"),
        ("host", "", "Host"),
        ("prefix", "a/#", "Prefix"),
    ],
)
def test_invalid_connection_fields_show_error(
    field: str, value: str, fragment: str, settings_path: Path
) -> None:
    app = CentralaApp(settings=BrokerSettings(), settings_path=settings_path)
    try:
        entry = getattr(app.conn, field)
        entry.delete(0, "end")
        entry.insert(0, value)
        app.conn.toggle()
        assert app.conn.link_state == "error"
        assert fragment in str(app.conn.status.cget("text"))
        assert app.link.active is False
    finally:
        app.on_close()


def test_invalid_threshold_shows_error_and_keeps_value(settings_path: Path) -> None:
    app = CentralaApp(settings=BrokerSettings(), settings_path=settings_path)
    try:
        app.form.fields["amb_max"].set("abc")
        app.form.apply()
        assert "număr" in str(app.form.error.cget("text"))
        assert app.ctrl.amb_max == 30.0
        app.form.fields["amb_max"].set("27,5")
        app.form.apply()
        assert app.form.error.cget("text") == ""
        assert app.ctrl.amb_max == 27.5
        assert app.chart.thresholds["max ambient"][0] == 27.5  # linia punctată s-a mutat
    finally:
        app.on_close()


def test_unreachable_broker_does_not_freeze_gui(settings_path: Path) -> None:
    from tests.conftest import free_port

    app = UsaApp(
        settings=BrokerSettings("127.0.0.1", free_port(), "p"), settings_path=settings_path
    )
    try:
        start = time.monotonic()
        app.conn.toggle()
        assert time.monotonic() - start < 1.0
        pump(app, lambda: app.conn.link_state == "error", timeout=15)
        assert "reîncerc" in str(app.conn.status.cget("text"))
        app.conn.toggle()  # „Deconectare” oprește reîncercările
        assert app.conn.link_state == "disconnected" and app.link.active is False
    finally:
        app.on_close()


# ---- elemente grafice (LED, bargraf, waveform, pictograme) ----------------------------------
def test_widgets_draw_and_change_with_state(settings_path: Path) -> None:
    app = UsaApp(settings_path=settings_path)
    try:
        host = ctk.CTkFrame(app)
        host.grid(row=9, column=0, sticky="nsew")
        led = Led(host, "Test", GREEN)
        led.pack()
        assert led.lit is False and led.fill_color != resolve(GREEN)
        led.set(True)
        assert led.fill_color == resolve(GREEN)
        assert led.canvas.itemcget(led.dot, "fill") == resolve(GREEN)
        led.set(True, RED)
        assert led.canvas.itemcget(led.dot, "fill") == resolve(RED)

        bar = BarGraph(host)
        bar.pack(fill="x")
        app.update()
        bar.set(2850, 3500, ORANGE)
        assert bar.fraction == pytest.approx(2850 / 3500)
        assert "2850 W din 3500 W" in str(bar.caption.cget("text"))
        assert len(bar.canvas.find_all()) == 3  # fundal, bară, limită
        bar.set(0, 3500, GREEN)
        assert len(bar.canvas.find_all()) == 2  # fără bară la 0 W

        wave = Waveform(host, "Temperaturi", window_s=60)
        wave.pack(fill="x")
        wave.add_series("Ambient", GREEN)
        wave.set_threshold("max", 30, RED)
        for i in range(10):
            wave.add("Ambient", 100.0 + i * 5, 20.0 + i)
        app.update()
        wave.redraw(145.0)
        assert wave.drawn["Ambient"] == 10
        wave.redraw(200.0)  # rămân doar punctele din ultimele 60 s (t = 140 și 145)
        assert wave.drawn["Ambient"] == 2

        icon = StateIcon(host)
        icon.pack()
        for kind in StateIcon.KINDS:
            icon.show(kind, GREEN)
            assert icon.kind == kind and icon.canvas.find_all()
        with pytest.raises(ValueError):
            icon.show("nimic", GREEN)
        app.update()
    finally:
        app.on_close()


# ---- publisher ------------------------------------------------------------------------------
def test_late_connected_event_after_disconnect_is_ignored(settings_path: Path) -> None:
    app = UsaApp(settings_path=settings_path)
    try:
        assert app.link.active is False
        app._handle_link_event(LinkEvent("connected"))
        assert app.conn.link_state == "disconnected"
    finally:
        app.on_close()


@pytest.mark.broker
def test_publisher_publishes_status_initial_state_and_scenario(
    broker: Broker, settings_path: Path, opened: list[BaseApp], links: list[MqttLink]
) -> None:
    t = Topics(broker.settings.prefix)
    watcher = external(links, broker, [t.all_wildcard])
    app = CasaApp(settings=broker.settings, settings_path=settings_path)
    opened.append(app)
    connect_app(app)
    seen: dict[str, bytes] = {}

    def collect(ev: LinkEvent) -> bool:
        if ev.kind == "message":
            seen[ev.topic] = ev.payload
        return len(seen) >= 10  # status + 4 senzori + 5 consumatori

    wait_for(watcher, collect, pump=app.update)
    assert seen[t.status] == STATUS_ONLINE
    assert json.loads(seen[t.ambient])["valoare"] == 22.0

    app.scenario_buttons["Supraîncălzire"].invoke()
    wait_for(
        watcher,
        lambda e: (
            e.kind == "message"
            and e.topic == t.apa_calda
            and json.loads(e.payload)["valoare"] == 85.0
        ),
        pump=app.update,
    )
    assert app.water_slider.get() == pytest.approx(85.0)
    assert_no_internal_errors(app)


@pytest.mark.broker
def test_publisher_simulation_mode_publishes_new_random_values(
    broker: Broker, settings_path: Path, opened: list[BaseApp], links: list[MqttLink]
) -> None:
    t = Topics(broker.settings.prefix)
    app = CasaApp(settings=broker.settings, settings_path=settings_path)
    opened.append(app)
    assert app.mode == "Simulare"  # modul implicit
    app.rng = random.Random(5)
    app.set_interval(1)
    connect_app(app)
    watcher = external(links, broker, [t.ambient])
    values: list[float] = []

    def collect(ev: LinkEvent) -> bool:
        if ev.kind == "message":
            values.append(json.loads(ev.payload)["valoare"])
        return len(values) >= 4

    wait_for(watcher, collect, pump=app.update, timeout=12)
    assert len(set(values[1:])) >= 2  # după valoarea retained, vin citiri noi, diferite
    # interfața arată valoarea nouă (sliderul are pas de 0,5 °C, eticheta e exactă)
    assert f"{app.house.temp_ambient:.1f} °C" in str(app.amb_label.cget("text"))
    assert app.amb_slider.get() == pytest.approx(app.house.temp_ambient, abs=0.5)
    assert_no_internal_errors(app)


@pytest.mark.broker
def test_publisher_manual_mode_publishes_only_on_request(
    broker: Broker, settings_path: Path, opened: list[BaseApp], links: list[MqttLink]
) -> None:
    t = Topics(broker.settings.prefix)
    app = CasaApp(settings=broker.settings, settings_path=settings_path)
    opened.append(app)
    app.set_interval(1)
    connect_app(app)
    app.mode_button.set("Manual")
    app.set_mode("Manual")
    pump(app, timeout=0.3)
    watcher = external(links, broker, [t.all_wildcard])
    wait_for(watcher, lambda e: e.kind == "message", pump=app.update)  # valorile retained
    pump(app, timeout=0.5)
    drain(watcher)
    before = (app.house.temp_ambient, app.house.temp_water)
    app.rng = random.Random(9)
    app.acquire_button.invoke()  # citire nouă, fără publicare
    app.set_ambient(33.3)  # schimbare manuală, fără publicare
    pump(app, timeout=2.5)  # peste două intervale: nimic periodic
    assert [e for e in drain(watcher) if e.kind == "message"] == []
    assert (app.house.temp_ambient, app.house.temp_water) != before
    app.publish_button.invoke()
    wait_for(
        watcher,
        lambda e: (
            e.kind == "message"
            and e.topic == t.ambient
            and json.loads(e.payload)["valoare"] == 33.3
        ),
        pump=app.update,
    )
    assert "Achiziție nouă" in app.log.text()
    pump(app, timeout=0.3)
    drain(watcher)
    app.apply_scenario("Supraîncălzire")  # în Manual, scenariul doar setează valorile
    assert app.mode == "Manual"
    app.conn.toggle()  # deconectare
    pump(app, lambda: app.conn.link_state == "disconnected")
    connect_app(app)  # la reconectare pleacă doar statusul
    pump(app, timeout=1.0)
    topics = {e.topic for e in drain(watcher) if e.kind == "message"}
    assert topics <= {t.status}, topics
    assert_no_internal_errors(app)


def test_publisher_scenario_in_simulation_switches_to_loop(settings_path: Path) -> None:
    app = CasaApp(settings_path=settings_path)
    try:
        assert app.mode == "Simulare"
        app.apply_scenario("Supraîncălzire")
        assert app.mode == "Buclă"
        assert app.house.temp_ambient == 35.0
        app.set_mode("Manual")
        app.apply_scenario("Normal")
        assert app.mode == "Manual"  # din Manual nu se schimbă modul
        with pytest.raises(ValueError):
            app.set_mode("Altceva")
    finally:
        app.on_close()


@pytest.mark.broker
def test_publisher_slider_changes_are_debounced(
    broker: Broker, settings_path: Path, opened: list[BaseApp], links: list[MqttLink]
) -> None:
    t = Topics(broker.settings.prefix)
    app = CasaApp(settings=broker.settings, settings_path=settings_path)
    opened.append(app)
    connect_app(app)
    pump(app, timeout=0.5)
    watcher = external(links, broker, [t.ambient])
    wait_for(watcher, lambda e: e.kind == "message", pump=app.update)  # valoarea retained
    for value in (23.0, 24.0, 25.0, 26.5):
        app.set_ambient(value)
    pump(app, timeout=0.8)
    values = [json.loads(e.payload)["valoare"] for e in drain(watcher) if e.kind == "message"]
    assert values == [26.5]


@pytest.mark.broker
def test_publisher_respects_inactive_sensor_and_qos_retain(
    broker: Broker, settings_path: Path, opened: list[BaseApp], links: list[MqttLink]
) -> None:
    t = Topics(broker.settings.prefix)
    app = CasaApp(settings=broker.settings, settings_path=settings_path)
    opened.append(app)
    connect_app(app)
    app.active_boxes["usa"].toggle()  # dezactivează senzorul ușii
    assert "usa" not in app.pub.active
    app.qos_button.set("0")
    app.set_qos(0)
    pump(app, timeout=0.3)
    watcher = external(links, broker, [t.all_wildcard])
    wait_for(watcher, lambda e: e.kind == "message", pump=app.update)
    drain(watcher)
    app.set_door(True)
    app.publish_all("test")
    pump(app, timeout=0.8)
    # Valoarea retained de la conectare („inchisa”) poate sosi târziu; contează doar că
    # starea nouă („deschisa”) NU a fost publicată cu senzorul dezactivat.
    door_values = [
        json.loads(e.payload)["valoare"]
        for e in drain(watcher)
        if e.kind == "message" and e.topic == t.usa
    ]
    assert "deschisa" not in door_values


@pytest.mark.broker
def test_publisher_gui_close_publishes_offline(
    broker: Broker, settings_path: Path, links: list[MqttLink]
) -> None:
    t = Topics(broker.settings.prefix)
    app = CasaApp(settings=broker.settings, settings_path=settings_path)
    connect_app(app)
    watcher = external(links, broker, [t.status])
    wait_for(watcher, lambda e: e.kind == "message" and e.payload == STATUS_ONLINE)
    app.on_close()  # închiderea normală a ferestrei
    wait_for(watcher, lambda e: e.kind == "message" and e.payload == STATUS_OFFLINE)


@pytest.mark.broker
def test_publisher_drives_all_three_controllers_end_to_end(
    broker: Broker, settings_path: Path, opened: list[BaseApp], links: list[MqttLink]
) -> None:
    """Casa (GUI real) → broker → logica celor 3 subscriberi."""
    t = Topics(broker.settings.prefix)
    door, panel, boiler = DoorController(), PanelController(), BoilerController()
    sub = external(links, broker, [t.all_wildcard])
    app = CasaApp(settings=broker.settings, settings_path=settings_path)
    opened.append(app)
    connect_app(app)
    panel_log: list[str] = []

    def feed_until(cond: Callable[[], bool]) -> None:
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline and not cond():
            app.update()
            for ev in drain(sub):
                if ev.kind == "message":
                    now = time.monotonic()
                    door.handle_message(t, ev.topic, ev.payload, now)
                    boiler.handle_message(t, ev.topic, ev.payload, now)
                    panel_log.extend(
                        e.text for e in panel.handle_message(t, ev.topic, ev.payload, now)
                    )
            time.sleep(0.02)
        assert cond()

    feed_until(lambda: boiler.running and len(panel.consumers) == 5)
    app.apply_scenario("Supraîncălzire")
    feed_until(lambda: not boiler.running)
    app.apply_scenario("Normal")
    feed_until(lambda: boiler.running)
    app.apply_scenario("Plecat de acasă")
    feed_until(lambda: door.locked and not panel.consumers["tv"].conectat)
    app.apply_scenario("Normal")
    door.unlock_manual(time.monotonic())
    app.apply_scenario("Suprasarcină")
    # Ordinea din README: fierul trebuie tăiat de SUPRASARCINĂ, nu rămas tăiat de la „Plecat”.
    feed_until(
        lambda: not panel.consumers["fier_de_calcat"].conectat and panel.total_load_w() == 2850
    )
    assert any("Fier de călcat" in x and "suprasarcină" in x for x in panel_log), panel_log


# ---- subscriberi --------------------------------------------------------------------------
def _publish_state(link: MqttLink, t: Topics, state: HouseState) -> None:
    for m in messages_for(state, PublishSettings(), t):
        assert link.publish(m.topic, m.payload, qos=1, retain=False)


@pytest.mark.broker
def test_usa_gui_locks_when_nobody_home(
    broker: Broker, settings_path: Path, opened: list[BaseApp], links: list[MqttLink]
) -> None:
    t = Topics(broker.settings.prefix)
    app = UsaApp(settings=broker.settings, settings_path=settings_path)
    opened.append(app)
    connect_app(app)
    pub = external(links, broker, [])
    state = HouseState()
    _publish_state(pub, t, state)
    pump(app, lambda: "DESCUIATĂ" in app.indicator.text)
    assert app.icon.kind == "lock_open"
    assert not app.led_locked.lit
    SCENARIOS["Plecat de acasă"](state)
    _publish_state(pub, t, state)
    pump(app, lambda: "ÎNCUIATĂ" in app.indicator.text)
    assert (app.icon.kind, app.icon.color) == ("lock_closed", GREEN)
    assert app.led_locked.lit and not app.led_open.lit and not app.led_alarm.lit
    pub.publish(t.status, STATUS_OFFLINE)
    pump(app, lambda: "DECONECTATĂ" in str(app.house_label.cget("text")))
    assert app.house_led.lit and app.house_led.on_color == RED
    pub.publish(t.usa, b"{gunoi")
    pump(app, lambda: "Mesaj invalid" in app.log.text())
    assert "ÎNCUIATĂ" in app.indicator.text
    assert_no_internal_errors(app)


@pytest.mark.broker
def test_usa_gui_alarm_when_door_left_open(
    broker: Broker, settings_path: Path, opened: list[BaseApp], links: list[MqttLink]
) -> None:
    t = Topics(broker.settings.prefix)
    app = UsaApp(settings=broker.settings, settings_path=settings_path)
    opened.append(app)
    app.form.fields["alarm_s"].set("5")
    app.form.apply()
    connect_app(app)
    pub = external(links, broker, [])
    pub.publish(t.usa, encode_reading("deschisa"))
    pump(app, lambda: "DESCHISĂ" in app.indicator.text)
    assert app.icon.kind == "door_open" and app.led_open.lit
    pump(app, lambda: "ALARMĂ" in str(app.alarm_label.cget("text")), timeout=10)
    assert app.led_alarm.lit
    pub.publish(t.usa, encode_reading("inchisa"))
    pump(app, lambda: "ÎNCUIATĂ" in app.indicator.text)
    assert app.alarm_label.cget("text") == ""
    assert not app.led_alarm.lit and app.led_locked.lit


@pytest.mark.broker
def test_tablou_gui_cuts_on_overload_and_reconnects(
    broker: Broker, settings_path: Path, opened: list[BaseApp], links: list[MqttLink]
) -> None:
    t = Topics(broker.settings.prefix)
    app = TablouApp(settings=broker.settings, settings_path=settings_path)
    opened.append(app)
    connect_app(app)
    pub = external(links, broker, [])
    state = HouseState()
    SCENARIOS["Suprasarcină"](state)
    _publish_state(pub, t, state)
    pump(
        app,
        lambda: (
            len(app.rows) == 5
            and "DECONECTAT" in str(app.rows["fier_de_calcat"].relay.label.cget("text"))
        ),
    )
    relay = app.rows["fier_de_calcat"].relay
    assert relay.lit and relay.on_color == RED
    assert app.rows["aragaz"].house.lit  # pornit în casă
    assert app.bar.value == app.ctrl.total_load_w()
    assert app.bar.maximum == app.ctrl.max_power_w
    assert app.led_overload.lit == (app.ctrl.total_load_w() > app.ctrl.max_power_w)
    assert str(app.rows["fier_de_calcat"].button.cget("state")) == "normal"
    app.rows["fier_de_calcat"].button.invoke()  # refuzat: ar depăși limita
    assert app.ctrl.consumers["fier_de_calcat"].conectat is False
    state.consumers["aragaz"] = False
    state.consumers["aer_conditionat"] = False
    _publish_state(pub, t, state)
    pump(app, lambda: app.ctrl.total_load_w() == 150)
    app.rows["fier_de_calcat"].button.invoke()
    assert app.ctrl.consumers["fier_de_calcat"].conectat is True
    pump(app, timeout=0.2)
    assert app.rows["fier_de_calcat"].relay.label.cget("text") == "CONECTAT"
    assert app.rows["fier_de_calcat"].relay.on_color == GREEN
    assert not app.rows["aragaz"].house.lit
    assert app.bar.value == app.ctrl.total_load_w() == 2150  # 150 W + fierul reconectat
    assert_no_internal_errors(app)


@pytest.mark.broker
def test_centrala_gui_stops_on_overheat_and_house_offline(
    broker: Broker, settings_path: Path, opened: list[BaseApp], links: list[MqttLink]
) -> None:
    t = Topics(broker.settings.prefix)
    app = CentralaApp(settings=broker.settings, settings_path=settings_path)
    opened.append(app)
    assert "OPRITĂ" in app.indicator.text  # fără date
    assert app.led_missing.lit and app.icon.kind == "flame_off"
    connect_app(app)
    pub = external(links, broker, [])
    pub.publish(t.status, STATUS_ONLINE)
    state = HouseState()
    _publish_state(pub, t, state)
    pump(app, lambda: "PORNITĂ" in app.indicator.text)
    assert app.icon.kind == "flame_on" and app.led_burner.lit
    assert not app.led_missing.lit and not app.led_overheat.lit
    pump(app, lambda: app.chart.drawn.get("Ambient", 0) >= 1)
    assert app.chart.series["Apă caldă"][0].last == state.temp_water
    pub.publish(t.ambient, b'{"valoare": 1.7e308}')  # finit, dar absurd
    pump(app, lambda: "OPRITĂ" in app.indicator.text)
    assert app.led_overheat.lit and app.icon.kind == "flame_off"
    assert app.chart.last["Ambient"] == 150.0  # desenat la marginea graficului
    pub.publish(t.ambient, b'{"valoare": "multe grade"}')
    pump(app, lambda: "Mesaj invalid" in app.log.text())
    assert app.chart.last["Ambient"] == 150.0
    assert_no_internal_errors(app)
    SCENARIOS["Supraîncălzire"](state)
    _publish_state(pub, t, state)
    pump(app, lambda: "OPRITĂ" in app.indicator.text)
    assert "peste" in str(app.reason_label.cget("text"))
    assert app.led_overheat.lit and not app.led_burner.lit
    assert app.chart.drawn["Ambient"] >= 2
    SCENARIOS["Normal"](state)
    _publish_state(pub, t, state)
    pump(app, lambda: "PORNITĂ" in app.indicator.text)
    pub.publish(t.status, STATUS_OFFLINE)
    pump(app, lambda: "OPRITĂ" in app.indicator.text)
    assert "deconectat" in str(app.reason_label.cget("text"))
    assert_no_internal_errors(app)


@pytest.mark.broker
def test_subscriber_gui_recovers_after_broker_restart(
    broker: Broker, settings_path: Path, opened: list[BaseApp], links: list[MqttLink]
) -> None:
    t = Topics(broker.settings.prefix)
    app = CentralaApp(settings=broker.settings, settings_path=settings_path)
    opened.append(app)
    connect_app(app)
    broker.stop()
    pump(app, lambda: app.conn.link_state in ("connecting", "error"), timeout=15)
    broker.start()
    pump(app, lambda: app.conn.link_state == "connected", timeout=20)
    pub = external(links, broker, [])
    _publish_state(pub, t, HouseState())
    pump(app, lambda: "PORNITĂ" in app.indicator.text)


@pytest.mark.broker
def test_subscriber_logs_every_received_message_with_filter(
    broker: Broker, settings_path: Path, opened: list[BaseApp], links: list[MqttLink]
) -> None:
    t = Topics(broker.settings.prefix)
    app = TablouApp(settings=broker.settings, settings_path=settings_path)
    opened.append(app)
    assert app.log.show_messages  # implicit, jurnalul arată fiecare mesaj
    connect_app(app)
    pub = external(links, broker, [])
    pub.publish(t.consum("aragaz"), b'{"pornit": true, "putere_w": 1500, "ts": "x"}')
    pump(app, lambda: "Primit consum/aragaz: pornit, 1500 W" in app.log.text())
    assert app.log.messages_box is not None
    app.log.messages_box.deselect()  # doar evenimente
    pub.publish(t.consum("tv"), b'{"pornit": true, "putere_w": 150}')
    pump(app, lambda: "tv" in app.ctrl.consumers)
    pump(app, timeout=0.3)
    assert "Primit consum/tv" not in app.log.text()
    casa = CasaApp(settings_path=settings_path)
    try:
        assert casa.log.messages_box is None  # publisher-ul nu are filtrul
    finally:
        casa.on_close()
