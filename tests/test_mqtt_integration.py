import subprocess
import sys
import time
from collections.abc import Iterator

import pytest

from casa_sigura.common.config import BrokerSettings
from casa_sigura.common.messages import STATUS_OFFLINE, STATUS_ONLINE
from casa_sigura.common.mqtt_link import MqttLink
from tests.conftest import Broker, free_port, wait_for

pytestmark = pytest.mark.broker


@pytest.fixture
def links() -> Iterator[list[MqttLink]]:
    created: list[MqttLink] = []
    yield created
    for link in created:
        link.disconnect()


def _link(links: list[MqttLink], role: str) -> MqttLink:
    link = MqttLink(role)
    links.append(link)
    return link


def is_connected(ev) -> bool:  # type: ignore[no-untyped-def]
    return ev.kind == "connected"


def test_publish_and_receive(broker: Broker, links: list[MqttLink]) -> None:
    sub = _link(links, "sub")
    pub = _link(links, "pub")
    sub.connect(broker.settings, ["test/casa/#"])
    pub.connect(broker.settings)
    wait_for(sub, is_connected)
    wait_for(pub, is_connected)
    assert pub.publish("test/casa/x", b"salut", qos=1)
    events = wait_for(sub, lambda e: e.kind == "message")
    msg = events[-1]
    assert (msg.topic, msg.payload) == ("test/casa/x", b"salut")


def test_publish_when_disconnected_returns_false() -> None:
    assert MqttLink("x").publish("a", b"b") is False


def test_retained_message_for_late_subscriber(broker: Broker, links: list[MqttLink]) -> None:
    pub = _link(links, "pub")
    pub.connect(broker.settings)
    wait_for(pub, is_connected)
    assert pub.publish("test/casa/temperatura/ambient", b"25", retain=True, wait_s=3)
    late = _link(links, "late")
    late.connect(broker.settings, ["test/casa/temperatura/#"])
    events = wait_for(late, lambda e: e.kind == "message")
    assert events[-1].payload == b"25"


def test_last_will_sent_when_publisher_crashes(broker: Broker, links: list[MqttLink]) -> None:
    watcher = _link(links, "watch")
    watcher.connect(broker.settings, ["test/casa/status"])
    wait_for(watcher, is_connected)
    code = f"""
import os, time
from casa_sigura.common.config import BrokerSettings
from casa_sigura.common.mqtt_link import MqttLink
link = MqttLink("crash")
link.connect(BrokerSettings("127.0.0.1", {broker.port}, "test/casa"),
             will=("test/casa/status", b"offline"))
deadline = time.time() + 10
while not link.connected and time.time() < deadline:
    time.sleep(0.05)
link.publish("test/casa/status", b"online", retain=True, wait_s=3)
os._exit(0)  # „crash”: fără DISCONNECT curat
"""
    subprocess.run([sys.executable, "-c", code], check=True, timeout=30)
    payloads = [
        e.payload
        for e in wait_for(
            watcher, lambda e: e.kind == "message" and e.payload == STATUS_OFFLINE, timeout=25
        )
    ]
    assert STATUS_ONLINE in payloads


def test_link_reconnects_and_resubscribes_after_broker_restart(
    broker: Broker, links: list[MqttLink]
) -> None:
    sub = _link(links, "sub")
    sub.connect(broker.settings, ["test/casa/#"])
    wait_for(sub, is_connected)
    broker.stop()
    wait_for(sub, lambda e: e.kind == "disconnected", timeout=15)
    assert sub.connected is False
    broker.start()
    wait_for(sub, is_connected, timeout=20)
    pub = _link(links, "pub")
    pub.connect(broker.settings)
    wait_for(pub, is_connected)
    pub.publish("test/casa/dupa", b"restart")
    events = wait_for(sub, lambda e: e.kind == "message")
    assert events[-1].payload == b"restart"


def test_unreachable_broker_reports_error_without_blocking(links: list[MqttLink]) -> None:
    link = _link(links, "x")
    start = time.monotonic()
    link.connect(BrokerSettings("127.0.0.1", free_port(), "p"))
    assert time.monotonic() - start < 1.0  # nu blochează GUI-ul
    wait_for(link, lambda e: e.kind == "error", timeout=15)
    assert link.connected is False
    assert link.active is True


def test_disconnect_while_connecting_does_not_block(links: list[MqttLink]) -> None:
    """IP greșit (nerutabil) → „Deconectare” sau închiderea ferestrei nu îngheață GUI-ul."""
    link = _link(links, "x")
    link.connect(BrokerSettings("192.0.2.1", 1883, "p"))  # TEST-NET-1, nu răspunde nimeni
    time.sleep(0.5)
    start = time.monotonic()
    link.disconnect()
    assert time.monotonic() - start < 0.5
    assert link.active is False


def test_connected_event_comes_after_subscriptions_are_active(
    broker: Broker, links: list[MqttLink]
) -> None:
    """Imediat după „connected”, un mesaj publicat de altcineva trebuie să ajungă (fără retain)."""
    pub = _link(links, "pub")
    pub.connect(broker.settings)
    wait_for(pub, is_connected)
    for i in range(5):
        sub = _link(links, f"sub{i}")
        sub.connect(broker.settings, ["test/race/#", "test/alt/+"])
        wait_for(sub, is_connected)
        assert pub.publish("test/race/x", str(i).encode(), qos=1)
        events = wait_for(sub, lambda e: e.kind == "message", timeout=5)
        assert events[-1].payload == str(i).encode()
        sub.disconnect()


def test_unknown_host_reports_error(links: list[MqttLink]) -> None:
    link = _link(links, "x")
    start = time.monotonic()
    link.connect(BrokerSettings("host-inexistent.invalid", 1883, "p"))
    assert time.monotonic() - start < 1.0
    wait_for(link, lambda e: e.kind == "error", timeout=20)


def test_disconnect_is_idempotent(broker: Broker) -> None:
    link = MqttLink("x")
    link.disconnect()
    link.connect(broker.settings)
    wait_for(link, is_connected)
    link.disconnect()
    link.disconnect()
    assert link.connected is False and link.active is False
