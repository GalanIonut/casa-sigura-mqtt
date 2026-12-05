"""Lansator: o fereastră cu 4 butoane, fiecare pornește o aplicație în proces separat."""

from __future__ import annotations

import subprocess
import sys

import customtkinter as ctk

from casa_sigura import __version__

APPS: tuple[tuple[str, str, str], ...] = (
    ("🏠 Casa (publisher)", "casa_sigura.publisher", "Senzori simulați: publică datele"),
    ("🚪 Ușa", "casa_sigura.subscribers.usa", "Încuiere automată"),
    ("⚡ Tablou electric", "casa_sigura.subscribers.tablou", "Deconectarea consumatorilor"),
    ("🔥 Centrală", "casa_sigura.subscribers.centrala", "Oprire la supraîncălzire"),
)


def command_for(module: str) -> list[str]:
    return [sys.executable, "-m", module]


class Launcher(ctk.CTk):
    def __init__(self) -> None:
        ctk.set_appearance_mode("system")
        super().__init__()
        self.title("Casa Sigură MQTT")
        self.geometry("420x420")
        self.processes: list[subprocess.Popen[bytes]] = []
        ctk.CTkLabel(self, text="Casa Sigură MQTT", font=ctk.CTkFont(size=22, weight="bold")).pack(
            pady=(18, 2)
        )
        ctk.CTkLabel(self, text=f"IDI · tema 13 · v{__version__}").pack(pady=(0, 12))
        for title, module, subtitle in APPS:
            ctk.CTkButton(
                self,
                text=f"{title}\n{subtitle}",
                height=58,
                command=lambda module=module: self.launch(module),
            ).pack(fill="x", padx=24, pady=5)

    def launch(self, module: str) -> None:
        self.processes.append(subprocess.Popen(command_for(module)))


def main() -> None:
    Launcher().mainloop()
