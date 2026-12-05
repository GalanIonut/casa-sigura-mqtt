"""Aplicația subscriber „Ușa”: încuiere automată și alarmă de ușă lăsată deschisă."""

from __future__ import annotations

import time
from pathlib import Path

import customtkinter as ctk

from casa_sigura.common.config import BrokerSettings
from casa_sigura.common.gui import GREEN, GREY, ORANGE, RED, Indicator, SettingsForm, SubscriberApp
from casa_sigura.subscribers.usa.logic import DoorController


class UsaApp(SubscriberApp):
    ROLE = "usa"
    TITLE = "Ușa (subscriber)"

    def __init__(
        self, settings: BrokerSettings | None = None, settings_path: Path | None = None
    ) -> None:
        self.ctrl = DoorController()
        super().__init__(settings, settings_path)

    def build_body(self, parent: ctk.CTkScrollableFrame) -> None:
        left = ctk.CTkFrame(parent)
        left.grid(row=0, column=0, sticky="nsew", padx=6, pady=6)
        right = ctk.CTkFrame(parent)
        right.grid(row=0, column=1, sticky="nsew", padx=6, pady=6)

        self.indicator = Indicator(left)
        self.indicator.pack(fill="x", padx=10, pady=(10, 6))
        self.alarm_label = ctk.CTkLabel(left, text="", font=ctk.CTkFont(size=15, weight="bold"))
        self.alarm_label.pack(padx=10)
        self.build_house_status(left).pack(anchor="w", padx=10, pady=(6, 0))
        self.door_label = ctk.CTkLabel(left, text="", anchor="w")
        self.door_label.pack(anchor="w", padx=10)
        self.presence_label = ctk.CTkLabel(left, text="", anchor="w")
        self.presence_label.pack(anchor="w", padx=10, pady=(0, 6))
        row = ctk.CTkFrame(left, fg_color="transparent")
        row.pack(anchor="w", padx=10, pady=(4, 10))
        ctk.CTkButton(row, text="Descuie", width=110, command=self.unlock).pack(side="left")
        ctk.CTkButton(row, text="Încuie", width=110, command=self.lock).pack(side="left", padx=8)

        self.form = SettingsForm(right, "Praguri")
        self.form.pack(fill="x", padx=6, pady=6)
        self.form.add("alarm_s", "Alarmă ușă deschisă după", self.ctrl.open_alarm_s, 5, 3600, "s")
        self.form.finish(self.apply_settings)
        ctk.CTkLabel(
            right,
            justify="left",
            wraplength=320,
            anchor="w",
            text=(
                "Reguli:\n• Dacă ușa e închisă și nu e nimeni acasă, se încuie automat.\n"
                "• Dacă ușa stă deschisă prea mult, pornește alarma, iar ușa se încuie "
                "imediat ce se închide.\n"
                "• Când ușa se deschide, încuietoarea trece pe descuiat."
            ),
        ).pack(anchor="w", padx=12, pady=8)
        self.refresh()

    def refresh(self, now: float | None = None) -> None:
        c = self.ctrl
        if c.locked:
            self.indicator.show("ÎNCUIATĂ", GREEN)
        elif c.door_open:
            self.indicator.show("DESCHISĂ", ORANGE)
        elif c.door_open is None:
            self.indicator.show("FĂRĂ DATE", GREY)
        else:
            self.indicator.show("DESCUIATĂ", ORANGE)
        self.alarm_label.configure(
            text="ALARMĂ: ușă lăsată deschisă" if c.alarm else "", text_color=RED
        )
        door = {None: "—", True: "deschisă", False: "închisă"}[c.door_open]
        opened_at = c.opened_at
        if c.door_open and opened_at is not None:
            door += f" (de {int((now or time.monotonic()) - opened_at)} s)"
        self.door_label.configure(text=f"Ușă: {door}")
        presence = {None: "—", True: "da", False: "nu"}[c.present]
        self.presence_label.configure(text=f"E cineva acasă: {presence}")

    def unlock(self) -> None:
        self.log_events(self.ctrl.unlock_manual(time.monotonic()))
        self.refresh()

    def lock(self) -> None:
        self.log_events(self.ctrl.lock_manual(time.monotonic()))
        self.refresh()

    def apply_settings(self, values: dict[str, float]) -> None:
        self.log_events(self.ctrl.set_open_alarm_s(values["alarm_s"], time.monotonic()))
        self.refresh()

    def subscriptions(self) -> list[str]:
        return [self.topics.usa, self.topics.prezenta, self.topics.status]

    def on_message(self, topic: str, payload: bytes, now: float) -> None:
        if self.handle_status(topic, payload) is None:
            self.log_events(self.ctrl.handle_message(self.topics, topic, payload, now))
        self.refresh(now)

    def on_tick(self, now: float) -> None:
        self.log_events(self.ctrl.tick(now))
        self.refresh(now)


def main() -> None:
    UsaApp().mainloop()
