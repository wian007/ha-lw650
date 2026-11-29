"""Label rendering and TSPL encoding for the 123inkt LW650.

Pure functions, no Home Assistant imports, so they can be tested on their own.
The byte layout matches the web page (label-print /ble) that was confirmed on
the real printer on 29-11-2026: SIZE / GAP / DENSITY / DIRECTION / CLS /
BITMAP mode 0 (bit 0 = black) / PRINT.
"""
from __future__ import annotations

import datetime as dt
import math
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FONT_PATH = Path(__file__).parent / "fonts" / "DejaVuSans-Bold.ttf"


@dataclass(frozen=True)
class LabelSpec:
    """Label roll and printer settings."""

    width_mm: float = 28.0    # across the print head
    length_mm: float = 89.0   # along the feed direction
    gap_mm: float = 3.0
    dpi: int = 203
    density: int = 8          # 1-15
    direction: int = 1        # 1 normal, 0 rotated 180 degrees

    @property
    def dots_per_mm(self) -> float:
        return self.dpi / 25.4


def format_date(value: dt.date) -> str:
    """Return the date as dd-mm-yyyy."""
    return value.strftime("%d-%m-%Y")


def labels_needed(pieces: int, half: bool) -> int:
    """Number of physical labels for `pieces` stickers."""
    return max(1, math.ceil(max(1, pieces) / (2 if half else 1)))


def _fit_font(draw: ImageDraw.ImageDraw, text: str, max_w: float, max_h: float) -> ImageFont.FreeTypeFont:
    size = max(8, int(max_h))
    while size > 8:
        font = ImageFont.truetype(str(FONT_PATH), size)
        left, top, right, bottom = draw.textbbox((0, 0), text, font=font)
        if right - left <= max_w and bottom - top <= max_h:
            return font
        size -= 1
    return ImageFont.truetype(str(FONT_PATH), 8)


def render_label(lines: list[str], spec: LabelSpec, *, half: bool, date_line: str | None = None) -> Image.Image:
    """Draw the label in landscape (length x width), 1-bit, white background.

    `date_line` is drawn a bit larger than the other lines. With `half` the
    label holds the same text twice with a dashed cut line in the middle.
    """
    mm = spec.dots_per_mm
    width = round(spec.length_mm * mm)
    height = round(spec.width_mm * mm)
    img = Image.new("1", (width, height), 1)
    draw = ImageDraw.Draw(img)

    lines = [line for line in lines if line]
    parts = 2 if half else 1
    part_w = width / parts
    margin = 2 * mm
    usable_h = height - 2 * margin
    usable_w = part_w - 2 * margin - (4 * mm if half else 0)
    weights = [1.15 if line == date_line else 0.9 for line in lines]
    total = sum(weights) or 1.0

    fonts = []
    for line, weight in zip(lines, weights):
        box = usable_h * weight / total
        fonts.append((line, box, _fit_font(draw, line, usable_w, box * 0.82)))

    for part in range(parts):
        cx = part_w * part + part_w / 2
        y = margin
        for line, box, font in fonts:
            draw.text((cx, y + box / 2), line, font=font, fill=0, anchor="mm")
            y += box

    if half:
        x = width // 2
        dash = max(4, round(1.2 * mm))
        line_w = max(2, round(0.35 * mm))
        y = round(mm)
        while y < height - mm:
            draw.line([(x, y), (x, min(y + dash, height - mm))], fill=0, width=line_w)
            y += 2 * dash
    return img


def to_tspl(img: Image.Image, spec: LabelSpec, copies: int, *, invert: bool = False) -> bytes:
    """Encode a landscape label image as one TSPL job printing `copies` labels."""
    # The print head sees the label width, so rotate the landscape design 90 degrees
    # (same orientation as the web page: target (x, y) = source (y, h-1-x)).
    head = img.convert("1").rotate(90, expand=True)
    w, h = head.size
    width_bytes = math.ceil(w / 8)
    raster = bytearray([0x00 if invert else 0xFF]) * (width_bytes * h)
    pixels = head.load()
    for y in range(h):
        row = y * width_bytes
        for x in range(w):
            if pixels[x, y] == 0:  # black
                bit = 0x80 >> (x & 7)
                if invert:
                    raster[row + (x >> 3)] |= bit
                else:
                    raster[row + (x >> 3)] &= ~bit & 0xFF
    header = (
        f"SIZE {spec.width_mm:g} mm,{spec.length_mm:g} mm\r\n"
        f"GAP {spec.gap_mm:g} mm,0 mm\r\n"
        f"DENSITY {spec.density}\r\n"
        f"DIRECTION {spec.direction}\r\n"
        "CLS\r\n"
        f"BITMAP 0,0,{width_bytes},{h},0,"
    ).encode("ascii")
    return header + bytes(raster) + f"\r\nPRINT {max(1, copies)},1\r\n".encode("ascii")


def build_job(
    *,
    text: str,
    date: dt.date | None,
    extra: str = "",
    half: bool = True,
    pieces: int = 2,
    spec: LabelSpec | None = None,
    invert: bool = False,
) -> tuple[bytes, int, Image.Image]:
    """Render and encode a whole print job. Returns (bytes, labels, image)."""
    spec = spec or LabelSpec()
    date_line = format_date(date) if date else None
    img = render_label([text.strip(), date_line or "", extra.strip()], spec, half=half, date_line=date_line)
    count = labels_needed(pieces, half)
    return to_tspl(img, spec, count, invert=invert), count, img
