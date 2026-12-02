"""Constants for the LW650 label printer integration."""
from __future__ import annotations

DOMAIN = "lw650"

CONF_ADDRESS = "address"
CONF_NAME = "name"

# Options (printer and roll settings)
CONF_LABEL_WIDTH = "label_width"
CONF_LABEL_LENGTH = "label_length"
CONF_GAP = "gap"
CONF_DENSITY = "density"
CONF_DIRECTION = "direction"
CONF_INVERT = "invert"
CONF_CHUNK_SIZE = "chunk_size"
CONF_CHUNK_DELAY = "chunk_delay_ms"
CONF_DEFAULT = "default_printer"

DEFAULT_NAME = "LW650"
DEFAULTS = {
    CONF_LABEL_WIDTH: 28.0,
    CONF_LABEL_LENGTH: 89.0,
    CONF_GAP: 3.0,
    CONF_DENSITY: 8,
    CONF_DIRECTION: 1,
    CONF_INVERT: False,
    CONF_CHUNK_SIZE: 180,
    CONF_CHUNK_DELAY: 15,
    CONF_DEFAULT: False,
}

# The LW650 advertises FEE7. Web Bluetooth only exposed these services on the
# phone, and the first writable characteristic among them worked, so we use
# the same order of preference here.
PRINTER_SERVICES = [
    "0000fee7-0000-1000-8000-00805f9b34fb",
    "0000ff00-0000-1000-8000-00805f9b34fb",
    "0000af30-0000-1000-8000-00805f9b34fb",
    "000018f0-0000-1000-8000-00805f9b34fb",
    "0000ae30-0000-1000-8000-00805f9b34fb",
    "0000ffe0-0000-1000-8000-00805f9b34fb",
    "0000fff0-0000-1000-8000-00805f9b34fb",
    "49535343-fe7d-4ae5-8fa9-9fafd205e455",
    "e7810a71-73ae-499d-8c15-faa9aef0c3f2",
]

SERVICE_PRINT = "print_label"
ATTR_ENTRY = "config_entry_id"
ATTR_TEXT = "text"
ATTR_DATE = "date"
ATTR_SHOW_DATE = "show_date"
ATTR_EXTRA = "extra"
ATTR_HALF = "half"
ATTR_QUANTITY = "quantity"
