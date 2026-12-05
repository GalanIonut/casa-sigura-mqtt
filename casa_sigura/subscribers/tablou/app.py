"""Aplicația subscriber „Tablou electric”: relee pe consumatori, cu deconectare automată."""

from __future__ import annotations

from pathlib import Path

import customtkinter as ctk

from casa_sigura.common.catalog import display_name
from casa_sigura.common.config import BrokerSettings
from casa_sigura.common.gui import (
    GREEN,
    GREY,
    ORANGE,
    RED,
    Indicator,
    SettingsForm,
    SubscriberApp,
)
from casa_sigura.common.widgets import BarGraph, Led
from casa_sigura.subscribers.tablou.logic import PanelController


class ConsumerRow:
    """Un rând din tabelul consumatorilor."""

    def __init__(self, app: TablouApp, parent: ctk.CTkFrame, slug: str, row: int) -> None:
        self.slug = slug
        self.name = ctk.CTkLabel(parent, text=display_name(slug), anchor="w", width=130)
        self.name.grid(row=row, column=0, sticky="w", padx=6, pady=2)
        self.house = Led(parent, "", GREEN)  # pornit în casă
        self.house.grid(row=row, column=1, sticky="w", padx=(0, 10))
        self.relay = Led(parent, "", GREEN)  # releul din tablou
        self.relay.grid(row=row, column=2, sticky="w", padx=(0, 10))
        self.essential: ctk.CTkCheckBox = ctk.CTkCheckBox(
            parent,
            text="esențial",
            width=90,
            command=lambda: app.set_essential(slug, bool(self.essential.get())),
        )
        self.essential.grid(row=row, column=3, sticky="w")
        self.button = ctk.CTkButton(
            parent, text="Reconectează", width=110, command=lambda: app.reconnect(slug)
        )
        self.button.grid(row=row, column=4, padx=6)


class TablouApp(SubscriberApp):
    ROLE = "tablou"
    TITLE = "Tablou electric (subscriber)"
    GEOMETRY = "900x700"
    LOG_HEIGHT = 100

    def __init__(
        self, settings: BrokerSettings | None = None, settings_path: Path | None = None
    ) -> None:
        self.ctrl = PanelController()
        self.rows: dict[str, ConsumerRow] = {}
        super().__init__(settings, settings_path)

    def build_body(self, parent: ctk.CTkScrollableFrame) -> None:
        top = ctk.CTkFrame(parent)
        top.grid(row=0, column=0, sticky="nsew", padx=6, pady=6)
        right = ctk.CTkFrame(parent)
        right.grid(row=0, column=1, sticky="nsew", padx=6, pady=6)

        self.indicator = Indicator(top)
        self.indicator.pack(fill="x", padx=10, pady=(10, 6))
        self.bar = BarGraph(top)
        self.bar.pack(fill="x", padx=10, pady=(0, 4))
        leds = ctk.CTkFrame(top, fg_color="transparent")
        leds.pack(anchor="w", padx=10, pady=(2, 0))
        self.led_overload = Led(leds, "Suprasarcină", RED)
        self.led_overload.pack(side="left", padx=(0, 16))
        self.build_house_status(leds).pack(side="left")
        self.presence_label = ctk.CTkLabel(top, text="", anchor="w")
        self.presence_label.pack(anchor="w", padx=10, pady=(0, 10))

        self.form = SettingsForm(right, "Setări")
        self.form.pack(fill="x", padx=6, pady=6)
        self.form.add("max_w", "Putere maximă admisă", self.ctrl.max_power_w, 100, 50000, "W")
        self.form.finish(self.apply_settings)
        self.auto_switch: ctk.CTkSwitch = ctk.CTkSwitch(
            right,
            text="Reconectare automată când cauza dispare",
            command=lambda: self.set_auto(bool(self.auto_switch.get())),
        )
        self.auto_switch.pack(anchor="w", padx=12, pady=8)

        self.table = ctk.CTkFrame(parent)
        self.table.grid(row=1, column=0, columnspan=2, sticky="nsew", padx=6, pady=6)
        bold = ctk.CTkFont(weight="bold")
        for col, text in enumerate(["Consumator", "În casă", "Releu tablou", "", ""]):
            ctk.CTkLabel(self.table, text=text, font=bold, anchor="w").grid(
                row=0, column=col, sticky="w", padx=6, pady=(6, 2)
            )
        self.empty_label = ctk.CTkLabel(self.table, text="Aștept date de la casă…", text_color=GREY)
        self.empty_label.grid(row=1, column=0, columnspan=5, sticky="w", padx=6, pady=6)
        self.refresh()

    def refresh(self) -> None:
        c = self.ctrl
        load = c.total_load_w()
        cut = [s for s, st in c.consumers.items() if not st.conectat]
        if load > c.max_power_w:
            color = RED
        elif cut:
            color = ORANGE
        elif c.consumers:
            color = GREEN
        else:
            color = GREY
        self.indicator.show(f"{load} W / {c.max_power_w} W", color)
        self.bar.set(load, c.max_power_w, color)
        self.led_overload.set(load > c.max_power_w)
        presence = {None: "—", True: "da", False: "nu"}[c.present]
        suffix = f" · {len(cut)} deconectați" if cut else ""
        self.presence_label.configure(text=f"E cineva acasă: {presence}{suffix}")
        for slug in sorted(c.consumers, key=lambda s: -c.consumers[s].putere_w):
            if slug not in self.rows:
                self.empty_label.grid_remove()
                self.rows[slug] = ConsumerRow(self, self.table, slug, len(self.rows) + 1)
        for slug, row in self.rows.items():
            st = c.consumers[slug]
            row.house.set(st.pornit, text=f"{'pornit' if st.pornit else 'oprit'} · {st.putere_w} W")
            row.relay.set(
                True,
                GREEN if st.conectat else RED,
                text="CONECTAT" if st.conectat else "DECONECTAT",
            )
            if slug in c.essentials:
                row.essential.select()
            else:
                row.essential.deselect()
            row.button.configure(state="disabled" if st.conectat else "normal")

    def reconnect(self, slug: str) -> None:
        self.log_events(self.ctrl.reconnect(slug))
        self.refresh()

    def set_essential(self, slug: str, essential: bool) -> None:
        self.log_info(f"{display_name(slug)}: {'esențial' if essential else 'neesențial'}.")
        self.log_events(self.ctrl.set_essential(slug, essential))
        self.refresh()

    def set_auto(self, enabled: bool) -> None:
        self.log_info(f"Reconectare automată {'activată' if enabled else 'dezactivată'}.")
        self.log_events(self.ctrl.set_auto_reconnect(enabled))
        self.refresh()

    def apply_settings(self, values: dict[str, float]) -> None:
        self.log_events(self.ctrl.set_max_power_w(round(values["max_w"])))
        self.refresh()

    def subscriptions(self) -> list[str]:
        return [self.topics.consum_wildcard, self.topics.prezenta, self.topics.status]

    def on_message(self, topic: str, payload: bytes, now: float) -> None:
        if self.handle_status(topic, payload) is None:
            self.log_events(self.ctrl.handle_message(self.topics, topic, payload, now))
        self.refresh()

    def on_tick(self, now: float) -> None:
        del now  # tabloul reacționează doar la mesaje


def main() -> None:
    TablouApp().mainloop()
