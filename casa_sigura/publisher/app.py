"""Aplicația publisher „Casa”: panou cu senzori simulați (spec §5.4)."""

from __future__ import annotations

import contextlib
import random
import time
import tkinter as tk
from collections.abc import Iterable
from datetime import datetime
from pathlib import Path

import customtkinter as ctk

from casa_sigura.common.catalog import CONSUMERS
from casa_sigura.common.config import BrokerSettings
from casa_sigura.common.gui import BLUE, GREEN, ORANGE, RED, BaseApp
from casa_sigura.common.messages import STATUS_OFFLINE, STATUS_ONLINE
from casa_sigura.publisher.model import (
    AMBIENT_RANGE,
    INTERVAL_RANGE,
    MODE_HELP,
    MODES,
    SCENARIOS,
    SENSOR_LABELS,
    SENSORS,
    WATER_RANGE,
    HouseState,
    PublishSettings,
    acquire,
    messages_for,
)

DEBOUNCE_MS = 200


class CasaApp(BaseApp):
    ROLE = "casa"
    TITLE = "Casa (publisher)"
    GEOMETRY = "920x720"
    LOG_HEIGHT = 90

    def __init__(
        self, settings: BrokerSettings | None = None, settings_path: Path | None = None
    ) -> None:
        self.house = HouseState()
        self.pub = PublishSettings()
        self._last_periodic = 0.0
        self._pending: set[str] = set()
        self._debounce_id: str | None = None
        self.sent_count = 0
        self.mode = MODES[0]
        self.rng = random.Random()
        super().__init__(settings, settings_path)

    # ---- interfață --------------------------------------------------------------------
    def build_body(self, parent: ctk.CTkScrollableFrame) -> None:
        bold = ctk.CTkFont(weight="bold")
        bar = ctk.CTkFrame(parent)
        bar.grid(row=0, column=0, columnspan=2, sticky="ew", padx=6, pady=(6, 0))
        ctk.CTkLabel(bar, text="Scenarii demo:", font=bold).pack(side="left", padx=(10, 6), pady=8)
        colors = {
            "Normal": GREEN,
            "Supraîncălzire": RED,
            "Plecat de acasă": BLUE,
            "Suprasarcină": ORANGE,
        }
        self.scenario_buttons: dict[str, ctk.CTkButton] = {}
        for name in SCENARIOS:
            btn = ctk.CTkButton(
                bar,
                text=name,
                width=130,
                fg_color=colors[name],
                command=lambda name=name: self.apply_scenario(name),
            )
            btn.pack(side="left", padx=4, pady=8)
            self.scenario_buttons[name] = btn

        sensors = ctk.CTkFrame(parent)
        sensors.grid(row=1, column=0, sticky="nsew", padx=6, pady=6)
        right = ctk.CTkFrame(parent)
        right.grid(row=1, column=1, sticky="nsew", padx=6, pady=6)

        ctk.CTkLabel(sensors, text="Senzori", font=bold).pack(anchor="w", padx=10, pady=(8, 2))
        self.amb_label = ctk.CTkLabel(sensors, text="")
        self.amb_label.pack(anchor="w", padx=10)
        self.amb_slider = ctk.CTkSlider(
            sensors,
            from_=AMBIENT_RANGE[0],
            to=AMBIENT_RANGE[1],
            number_of_steps=120,
            command=lambda v: self.set_ambient(float(v)),
        )
        self.amb_slider.pack(fill="x", padx=10, pady=(0, 8))
        self.water_label = ctk.CTkLabel(sensors, text="")
        self.water_label.pack(anchor="w", padx=10)
        self.water_slider = ctk.CTkSlider(
            sensors,
            from_=WATER_RANGE[0],
            to=WATER_RANGE[1],
            number_of_steps=160,
            command=lambda v: self.set_water(float(v)),
        )
        self.water_slider.pack(fill="x", padx=10, pady=(0, 8))
        self.door_switch: ctk.CTkSwitch = ctk.CTkSwitch(
            sensors,
            text="Ușă deschisă",
            command=lambda: self.set_door(bool(self.door_switch.get())),
        )
        self.door_switch.pack(anchor="w", padx=10, pady=4)
        self.presence_switch: ctk.CTkSwitch = ctk.CTkSwitch(
            sensors,
            text="E cineva acasă",
            command=lambda: self.set_presence(bool(self.presence_switch.get())),
        )
        self.presence_switch.pack(anchor="w", padx=10, pady=4)

        ctk.CTkLabel(sensors, text="Consumatori", font=bold).pack(anchor="w", padx=10, pady=(10, 2))
        self.consumer_switches: dict[str, ctk.CTkSwitch] = {}
        for c in CONSUMERS:
            sw = ctk.CTkSwitch(
                sensors,
                text=f"{c.nume} ({c.putere_w} W)",
                command=lambda slug=c.slug: self.set_consumer(
                    slug, bool(self.consumer_switches[slug].get())
                ),
            )
            sw.pack(anchor="w", padx=10, pady=2)
            self.consumer_switches[c.slug] = sw
        self.total_label = ctk.CTkLabel(sensors, text="", font=bold)
        self.total_label.pack(anchor="w", padx=10, pady=(6, 10))

        # Opțiunile datelor publicate: modul de lucru, intervalul, QoS, retain, senzorii incluși
        ctk.CTkLabel(right, text="Publicare", font=bold).pack(anchor="w", padx=10, pady=(8, 2))
        mode_row = ctk.CTkFrame(right, fg_color="transparent")
        mode_row.pack(anchor="w", padx=10, pady=(2, 0))
        ctk.CTkLabel(mode_row, text="Mod de lucru:").pack(side="left", padx=(0, 6))
        self.mode_button = ctk.CTkSegmentedButton(
            mode_row, values=list(MODES), command=lambda v: self.set_mode(str(v))
        )
        self.mode_button.pack(side="left")
        self.mode_help = ctk.CTkLabel(
            right, text="", wraplength=360, justify="left", anchor="w", text_color=BLUE
        )
        self.mode_help.pack(anchor="w", padx=10, pady=(2, 6))
        self.interval_label = ctk.CTkLabel(right, text="")
        self.interval_label.pack(anchor="w", padx=10)
        self.interval_slider = ctk.CTkSlider(
            right,
            from_=INTERVAL_RANGE[0],
            to=INTERVAL_RANGE[1],
            number_of_steps=INTERVAL_RANGE[1] - INTERVAL_RANGE[0],
            command=lambda v: self.set_interval(round(float(v))),
        )
        self.interval_slider.pack(fill="x", padx=10, pady=(0, 8))
        qos_row = ctk.CTkFrame(right, fg_color="transparent")
        qos_row.pack(anchor="w", padx=10, pady=4)
        ctk.CTkLabel(qos_row, text="QoS:").pack(side="left", padx=(0, 6))
        self.qos_button = ctk.CTkSegmentedButton(
            qos_row, values=["0", "1", "2"], command=lambda v: self.set_qos(int(v))
        )
        self.qos_button.pack(side="left")
        self.retain_box: ctk.CTkCheckBox = ctk.CTkCheckBox(
            right,
            text="Retain (abonații noi primesc ultima valoare)",
            command=lambda: self.set_retain(bool(self.retain_box.get())),
        )
        self.retain_box.pack(anchor="w", padx=10, pady=4)
        ctk.CTkLabel(right, text="Senzori activi:").pack(anchor="w", padx=10, pady=(8, 0))
        self.active_boxes: dict[str, ctk.CTkCheckBox] = {}
        for key in SENSORS:
            box = ctk.CTkCheckBox(
                right,
                text=SENSOR_LABELS[key],
                command=lambda key=key: self.set_active(key, bool(self.active_boxes[key].get())),
            )
            box.pack(anchor="w", padx=20, pady=2)
            self.active_boxes[key] = box
        actions = ctk.CTkFrame(right, fg_color="transparent")
        actions.pack(anchor="w", padx=10, pady=10)
        self.acquire_button = ctk.CTkButton(
            actions, text="Achiziție nouă", width=140, command=self.new_acquisition
        )
        self.acquire_button.pack(side="left")
        self.publish_button = ctk.CTkButton(
            actions, text="Publică acum", width=140, command=lambda: self.publish_all("manual")
        )
        self.publish_button.pack(side="left", padx=8)

        self.stats_label = ctk.CTkLabel(right, text="Mesaje trimise: 0", anchor="w")
        self.stats_label.pack(anchor="w", padx=10, pady=(0, 10))
        self.refresh_widgets()

    def refresh_widgets(self) -> None:
        """Aduce toate widget-urile în acord cu `self.house` și `self.pub`."""
        s, p = self.house, self.pub
        self.amb_slider.set(s.temp_ambient)
        self.water_slider.set(s.temp_water)
        self._set_switch(self.door_switch, s.door_open)
        self._set_switch(self.presence_switch, s.present)
        for slug, sw in self.consumer_switches.items():
            self._set_switch(sw, s.consumers.get(slug, False))
        self.interval_slider.set(p.interval_s)
        self.mode_button.set(self.mode)
        self.mode_help.configure(text=MODE_HELP[self.mode])
        self.qos_button.set(str(p.qos))
        self._set_switch(self.retain_box, p.retain)
        for key, box in self.active_boxes.items():
            self._set_switch(box, key in p.active)
        self._refresh_labels()

    @staticmethod
    def _set_switch(widget: ctk.CTkSwitch | ctk.CTkCheckBox, on: bool) -> None:
        if on:
            widget.select()
        else:
            widget.deselect()

    def _refresh_labels(self) -> None:
        self.amb_label.configure(text=f"Temperatură ambientală: {self.house.temp_ambient:.1f} °C")
        self.water_label.configure(text=f"Temperatură apă caldă: {self.house.temp_water:.1f} °C")
        total = sum(c.putere_w for c in CONSUMERS if self.house.consumers.get(c.slug))
        self.total_label.configure(text=f"Consum total cerut: {total} W")
        self.interval_label.configure(text=f"Interval publicare periodică: {self.pub.interval_s} s")

    # ---- acțiuni (folosite de GUI și de teste) ------------------------------------------
    def set_ambient(self, value: float) -> None:
        self.house.temp_ambient = round(value, 1)
        self._refresh_labels()
        self._queue(["ambient"])

    def set_water(self, value: float) -> None:
        self.house.temp_water = round(value, 1)
        self._refresh_labels()
        self._queue(["apa_calda"])

    def set_door(self, is_open: bool) -> None:
        self.house.door_open = is_open
        self._queue(["usa"])

    def set_presence(self, present: bool) -> None:
        self.house.present = present
        self._queue(["prezenta"])

    def set_consumer(self, slug: str, on: bool) -> None:
        self.house.consumers[slug] = on
        self._refresh_labels()
        self._queue(["consum"])

    def set_interval(self, seconds: int) -> None:
        self.pub.interval_s = max(INTERVAL_RANGE[0], min(INTERVAL_RANGE[1], seconds))
        self._refresh_labels()

    def set_qos(self, qos: int) -> None:
        self.pub.qos = qos
        self.log_info(f"QoS setat la {qos}.")

    def set_retain(self, retain: bool) -> None:
        self.pub.retain = retain
        self.log_info(f"Retain {'activat' if retain else 'dezactivat'}.")

    def set_active(self, key: str, active: bool) -> None:
        if active:
            self.pub.active.add(key)
            self._queue([key])
        else:
            self.pub.active.discard(key)
        stare = "activ" if active else "inactiv (nu se mai publică)"
        self.log_info(f"Senzor {SENSOR_LABELS[key]}: {stare}.")

    def set_mode(self, mode: str) -> None:
        if mode not in MODES:
            raise ValueError(f"Mod necunoscut: {mode}")
        self.mode = mode
        self.mode_button.set(mode)
        self.mode_help.configure(text=MODE_HELP[mode])
        self._last_periodic = time.monotonic()
        if mode == "Manual":
            self._drop_pending()  # între Simulare și Buclă, o modificare în curs tot pleacă
        self.log_info(f"Mod de lucru: {mode}. {MODE_HELP[mode]}")

    def new_acquisition(self) -> None:
        """O nouă citire de la „senzori” (valori aleatoare). În Manual nu se publică singură."""
        acquire(self.house, self.rng)
        self.refresh_widgets()
        h = self.house
        self.log_info(
            f"Achiziție nouă: {h.temp_ambient:.1f} °C ambient, {h.temp_water:.1f} °C apă, "
            f"ușă {'deschisă' if h.door_open else 'închisă'}, "
            f"{'cineva acasă' if h.present else 'nimeni acasă'}."
        )
        self._queue(SENSORS)

    def apply_scenario(self, name: str) -> None:
        if self.mode == "Simulare":
            # Altfel, următoarea achiziție aleatoare ar strica valorile scenariului.
            self.set_mode("Buclă")
        SCENARIOS[name](self.house)
        self.refresh_widgets()
        if self.mode == "Manual":
            self.log_info(f"Scenariu aplicat: {name}. Se trimite cu „Publică acum”.")
            return
        self.log_info(f"Scenariu aplicat: {name}.")
        self.publish_all(f"scenariu „{name}”")

    # ---- publicare --------------------------------------------------------------------
    def _queue(self, sensors: Iterable[str]) -> None:
        """Debounce: tragerea unui slider nu inundă brokerul. În Manual nu se publică nimic."""
        if self.mode == "Manual":
            return
        self._pending.update(sensors)
        if self._debounce_id is None and not self._closing:
            self._debounce_id = self.after(DEBOUNCE_MS, self._flush)

    def _drop_pending(self) -> None:
        if self._debounce_id is not None:
            with contextlib.suppress(tk.TclError, ValueError):
                self.after_cancel(self._debounce_id)
            self._debounce_id = None
        self._pending.clear()

    def _flush(self) -> None:
        self._debounce_id = None
        sensors, self._pending = self._pending, set()
        if sensors:
            self._publish(sensors, None)

    def publish_all(self, reason: str) -> int:
        self._drop_pending()
        return self._publish(SENSORS, reason)

    def _publish(self, sensors: Iterable[str], reason: str | None) -> int:
        if not self.link.connected:
            return 0
        msgs = messages_for(self.house, self.pub, self.topics, sensors)
        ok = sum(self.link.publish(m.topic, m.payload, self.pub.qos, self.pub.retain) for m in msgs)
        self.sent_count += ok
        stamp = datetime.now().strftime("%H:%M:%S")
        self.stats_label.configure(text=f"Mesaje trimise: {self.sent_count} · ultima: {stamp}")
        if reason is None:
            for m in msgs:
                short = m.topic.removeprefix(self.topics.prefix + "/")
                self.log_info(f"Trimis {short}: {m.payload.decode('utf-8')}")
        elif ok and reason not in ("periodic", "simulare"):
            self.log_info(f"Publicat {ok} mesaje ({reason}).")
        return ok

    # ---- integrare cu BaseApp ---------------------------------------------------------
    def will(self) -> tuple[str, bytes] | None:
        return (self.topics.status, STATUS_OFFLINE)

    def on_connected(self) -> None:
        self.link.publish(self.topics.status, STATUS_ONLINE, qos=1, retain=True)
        self._last_periodic = time.monotonic()
        if self.mode == "Manual":  # în Manual valorile pleacă doar cu „Publică acum”
            self.log_info("Mod Manual: valorile se trimit cu „Publică acum”.")
            return
        self.publish_all("stare inițială")

    def before_disconnect(self) -> None:
        # Last Will NU se trimite la o deconectare curată → anunțăm explicit.
        self.link.publish(self.topics.status, STATUS_OFFLINE, qos=1, retain=True, wait_s=2.0)

    def on_tick(self, now: float) -> None:
        if self.mode == "Manual" or not self.link.connected:
            return
        if now - self._last_periodic < self.pub.interval_s:
            return
        self._last_periodic = now
        if self.mode == "Simulare":
            acquire(self.house, self.rng)
            self.refresh_widgets()
            self.publish_all("simulare")
        else:
            self.publish_all("periodic")

    def on_close(self) -> None:
        if self._debounce_id is not None:
            with contextlib.suppress(tk.TclError, ValueError):
                self.after_cancel(self._debounce_id)
            self._debounce_id = None
        super().on_close()


def main() -> None:
    CasaApp().mainloop()
