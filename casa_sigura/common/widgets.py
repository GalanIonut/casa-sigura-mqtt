"""Elemente grafice dinamice, desenate pe `tk.Canvas`: LED, bargraf, waveform, pictograme.

Totul e desenat din cod (fără fișiere de imagine), deci arată la fel pe Windows și macOS.
Calculele pentru grafice sunt în `chart.py`.
"""

from __future__ import annotations

import tkinter as tk
from typing import Any

import customtkinter as ctk

from casa_sigura.common.chart import TimeSeries, polyline, scale_y, value_range
from casa_sigura.common.gui import GREEN, GREY, RED, Color

OFF: Color = ("#c8c8c8", "#4a4a4a")
OUTLINE: Color = ("#8a8a8a", "#2a2a2a")
TRACK: Color = ("#e0e0e0", "#3a3a3a")
TEXT: Color = ("#333333", "#dddddd")
GRID: Color = ("#d6d6d6", "#454545")
YELLOW: Color = ("#f9a825", "#fdd835")


def resolve(color: Any) -> str:
    """Culoare CustomTkinter (pereche lumină/întuneric) → o singură culoare Tk."""
    if isinstance(color, (list, tuple)):
        return str(color[0] if ctk.get_appearance_mode() == "Light" else color[1])
    return str(color)


def _background(widget: ctk.CTkFrame) -> str:
    """Culoarea de fundal pe care stă widget-ul, ca pânza să nu apară ca un dreptunghi."""
    try:
        color = widget._detect_color_of_master()  # API intern CustomTkinter
    except Exception:
        color = ctk.ThemeManager.theme["CTkFrame"]["fg_color"]
    return resolve(color)


def _canvas(parent: ctk.CTkFrame, **kw: Any) -> tk.Canvas:
    return tk.Canvas(parent, highlightthickness=0, bd=0, bg=_background(parent), **kw)


class Led(ctk.CTkFrame):
    """LED cu etichetă: aprins în culoarea lui, stins gri."""

    SIZE = 14

    def __init__(self, master: tk.Misc, text: str, color: Color = GREEN) -> None:
        super().__init__(master, fg_color="transparent")
        self.on_color = color
        self.lit = False
        self.canvas = _canvas(self, width=self.SIZE + 4, height=self.SIZE + 4)
        self.canvas.pack(side="left")
        self.dot = self.canvas.create_oval(
            2, 2, self.SIZE + 2, self.SIZE + 2, fill=resolve(OFF), outline=resolve(OUTLINE)
        )
        self.label = ctk.CTkLabel(self, text=text, anchor="w")
        self.label.pack(side="left", padx=(5, 0))

    def set(self, on: bool, color: Color | None = None, text: str | None = None) -> None:
        if color is not None:
            self.on_color = color
        if text is not None and text != self.label.cget("text"):
            self.label.configure(text=text)
        self.lit = on
        self.canvas.itemconfigure(self.dot, fill=self.fill_color)

    @property
    def fill_color(self) -> str:
        return resolve(self.on_color if self.lit else OFF)


class BarGraph(ctk.CTkFrame):
    """Bargraf orizontal: valoarea curentă față de o limită (linie roșie punctată)."""

    HEIGHT = 30

    def __init__(self, master: tk.Misc, unit: str = "W") -> None:
        super().__init__(master, fg_color="transparent")
        self.unit = unit
        self.value = 0.0
        self.maximum = 1.0
        self.bar_color: Color = GREY
        self.canvas = _canvas(self, height=self.HEIGHT)
        self.canvas.pack(fill="x", expand=True)
        self.caption = ctk.CTkLabel(self, text="", anchor="w")
        self.caption.pack(anchor="w")
        self.canvas.bind("<Configure>", lambda _e: self.redraw())

    @property
    def fraction(self) -> float:
        return 0.0 if self.maximum <= 0 else self.value / self.maximum

    def set(self, value: float, maximum: float, color: Color) -> None:
        self.value, self.maximum, self.bar_color = value, maximum, color
        self.redraw()

    def redraw(self) -> None:
        c = self.canvas
        c.delete("all")
        w = max(c.winfo_width(), 60)
        h = self.HEIGHT
        full = max(self.maximum * 1.25, self.value, 1.0)  # loc și pentru depășire
        x_val = 2 + (w - 4) * min(self.value, full) / full
        x_lim = 2 + (w - 4) * self.maximum / full
        c.create_rectangle(2, 5, w - 2, h - 5, fill=resolve(TRACK), outline="")
        if self.value > 0:
            c.create_rectangle(2, 5, x_val, h - 5, fill=resolve(self.bar_color), outline="")
        c.create_line(x_lim, 0, x_lim, h, fill=resolve(RED), width=2, dash=(4, 2))
        self.caption.configure(
            text=f"{self.value:.0f} {self.unit} din {self.maximum:.0f} {self.unit} "
            f"({self.fraction:.0%}). Linia roșie e limita."
        )


class Waveform(ctk.CTkFrame):
    """Grafic în timp (waveform) pentru una sau mai multe mărimi, cu praguri punctate."""

    MARGIN = (44, 22, 12, 20)  # stânga, sus, dreapta, jos

    def __init__(
        self,
        master: tk.Misc,
        title: str,
        window_s: float = 180.0,
        height: int = 200,
        unit: str = "°C",
    ) -> None:
        super().__init__(master)
        ctk.CTkLabel(self, text=title, font=ctk.CTkFont(weight="bold")).pack(
            anchor="w", padx=10, pady=(6, 0)
        )
        self.window_s = window_s
        self.unit = unit
        self.canvas = _canvas(self, height=height)
        self.canvas.pack(fill="x", expand=True, padx=8, pady=(2, 8))
        self.series: dict[str, tuple[TimeSeries, Color]] = {}
        self.thresholds: dict[str, tuple[float, Color]] = {}
        self.now = 0.0
        self.drawn: dict[str, int] = {}  # câte puncte s-au desenat pe fiecare serie
        self.last: dict[str, float] = {}  # ultima valoare, și după ce iese din fereastră
        self.canvas.bind("<Configure>", lambda _e: self.redraw())

    def add_series(self, name: str, color: Color) -> None:
        self.series[name] = (TimeSeries(self.window_s), color)

    def set_threshold(self, name: str, value: float, color: Color) -> None:
        self.thresholds[name] = (value, color)

    def add(self, name: str, t: float, value: float) -> None:
        self.series[name][0].add(t, value)
        self.last[name] = value
        self.now = max(self.now, t)

    def redraw(self, now: float | None = None) -> None:
        if now is not None:
            self.now = max(self.now, now)
        c = self.canvas
        c.delete("all")
        w, h = max(c.winfo_width(), 200), max(c.winfo_height(), 120)
        ml, mt, mr, mb = self.MARGIN
        box = (ml, mt, w - mr, h - mb)
        text, grid = resolve(TEXT), resolve(GRID)
        for ts, _ in self.series.values():
            ts.trim(self.now)
        values = [v for ts, _ in self.series.values() for _, v in ts.points]
        values += [v for v, _ in self.thresholds.values()]
        lo, hi = value_range(values)
        small = ("TkDefaultFont", 9)
        for i in range(5):  # grila orizontală cu valori
            v = lo + (hi - lo) * i / 4
            y = scale_y(v, lo, hi, box[1], box[3])
            c.create_line(box[0], y, box[2], y, fill=grid)
            c.create_text(box[0] - 6, y, text=f"{v:.0f}", anchor="e", fill=text, font=small)
        minutes = round(self.window_s / 60)
        for i in range(minutes + 1):  # axa timpului: -3 min … acum
            x = box[2] - (box[2] - box[0]) * i / max(minutes, 1)
            label = "acum" if i == 0 else f"-{i} min"
            c.create_text(  # „acum” se aliniază la dreapta, ca să nu fie tăiat
                x, box[3] + 4, text=label, anchor="ne" if i == 0 else "n", fill=text, font=small
            )
        for name, (value, color) in self.thresholds.items():
            y = scale_y(value, lo, hi, box[1], box[3])
            c.create_line(box[0], y, box[2], y, fill=resolve(color), dash=(6, 3), width=1)
            c.create_text(
                box[2] - 2,
                y - 2,
                text=f"{name} {value:g}",
                anchor="se",
                fill=resolve(color),
                font=small,
            )
        x_legend = box[0]
        for name, (ts, color) in self.series.items():
            pts = polyline(ts.points, self.now, self.window_s, lo, hi, box)
            self.drawn[name] = len(pts) // 2
            if len(pts) >= 4:
                c.create_line(*pts, fill=resolve(color), width=2)
            elif len(pts) == 2:
                x, y = pts
                c.create_oval(x - 3, y - 3, x + 3, y + 3, fill=resolve(color), outline="")
            latest = self.last.get(name)
            last = "fără date" if latest is None else f"{latest:.1f} {self.unit}"
            c.create_line(x_legend, 9, x_legend + 18, 9, fill=resolve(color), width=3)
            item = c.create_text(
                x_legend + 22, 9, text=f"{name}: {last}", anchor="w", fill=text, font=small
            )
            bbox = c.bbox(item)
            x_legend = (bbox[2] if bbox else x_legend + 120) + 18


class StateIcon(ctk.CTkFrame):
    """Imaginea asociată stării: lacăt, ușă deschisă, flacără. Se schimbă cu starea."""

    SIZE = 72
    KINDS = ("lock_closed", "lock_open", "door_open", "flame_on", "flame_off", "unknown")

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, fg_color="transparent")
        self.canvas = _canvas(self, width=self.SIZE, height=self.SIZE)
        self.canvas.pack()
        self.kind = ""
        self.color: Color = GREY
        self.show("unknown", GREY)

    def show(self, kind: str, color: Color) -> None:
        if kind not in self.KINDS:
            raise ValueError(f"Pictogramă necunoscută: {kind}")
        if (kind, color) == (self.kind, self.color):
            return
        self.kind, self.color = kind, color
        c = self.canvas
        c.delete("all")
        fill, bg = resolve(color), _background(self)
        if kind in ("lock_closed", "lock_open"):
            if kind == "lock_closed":
                c.create_arc(22, 8, 50, 40, start=0, extent=180, style="arc", outline=fill, width=6)
                c.create_line(22, 24, 22, 34, fill=fill, width=6)
                c.create_line(50, 24, 50, 34, fill=fill, width=6)
            else:  # toarta ridicată, partea dreaptă liberă
                c.create_arc(22, 0, 50, 32, start=0, extent=180, style="arc", outline=fill, width=6)
                c.create_line(22, 16, 22, 34, fill=fill, width=6)
                c.create_line(50, 16, 50, 22, fill=fill, width=6)
            c.create_rectangle(14, 32, 58, 66, fill=fill, outline="")
            c.create_oval(31, 41, 41, 51, fill=bg, outline="")
            c.create_rectangle(34, 48, 38, 58, fill=bg, outline="")
        elif kind == "door_open":
            c.create_rectangle(16, 6, 56, 68, outline=fill, width=3)
            c.create_polygon(16, 6, 40, 14, 40, 64, 16, 68, fill=fill, outline="")
            c.create_oval(33, 36, 38, 41, fill=bg, outline="")
        elif kind in ("flame_on", "flame_off"):
            outer = [36, 4, 50, 22, 58, 40, 54, 58, 36, 68, 18, 58, 14, 40, 24, 26, 28, 36, 32, 18]
            if kind == "flame_on":
                c.create_polygon(outer, fill=fill, outline="", smooth=True)
                inner = [36, 30, 45, 44, 44, 58, 36, 63, 28, 58, 27, 46]
                c.create_polygon(inner, fill=resolve(YELLOW), outline="", smooth=True)
            else:
                c.create_polygon(outer, fill="", outline=fill, width=3, smooth=True)
                c.create_line(12, 64, 60, 8, fill=resolve(RED), width=4)
        else:
            c.create_oval(10, 10, 62, 62, outline=fill, width=3)
            c.create_text(36, 36, text="?", fill=fill, font=("TkDefaultFont", 26, "bold"))
