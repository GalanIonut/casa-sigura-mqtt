from casa_sigura.common.chart import TimeSeries, polyline, scale_y, value_range


def test_time_series_keeps_only_the_window() -> None:
    ts = TimeSeries(window_s=10)
    for t in range(0, 30, 2):
        ts.add(float(t), float(t))
    assert [t for t, _ in ts.points] == [18.0, 20.0, 22.0, 24.0, 26.0, 28.0]
    assert ts.last == 28.0


def test_time_series_ignores_time_going_backwards() -> None:
    ts = TimeSeries()
    ts.add(5.0, 1.0)
    ts.add(4.0, 2.0)
    assert list(ts.points) == [(5.0, 1.0)]
    assert TimeSeries().last is None


def test_value_range_covers_values_with_margin_and_min_span() -> None:
    lo, hi = value_range([20.0, 30.0, 75.0])
    assert lo < 20.0 and hi > 75.0
    lo, hi = value_range([22.0, 22.0])  # o singură valoare: întindere minimă
    assert hi - lo >= 10.0 and lo < 22.0 < hi
    assert value_range([]) == (0.0, 10.0)


def test_scale_y_maps_low_to_bottom_and_high_to_top() -> None:
    assert scale_y(0, 0, 100, top=10, bottom=110) == 110
    assert scale_y(100, 0, 100, top=10, bottom=110) == 10
    assert scale_y(50, 0, 100, top=10, bottom=110) == 60
    assert scale_y(5, 5, 5, top=10, bottom=110) == 110  # domeniu degenerat


def test_polyline_places_now_at_right_edge_and_drops_old_points() -> None:
    pts = [(0.0, 0.0), (90.0, 50.0), (180.0, 100.0)]
    flat = polyline(pts, now=180.0, window_s=180.0, lo=0, hi=100, box=(0, 0, 180, 100))
    assert flat == [0.0, 100.0, 90.0, 50.0, 180.0, 0.0]
    flat = polyline(pts, now=270.0, window_s=180.0, lo=0, hi=100, box=(0, 0, 180, 100))
    assert flat[:2] == [0.0, 50.0]  # punctul de la t=0 a ieșit din fereastră
    assert len(flat) == 4
