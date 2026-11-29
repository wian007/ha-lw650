"""Tests for the pure label/TSPL code (no Home Assistant needed)."""
import datetime as dt
import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location(
    "lw650_label", Path(__file__).parents[1] / "custom_components" / "lw650" / "label.py"
)
label = importlib.util.module_from_spec(_spec)
import sys
sys.modules["lw650_label"] = label
_spec.loader.exec_module(label)


def test_labels_needed():
    assert label.labels_needed(6, True) == 3
    assert label.labels_needed(5, True) == 3
    assert label.labels_needed(1, True) == 1
    assert label.labels_needed(4, False) == 4
    assert label.labels_needed(0, False) == 1


def test_format_date():
    assert label.format_date(dt.date(2026, 11, 29)) == "29-11-2026"


def test_job_layout_matches_confirmed_page():
    data, count, img = label.build_job(text="Ingevroren", date=dt.date(2026, 11, 29), pieces=6)
    assert count == 3
    assert img.size == (711, 224)  # 89 x 28 mm at 203 dpi, landscape
    header = (
        b"SIZE 28 mm,89 mm\r\nGAP 3 mm,0 mm\r\nDENSITY 8\r\nDIRECTION 1\r\nCLS\r\n"
        b"BITMAP 0,0,28,711,0,"
    )
    assert data.startswith(header)
    assert data.endswith(b"\r\nPRINT 3,1\r\n")
    raster = data[len(header):-len(b"\r\nPRINT 3,1\r\n")]
    assert len(raster) == 28 * 711
    # mostly white (0xFF = no dots), but there is ink
    assert raster.count(0xFF) > len(raster) * 0.6
    assert any(b != 0xFF for b in raster)


def test_invert_flips_bits():
    spec = label.LabelSpec()
    img = label.render_label(["X"], spec, half=False)
    normal = label.to_tspl(img, spec, 1)
    inverted = label.to_tspl(img, spec, 1, invert=True)
    head = normal.index(b"BITMAP 0,0,28,711,0,") + len(b"BITMAP 0,0,28,711,0,")
    tail = len(b"\r\nPRINT 1,1\r\n")
    a, b = normal[head:-tail], inverted[head:-tail]
    assert len(a) == len(b)
    assert all(x ^ y == 0xFF for x, y in zip(a, b))


def test_half_label_has_cut_line_and_two_texts():
    spec = label.LabelSpec()
    img = label.render_label(["Soep"], spec, half=True)
    w, h = img.size
    px = img.load()
    middle = sum(1 for y in range(h) if px[w // 2, y] == 0)
    assert middle > h * 0.3  # dashed line
    left = sum(1 for x in range(0, w // 2 - 20) for y in range(h) if px[x, y] == 0)
    right = sum(1 for x in range(w // 2 + 20, w) for y in range(h) if px[x, y] == 0)
    assert left > 0 and abs(left - right) / left < 0.1


def test_long_text_shrinks_to_fit():
    spec = label.LabelSpec()
    img = label.render_label(["Erwtensoep met rookworst en spek"], spec, half=True)
    w, h = img.size
    px = img.load()
    # nothing drawn in the 1 mm strip at the outer edges
    edge = round(spec.dots_per_mm)
    assert not any(px[x, y] == 0 for x in range(edge) for y in range(h))
    assert not any(px[x, y] == 0 for x in range(w - edge, w) for y in range(h))
