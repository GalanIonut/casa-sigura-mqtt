"""Aplicația subscriber „Centrală”: oprirea la supraîncălzire, cu fail-safe."""

from __future__ import annotations

import time
from pathlib import Path

import customtkinter as ctk

from casa_sigura.common.config import BrokerSettings
from casa_sigura.common.gui import (
    BLUE,
    GREEN,
    GREY,
    ORANGE,
    RED,
    Indicator,
    SettingsForm,
    SubscriberApp,
)
from casa_sigura.common.messages import parse_float
from casa_sigura.common.widgets import Led, StateIcon, Waveform
from casa_sigura.subscribers.centrala.logic import BoilerController

AMBIENT, WATER = "Ambient", "Apă caldă"


class CentralaApp(SubscriberApp):
    ROLE = "centrala"
    TITLE = "Centrală (subscriber)"
    GEOMETRY = "900x780"

    def __init__(
        self, settings: BrokerSettings | None = None, settings_path: Path | None = None
    ) -> None:
        self.ctrl = BoilerController()
        super().__init__(settings, settings_path)

    def build_body(self, parent: ctk.CTkScrollableFrame) -> None:
        left = ctk.CTkFrame(parent)
        left.grid(row=0, column=0, sticky="nsew", padx=6, pady=6)
        right = ctk.CTkFrame(parent)
        right.grid(row=0, column=1, sticky="nsew", padx=6, pady=6)

        head = ctk.CTkFrame(left, fg_color="transparent")
        head.pack(fill="x", padx=10, pady=(10, 6))
        self.icon = StateIcon(head)
        self.icon.pack(side="left", padx=(0, 10))
        self.indicator = Indicator(head)
        self.indicator.pack(side="left", fill="x", expand=True)
        self.reason_label = ctk.CTkLabel(left, text="", wraplength=320, justify="left")
        self.reason_label.pack(anchor="w", padx=10)
        leds = ctk.CTkFrame(left, fg_color="transparent")
        leds.pack(anchor="w", padx=10, pady=(6, 4))
        self.led_burner = Led(leds, "Arzător", GREEN)
        self.led_overheat = Led(leds, "Supraîncălzire", RED)
        self.led_missing = Led(leds, "Date lipsă", ORANGE)
        self.led_burner.grid(row=0, column=0, sticky="w", padx=(0, 16), pady=2)
        self.led_overheat.grid(row=0, column=1, sticky="w", pady=2)
        self.led_missing.grid(row=1, column=0, sticky="w", padx=(0, 16), pady=2)
        self.build_house_status(leds).grid(row=1, column=1, sticky="w", pady=2)
        self.amb_label = ctk.CTkLabel(left, text="", anchor="w")
        self.amb_label.pack(anchor="w", padx=10)
        self.water_label = ctk.CTkLabel(left, text="", anchor="w")
        self.water_label.pack(anchor="w", padx=10, pady=(0, 10))

        c = self.ctrl
        self.form = SettingsForm(right, "Praguri")
        self.form.pack(fill="x", padx=6, pady=6)
        self.form.add("amb_max", "Temperatură ambientală max.", c.amb_max, 5, 60, "°C")
        self.form.add("water_max", "Temperatură apă caldă max.", c.water_max, 30, 100, "°C")
        self.form.add("hysteresis", "Histerezis (repornire)", c.hysteresis, 0.5, 10, "°C")
        self.form.add("timeout_s", "Oprire dacă lipsesc date", c.timeout_s, 5, 3600, "s")
        self.form.finish(self.apply_settings)

        self.chart = Waveform(parent, "Temperaturi în ultimele 3 minute", window_s=180.0)
        self.chart.grid(row=1, column=0, columnspan=2, sticky="nsew", padx=6, pady=6)
        self.chart.add_series(AMBIENT, BLUE)
        self.chart.add_series(WATER, ORANGE)
        self._set_chart_thresholds()
        self.refresh()

    def _set_chart_thresholds(self) -> None:
        self.chart.set_threshold("max ambient", self.ctrl.amb_max, BLUE)
        self.chart.set_threshold("max apă", self.ctrl.water_max, ORANGE)

    def refresh(self, now: float | None = None) -> None:
        c = self.ctrl
        if c.running:
            self.indicator.show("PORNITĂ", GREEN)
            self.icon.show("flame_on", ORANGE)
        else:
            self.indicator.show("OPRITĂ", RED)
            self.icon.show("flame_off", GREY)
        self.led_burner.set(c.running)
        self.led_overheat.set(c.overheated)
        self.led_missing.set(c.data_missing)
        self.reason_label.configure(text=f"Motiv: {c.reason}")
        amb = "—" if c.ambient is None else f"{c.ambient:.1f} °C"
        water = "—" if c.water is None else f"{c.water:.1f} °C"
        self.amb_label.configure(text=f"Temperatură ambientală: {amb}  (max {c.amb_max:g} °C)")
        self.water_label.configure(text=f"Temperatură apă caldă: {water}  (max {c.water_max:g} °C)")

    def apply_settings(self, values: dict[str, float]) -> None:
        now = time.monotonic()
        events = self.ctrl.set_thresholds(
            values["amb_max"], values["water_max"], values["hysteresis"], now
        )
        events += self.ctrl.set_timeout_s(values["timeout_s"], now)
        self.log_events(events)
        self._set_chart_thresholds()
        self.chart.redraw()
        self.refresh()

    def subscriptions(self) -> list[str]:
        return [self.topics.temperatura_wildcard, self.topics.status]

    def on_message(self, topic: str, payload: bytes, now: float) -> None:
        if topic == self.topics.status:
            self.handle_status(topic, payload)
        self.log_events(self.ctrl.handle_message(self.topics, topic, payload, now))
        series = {self.topics.ambient: AMBIENT, self.topics.apa_calda: WATER}.get(topic)
        value = parse_float(payload) if series else None
        if series and value is not None:
            self.chart.add(series, now, value)
            self.chart.redraw(now)
        self.refresh(now)

    def on_tick(self, now: float) -> None:
        self.log_events(self.ctrl.tick(now))
        self.chart.redraw(now)  # graficul curge și când nu vin mesaje
        self.refresh(now)


def main() -> None:
    CentralaApp().mainloop()
