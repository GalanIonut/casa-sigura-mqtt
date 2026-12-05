"""Calculele pentru grafice (fără Tk): seriile de timp și transformarea în pixeli.

Separat de widget-uri ca să se poată testa direct.
"""

from __future__ import annotations

import math
from collections import deque
from collections.abc import Iterable
from dataclasses import dataclass, field


@dataclass
class TimeSeries:
    """Valorile unei mărimi în ultimele `window_s` secunde (buffer circular)."""

    window_s: float = 180.0
    points: deque[tuple[float, float]] = field(default_factory=deque)

    def add(self, t: float, value: float) -> None:
        if self.points and t < self.points[-1][0]:
            return  # ignorăm un timp care merge înapoi
        self.points.append((t, value))
        self.trim(t)

    def trim(self, now: float) -> None:
        limit = now - self.window_s
        while self.points and self.points[0][0] < limit:
            self.points.popleft()

    @property
    def last(self) -> float | None:
        return self.points[-1][1] if self.points else None


def value_range(
    values: Iterable[float], min_span: float = 10.0, pad: float = 0.1
) -> tuple[float, float]:
    """Domeniul axei Y care cuprinde toate valorile, cu o margine și o întindere minimă.

    Valorile infinite sau NaN sunt ignorate; dacă întinderea nu e finită, domeniul e implicit.
    """
    vals = [v for v in values if math.isfinite(v)]
    if not vals:
        return 0.0, min_span
    lo, hi = min(vals), max(vals)
    if hi - lo < min_span:
        mid = (hi + lo) / 2
        lo, hi = mid - min_span / 2, mid + min_span / 2
    margin = (hi - lo) * pad
    lo, hi = lo - margin, hi + margin
    if not math.isfinite(hi - lo):  # marginea a depășit limita float
        return 0.0, min_span
    return lo, hi


def scale_y(value: float, lo: float, hi: float, top: float, bottom: float) -> float:
    """Valoare → coordonată Y pe ecran (Y crește în jos)."""
    if hi <= lo:
        return bottom
    frac = (value - lo) / (hi - lo)
    return bottom - frac * (bottom - top)


def polyline(
    points: Iterable[tuple[float, float]],
    now: float,
    window_s: float,
    lo: float,
    hi: float,
    box: tuple[float, float, float, float],
) -> list[float]:
    """Punctele (t, valoare) → listă plată [x0, y0, x1, y1, …] în dreptunghiul `box`.

    `box` = (stânga, sus, dreapta, jos). Momentul `now` cade pe marginea din dreapta.
    """
    left, top, right, bottom = box
    width = right - left
    out: list[float] = []
    for t, v in points:
        x = right - (now - t) / window_s * width
        if x < left:
            continue
        out.extend((x, scale_y(v, lo, hi, top, bottom)))
    return out
