"""Clientul MQTT comun tuturor aplicațiilor.

- Conectarea este NEBLOCANTĂ (connect_async + thread-ul de rețea paho), ca GUI-ul să nu
  înghețe dacă brokerul nu răspunde.
- Reconectare automată (1–5 s) și re-abonare la fiecare (re)conectare.
- Evenimentul „connected” vine abia după ce brokerul confirmă abonările (SUBACK), deci
  din acel moment nu se mai pierde niciun mesaj publicat de altcineva.
- Thread-ul paho NU atinge GUI-ul: evenimentele intră într-o coadă golită cu `poll()`
  din thread-ul GUI (prin `after()`).
"""

from __future__ import annotations

import logging
import queue
import threading
import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Literal

import paho.mqtt.client as mqtt
from paho.mqtt.enums import CallbackAPIVersion

from casa_sigura.common.config import BrokerSettings

EventKind = Literal["connected", "disconnected", "message", "error"]

KEEPALIVE_S = 10
log = logging.getLogger("casa_sigura.mqtt")
CONNECT_TIMEOUT_S = 3.0


@dataclass(frozen=True)
class LinkEvent:
    kind: EventKind
    topic: str = ""
    payload: bytes = b""
    detail: str = ""


class MqttLink:
    def __init__(self, role: str) -> None:
        self.role = role
        self._client: mqtt.Client | None = None
        self._events: queue.Queue[LinkEvent] = queue.Queue()
        self._subscriptions: list[str] = []
        self._sub_qos = 1
        self._sub_mid: int | None = None
        self._connected = threading.Event()
        self._lock = threading.Lock()
        self.settings: BrokerSettings | None = None

    @property
    def connected(self) -> bool:
        return self._connected.is_set()

    @property
    def active(self) -> bool:
        """True dacă există o conexiune pornită (chiar dacă încă se reconectează)."""
        return self._client is not None

    def connect(
        self,
        settings: BrokerSettings,
        subscriptions: Sequence[str] = (),
        will: tuple[str, bytes] | None = None,
        sub_qos: int = 1,
    ) -> None:
        self.disconnect()
        client = mqtt.Client(
            callback_api_version=CallbackAPIVersion.VERSION2,
            client_id=f"{self.role}-{uuid.uuid4().hex[:8]}",
            clean_session=True,
        )
        client.reconnect_delay_set(min_delay=1, max_delay=5)
        # O excepție într-un callback e scrisă în log și NU oprește thread-ul de rețea.
        client.suppress_exceptions = True
        client.enable_logger(log.getChild(self.role))
        client.connect_timeout = CONNECT_TIMEOUT_S
        if will is not None:
            client.will_set(will[0], will[1], qos=1, retain=True)
        client.on_connect = self._on_connect
        client.on_disconnect = self._on_disconnect
        client.on_message = self._on_message
        client.on_connect_fail = self._on_connect_fail
        client.on_subscribe = self._on_subscribe
        with self._lock:
            self._client = client
            self._subscriptions = list(subscriptions)
            self._sub_qos = sub_qos
            self.settings = settings
        client.connect_async(settings.host, settings.port, keepalive=KEEPALIVE_S)
        client.loop_start()

    def disconnect(self) -> None:
        with self._lock:
            client, self._client = self._client, None
        if client is None:
            return
        was_connected = self.connected
        self._connected.clear()
        try:
            client.disconnect()
        finally:
            if was_connected:
                client.loop_stop()
            else:
                # Thread-ul paho poate fi blocat într-o încercare de conectare (IP greșit);
                # nu ținem GUI-ul după el. Callback-urile lui întârziate sunt ignorate
                # (vezi _is_current).
                threading.Thread(target=client.loop_stop, daemon=True).start()
        if was_connected:
            self._events.put(LinkEvent("disconnected", detail="deconectat de utilizator"))

    def publish(
        self,
        topic: str,
        payload: bytes,
        qos: int = 1,
        retain: bool = False,
        wait_s: float = 0.0,
    ) -> bool:
        """Publică; întoarce False dacă nu suntem conectați. `wait_s` > 0 așteaptă confirmarea."""
        client = self._client
        if client is None or not self.connected:
            return False
        info = client.publish(topic, payload, qos=qos, retain=retain)
        if info.rc != mqtt.MQTT_ERR_SUCCESS:
            return False
        if wait_s > 0:
            try:
                info.wait_for_publish(timeout=wait_s)
            except (RuntimeError, ValueError):
                return False
            return info.is_published()
        return True

    def poll(self) -> list[LinkEvent]:
        events: list[LinkEvent] = []
        while True:
            try:
                events.append(self._events.get_nowait())
            except queue.Empty:
                return events

    # ---- callback-uri (rulează în thread-ul paho) ------------------------------------
    def _is_current(self, client: mqtt.Client) -> bool:
        return client is self._client

    def _on_connect(
        self, client: mqtt.Client, userdata: Any, flags: Any, reason_code: Any, properties: Any
    ) -> None:
        if not self._is_current(client):
            return
        if reason_code.is_failure:
            detail = f"Brokerul a refuzat conexiunea: {reason_code}"
            self._events.put(LinkEvent("error", detail=detail))
            return
        self._connected.set()
        if not self._subscriptions:
            self._events.put(LinkEvent("connected"))
            return
        # Un singur SUBSCRIBE pentru toate topicurile; „connected” se anunță la SUBACK.
        result, mid = client.subscribe([(t, self._sub_qos) for t in self._subscriptions])
        if result != mqtt.MQTT_ERR_SUCCESS:
            self._events.put(LinkEvent("error", detail=f"Abonarea a eșuat (cod {result})"))
            return
        self._sub_mid = mid

    def _on_subscribe(
        self, client: mqtt.Client, userdata: Any, mid: int, reason_codes: Any, properties: Any
    ) -> None:
        if not self._is_current(client) or mid != self._sub_mid:
            return
        self._sub_mid = None
        refused = [str(rc) for rc in reason_codes if rc.is_failure]
        if refused:
            detail = f"Brokerul a refuzat abonarea: {', '.join(refused)}"
            self._events.put(LinkEvent("error", detail=detail))
        self._events.put(LinkEvent("connected"))

    def _on_disconnect(
        self, client: mqtt.Client, userdata: Any, flags: Any, reason_code: Any, properties: Any
    ) -> None:
        if not self._is_current(client):
            return
        self._connected.clear()
        self._events.put(LinkEvent("disconnected", detail="conexiune pierdută — reîncerc…"))

    def _on_connect_fail(self, client: mqtt.Client, userdata: Any) -> None:
        if not self._is_current(client):
            return
        s = self.settings
        where = f"{s.host}:{s.port}" if s else "broker"
        self._events.put(LinkEvent("error", detail=f"Nu mă pot conecta la {where} — reîncerc…"))

    def _on_message(self, client: mqtt.Client, userdata: Any, message: mqtt.MQTTMessage) -> None:
        if not self._is_current(client):
            return
        self._events.put(LinkEvent("message", topic=message.topic, payload=bytes(message.payload)))
