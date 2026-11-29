"""Per-printer runtime data and the one print routine that the action and the
dashboard button both use."""
from __future__ import annotations

import datetime as dt
import logging
from dataclasses import dataclass, field
from typing import Any, Callable

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError

from .const import (
    CONF_CHUNK_DELAY,
    CONF_CHUNK_SIZE,
    CONF_DENSITY,
    CONF_DIRECTION,
    CONF_GAP,
    CONF_INVERT,
    CONF_LABEL_LENGTH,
    CONF_LABEL_WIDTH,
    DEFAULTS,
)
from .label import LabelSpec, build_job
from .printer import LW650Printer, PrinterError

_LOGGER = logging.getLogger(__name__)

# What the dashboard fields hold; the button prints with these values.
FORM_DEFAULTS: dict[str, Any] = {
    "text": "Ingevroren",
    "extra": "",
    "quantity": 2,
    "half": True,
    "show_date": True,
}


@dataclass
class LW650Data:
    printer: LW650Printer
    form: dict[str, Any] = field(default_factory=lambda: dict(FORM_DEFAULTS))
    _listeners: list[Callable[[], None]] = field(default_factory=list)

    def set_form(self, key: str, value: Any) -> None:
        self.form[key] = value
        for listener in list(self._listeners):
            listener()

    def add_listener(self, listener: Callable[[], None]) -> Callable[[], None]:
        self._listeners.append(listener)
        return lambda: self._listeners.remove(listener)


type LW650ConfigEntry = ConfigEntry[LW650Data]


def option(entry: ConfigEntry, key: str) -> Any:
    return entry.options.get(key, DEFAULTS[key])


def label_spec(entry: ConfigEntry) -> LabelSpec:
    return LabelSpec(
        width_mm=float(option(entry, CONF_LABEL_WIDTH)),
        length_mm=float(option(entry, CONF_LABEL_LENGTH)),
        gap_mm=float(option(entry, CONF_GAP)),
        density=int(option(entry, CONF_DENSITY)),
        direction=int(option(entry, CONF_DIRECTION)),
    )


async def async_print(
    hass: HomeAssistant,
    entry: LW650ConfigEntry,
    *,
    text: str,
    extra: str,
    quantity: int,
    half: bool,
    date: dt.date | None,
) -> dict[str, int]:
    """Render and send one job. Raises HomeAssistantError for the UI."""
    if not (text.strip() or extra.strip() or date):
        raise ServiceValidationError("The label is empty: give a text, an extra line or the date.")
    data, labels, _ = await hass.async_add_executor_job(
        lambda: build_job(
            text=text,
            date=date,
            extra=extra,
            half=half,
            pieces=int(quantity),
            spec=label_spec(entry),
            invert=bool(option(entry, CONF_INVERT)),
        )
    )
    printer = entry.runtime_data.printer
    try:
        await printer.async_send(
            data,
            chunk_size=int(option(entry, CONF_CHUNK_SIZE)),
            delay_ms=int(option(entry, CONF_CHUNK_DELAY)),
        )
    except PrinterError as err:
        raise HomeAssistantError(str(err)) from err
    _LOGGER.info("Printed %d label(s) on %s", labels, printer.name)
    return {"labels": labels, "bytes": len(data)}
