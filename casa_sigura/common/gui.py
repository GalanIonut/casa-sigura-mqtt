"""Componentele GUI comune celor 4 aplicații (CustomTkinter).

`BaseApp` leagă fereastra de `MqttLink`: golește evenimentele MQTT la 100 ms
(în thread-ul GUI) și cheamă `on_tick` o dată pe secundă.
"""

from __future__ import annotations

import contextlib
import functools
import time
import tkinter as tk
import traceback
from collections.abc import Callable, Iterable
from datetime import datetime
from pathlib import Path
from typing import Literal

import customtkinter as ctk

from casa_sigura.common.config import (
    BrokerSettings,
    load_settings,
    parse_number,
    save_settings,
    validate_settings,
)
from casa_sigura.common.events import Event
from casa_sigura.common.messages import describe_message, parse_status_online
from casa_sigura.common.mqtt_link import LinkEvent, MqttLink
from casa_sigura.common.topics import Topics

Color = tuple[str, str]  # (temă luminoasă, temă întunecată)
GREEN: Color = ("#2e7d32", "#43a047")
RED: Color = ("#c62828", "#e53935")
ORANGE: Color = ("#e65100", "#fb8c00")
GREY: Color = ("#757575", "#616161")
BLUE: Color = ("#1565c0", "#1e88e5")

ConnState = Literal["disconnected", "connecting", "connected", "error"]

POLL_MS = 100
TICK_MS = 1000
MAX_LOG_LINES = 400


def fit_geometry(geometry: str, screen_w: int, screen_h: int) -> str:
    """Micșorează „LxH” ca fereastra să încapă pe ecran (bara de titlu + taskbar ≈ 110 px)."""
    width, height = (int(v) for v in geometry.split("x"))
    width = max(640, min(width, screen_w - 20))
    height = max(460, min(height, screen_h - 110))
    return f"{width}x{height}"


class ConnectionPanel(ctk.CTkFrame):
    """Host, port, prefix + buton Conectare/Deconectare + indicator de stare."""

    def __init__(
        self,
        master: tk.Misc,
        settings: BrokerSettings,
        on_connect: Callable[[BrokerSettings], None],
        on_disconnect: Callable[[], None],
    ) -> None:
        super().__init__(master)
        self._on_connect = on_connect
        self._on_disconnect = on_disconnect
        self.link_state: ConnState = "disconnected"
        self.busy = False  # există o conexiune pornită (conectat sau în reîncercare)

        ctk.CTkLabel(self, text="Broker:").grid(row=0, column=0, padx=(10, 4), pady=8)
        self.host = ctk.CTkEntry(self, width=150, placeholder_text="IP sau localhost")
        self.host.grid(row=0, column=1, pady=8)
        ctk.CTkLabel(self, text="Port:").grid(row=0, column=2, padx=(10, 4))
        self.port = ctk.CTkEntry(self, width=64)
        self.port.grid(row=0, column=3)
        ctk.CTkLabel(self, text="Prefix:").grid(row=0, column=4, padx=(10, 4))
        self.prefix = ctk.CTkEntry(self, width=130)
        self.prefix.grid(row=0, column=5)
        self.button = ctk.CTkButton(self, text="Conectare", width=120, command=self.toggle)
        self.button.grid(row=0, column=6, padx=10)
        self.status = ctk.CTkLabel(self, text="", anchor="w", wraplength=420, justify="left")
        self.status.grid(row=1, column=0, columnspan=7, sticky="w", padx=10, pady=(0, 6))
        self.host.insert(0, settings.host)
        self.port.insert(0, str(settings.port))
        self.prefix.insert(0, settings.prefix)
        for entry in (self.host, self.port, self.prefix):
            entry.bind("<Return>", lambda _e: self.toggle())
        self.set_state("disconnected")

    def read_settings(self) -> BrokerSettings:
        return validate_settings(self.host.get(), self.port.get(), self.prefix.get())

    def toggle(self) -> None:
        if self.busy:
            self._on_disconnect()
            return
        try:
            settings = self.read_settings()
        except ValueError as exc:
            self.set_state("error", str(exc))
            return
        self._on_connect(settings)

    def set_state(self, state: ConnState, detail: str = "", busy: bool | None = None) -> None:
        """`busy` implicit: True pentru connected/connecting; pentru error trebuie dat explicit."""
        self.link_state = state
        texts = {
            "disconnected": ("● Deconectat", GREY),
            "connecting": ("● Se conectează…", ORANGE),
            "connected": ("● Conectat", GREEN),
            "error": ("● Eroare", RED),
        }
        text, color = texts[state]
        self.status.configure(text=f"{text}  {detail}".rstrip(), text_color=color)
        self.busy = state in ("connected", "connecting") if busy is None else busy
        self.button.configure(text="Deconectare" if self.busy else "Conectare")
        entry_state = "disabled" if self.busy else "normal"
        for entry in (self.host, self.port, self.prefix):
            entry.configure(state=entry_state)


class LogPanel(ctk.CTkFrame):
    """Jurnal de evenimente cu oră, colorat după nivel."""

    def __init__(self, master: tk.Misc, height: int = 140, messages: bool = False) -> None:
        super().__init__(master)
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=10, pady=(6, 0))
        ctk.CTkLabel(header, text="Jurnal", font=ctk.CTkFont(weight="bold")).pack(side="left")
        self.messages_box: ctk.CTkCheckBox | None = None
        if messages:
            self.messages_box = ctk.CTkCheckBox(
                header, text="Toate mesajele primite (altfel doar evenimentele)"
            )
            self.messages_box.select()
            self.messages_box.pack(side="right")
        self.box = ctk.CTkTextbox(self, height=height, wrap="word")
        self.box.pack(fill="both", expand=True, padx=8, pady=8)
        self.box.tag_config("warn", foreground=ORANGE[1])
        self.box.tag_config("alarm", foreground=RED[1])
        self.box.tag_config("msg", foreground=GREY[0])
        self.box.configure(state="disabled")
        self.lines = 0

    def add(self, level: str, text: str) -> None:
        stamp = datetime.now().strftime("%H:%M:%S")
        self.box.configure(state="normal")
        self.box.insert("end", f"[{stamp}] {text}\n", level if level != "info" else ())
        self.lines += 1
        if self.lines > MAX_LOG_LINES:
            self.box.delete("1.0", "2.0")
            self.lines -= 1
        self.box.configure(state="disabled")
        self.box.see("end")

    @property
    def show_messages(self) -> bool:
        return self.messages_box is not None and bool(self.messages_box.get())

    def add_message(self, text: str) -> None:
        """O linie pentru un mesaj primit; apare doar dacă e bifat „Toate mesajele primite”."""
        if self.show_messages:
            self.add("msg", f"Primit {text}")

    def text(self) -> str:
        return str(self.box.get("1.0", "end"))


class Indicator(ctk.CTkLabel):
    """Indicator mare, colorat, pentru starea elementului de execuție."""

    def __init__(self, master: tk.Misc, text: str = "—") -> None:
        super().__init__(
            master,
            text=text,
            corner_radius=12,
            fg_color=GREY,
            text_color="white",
            font=ctk.CTkFont(size=28, weight="bold"),
            height=72,
        )

    def show(self, text: str, color: Color) -> None:
        self.configure(text=text, fg_color=color)

    @property
    def text(self) -> str:
        return str(self.cget("text"))


class NumberField(ctk.CTkFrame):
    """Etichetă + câmp numeric validat."""

    def __init__(
        self,
        master: tk.Misc,
        label: str,
        value: float,
        minimum: float,
        maximum: float,
        unit: str,
    ) -> None:
        super().__init__(master, fg_color="transparent")
        self.label, self.minimum, self.maximum = label, minimum, maximum
        ctk.CTkLabel(self, text=label, anchor="w", width=190).pack(side="left")
        self.entry = ctk.CTkEntry(self, width=80)
        self.entry.pack(side="left")
        self.entry.insert(0, f"{value:g}")
        ctk.CTkLabel(self, text=unit, width=30, anchor="w").pack(side="left", padx=4)

    def value(self) -> float:
        return parse_number(self.entry.get(), self.minimum, self.maximum, self.label)

    def set(self, text: str) -> None:
        self.entry.delete(0, "end")
        self.entry.insert(0, text)


class SettingsForm(ctk.CTkFrame):
    """Grup de praguri cu un singur buton „Aplică” și mesaj de validare."""

    def __init__(self, master: tk.Misc, title: str) -> None:
        super().__init__(master)
        ctk.CTkLabel(self, text=title, font=ctk.CTkFont(weight="bold")).pack(
            anchor="w", padx=10, pady=(8, 4)
        )
        self.fields: dict[str, NumberField] = {}
        self._on_apply: Callable[[dict[str, float]], None] | None = None
        self.footer = ctk.CTkFrame(self, fg_color="transparent")
        self.button = ctk.CTkButton(self.footer, text="Aplică", width=90, command=self.apply)
        self.button.pack(side="left")
        self.error = ctk.CTkLabel(
            self.footer, text="", text_color=RED, wraplength=260, justify="left"
        )
        self.error.pack(side="left", padx=8)

    def add(
        self, key: str, label: str, value: float, minimum: float, maximum: float, unit: str
    ) -> NumberField:
        field = NumberField(self, label, value, minimum, maximum, unit)
        field.pack(anchor="w", padx=10, pady=2)
        self.fields[key] = field
        return field

    def finish(self, on_apply: Callable[[dict[str, float]], None]) -> None:
        self._on_apply = on_apply
        self.footer.pack(anchor="w", padx=10, pady=(6, 10))

    def apply(self) -> None:
        try:
            values = {k: f.value() for k, f in self.fields.items()}
        except ValueError as exc:
            self.error.configure(text=str(exc))
            return
        self.error.configure(text="")
        if self._on_apply:
            self._on_apply(values)


class BaseApp(ctk.CTk):
    """Fereastra de bază: panou de conexiune, corp specific aplicației, jurnal."""

    ROLE = "app"
    TITLE = "Casa Sigură"
    GEOMETRY = "820x660"
    LOG_HEIGHT = 120
    LOG_MESSAGES = False  # subscriberii scriu în jurnal fiecare mesaj primit

    def __init__(
        self, settings: BrokerSettings | None = None, settings_path: Path | None = None
    ) -> None:
        ctk.set_appearance_mode("system")
        ctk.set_default_color_theme("blue")
        super().__init__()
        self.title(f"{self.TITLE} · Casa Sigură MQTT")
        self.geometry(fit_geometry(self.GEOMETRY, *self._screen_size()))
        self.minsize(640, 460)
        self._settings_path = settings_path
        start = settings or load_settings(settings_path)
        self.topics = Topics(start.prefix)
        self.link = MqttLink(self.ROLE)
        self._closing = False
        self._after_ids: dict[str, str] = {}

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)
        ctk.CTkLabel(self, text=self.TITLE, font=ctk.CTkFont(size=22, weight="bold")).grid(
            row=0, column=0, sticky="w", padx=14, pady=(10, 2)
        )
        self.conn = ConnectionPanel(self, start, self.do_connect, self.do_disconnect)
        self.conn.grid(row=1, column=0, sticky="ew", padx=10, pady=4)
        self.body = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.body.grid(row=2, column=0, sticky="nsew", padx=4, pady=4)
        self.body.grid_columnconfigure((0, 1), weight=1, uniform="col")
        self.log = LogPanel(self, height=self.LOG_HEIGHT, messages=self.LOG_MESSAGES)
        self.log.grid(row=3, column=0, sticky="ew", padx=10, pady=(4, 10))

        self.build_body(self.body)
        self.protocol("WM_DELETE_WINDOW", self.on_close)
        self._schedule("poll", POLL_MS, self._poll)
        self._schedule("tick", TICK_MS, self._tick)

    def _screen_size(self) -> tuple[int, int]:
        """Dimensiunea ecranului în unități CustomTkinter (ține cont de scalarea Windows)."""
        try:
            scale = float(ctk.ScalingTracker.get_window_scaling(self)) or 1.0
        except (AttributeError, TypeError, ValueError):
            scale = 1.0
        return int(self.winfo_screenwidth() / scale), int(self.winfo_screenheight() / scale)

    # ---- de suprascris în aplicații --------------------------------------------------
    def build_body(self, parent: ctk.CTkScrollableFrame) -> None:
        raise NotImplementedError

    def subscriptions(self) -> list[str]:
        return []

    def will(self) -> tuple[str, bytes] | None:
        return None

    def on_connected(self) -> None:
        """Apelată la fiecare (re)conectare."""

    def before_disconnect(self) -> None:
        """Apelată înainte de o deconectare voluntară (buton sau închiderea ferestrei)."""

    def on_message(self, topic: str, payload: bytes, now: float) -> None:
        """Mesaj MQTT primit (deja în thread-ul GUI)."""

    def on_tick(self, now: float) -> None:
        """Apelată o dată pe secundă."""

    # ---- conexiune ----------------------------------------------------------------
    def do_connect(self, settings: BrokerSettings) -> None:
        save_settings(settings, self._settings_path)
        self.topics = Topics(settings.prefix)
        self.conn.set_state("connecting", f"{settings.host}:{settings.port}")
        self.link.connect(settings, self.subscriptions(), self.will())

    def do_disconnect(self) -> None:
        if self.link.connected:
            self.before_disconnect()
        self.link.disconnect()
        self.conn.set_state("disconnected")
        self.log_info("Deconectat de la broker.")

    # ---- jurnal ----------------------------------------------------------------------
    def log_events(self, events: Iterable[Event]) -> None:
        for ev in events:
            self.log.add(ev.level, ev.text)

    def log_info(self, text: str) -> None:
        self.log.add("info", text)

    # ---- bucle ----------------------------------------------------------------------
    def _schedule(self, name: str, ms: int, fn: Callable[[], None]) -> None:
        if not self._closing:
            self._after_ids[name] = self.after(ms, fn)

    def _poll(self) -> None:
        for ev in self.link.poll():
            self._safe(functools.partial(self._handle_link_event, ev))
        self._schedule("poll", POLL_MS, self._poll)

    def _tick(self) -> None:
        self._safe(lambda: self.on_tick(time.monotonic()))
        self._schedule("tick", TICK_MS, self._tick)

    def _handle_link_event(self, ev: LinkEvent) -> None:
        s = self.link.settings
        where = f"{s.host}:{s.port}" if s else ""
        if ev.kind == "connected":
            if not self.link.active:  # eveniment întârziat după „Deconectare”
                return
            self.conn.set_state("connected", where)
            self.log_info(f"Conectat la brokerul {where}.")
            self.on_connected()
        elif ev.kind == "disconnected":
            if self.link.active:
                self.conn.set_state("connecting", ev.detail)
                self.log.add("warn", f"Conexiunea cu brokerul s-a pierdut ({where}). Reîncerc…")
        elif ev.kind == "error":
            if self.link.active:
                self.conn.set_state("error", ev.detail, busy=True)
                self.log.add("warn", ev.detail)
        elif ev.kind == "message":
            if self.LOG_MESSAGES:
                self.log.add_message(describe_message(ev.topic, ev.payload, self.topics.prefix))
            self.on_message(ev.topic, ev.payload, time.monotonic())

    def _safe(self, fn: Callable[[], None]) -> None:
        """O eroare neprevăzută se scrie în jurnal; aplicația nu se închide."""
        try:
            fn()
        except Exception as exc:  # plasă de siguranță pentru demo
            traceback.print_exc()
            self.log.add("alarm", f"Eroare internă: {exc!r}")

    def on_close(self) -> None:
        if self._closing:
            return
        try:
            self.do_disconnect()
        finally:
            self._closing = True
            for after_id in self._after_ids.values():
                with contextlib.suppress(tk.TclError, ValueError):
                    self.after_cancel(after_id)
            self.destroy()


class SubscriberApp(BaseApp):
    """Bază pentru subscriberi: afișează și starea casei (online/offline, Last Will)."""

    LOG_MESSAGES = True

    def build_house_status(self, parent: tk.Misc) -> ctk.CTkFrame:
        """LED-ul „Casa”: verde online, roșu deconectată, stins cât timp nu se știe."""
        from casa_sigura.common.widgets import Led  # widgets importă culorile de aici

        self.house_led = Led(parent, "Casa: necunoscut")
        self.house_label = self.house_led.label
        self.house_label.configure(text_color=GREY, font=ctk.CTkFont(weight="bold"))
        return self.house_led

    def handle_status(self, topic: str, payload: bytes) -> bool | None:
        """Actualizează eticheta casei dacă mesajul e pe topicul de status."""
        if topic != self.topics.status:
            return None
        online = parse_status_online(payload)
        if online is None:
            self.log.add("warn", f"Mesaj invalid ignorat pe {topic}")
            return None
        if online:
            self.house_led.set(True, GREEN)
            self.house_label.configure(text="Casa: online", text_color=GREEN)
            self.log_info("Casa este online.")
        else:
            self.house_led.set(True, RED)
            self.house_label.configure(text="Casa: DECONECTATĂ", text_color=RED)
            self.log.add("alarm", "Casa s-a deconectat (Last Will / închidere).")
        return online
