"""123inkt LW650 label printer over Bluetooth.

Offers the action `lw650.print_label`: text, optional date and extra line,
two stickers per label (cut in half) or one, and the number of stickers.
"""
from __future__ import annotations

import datetime as dt
import logging

import voluptuous as vol
from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.core import HomeAssistant, ServiceCall, ServiceResponse, SupportsResponse
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.util import dt as dt_util

from .const import (
    ATTR_DATE,
    ATTR_ENTRY,
    ATTR_EXTRA,
    ATTR_HALF,
    ATTR_QUANTITY,
    ATTR_SHOW_DATE,
    ATTR_TEXT,
    CONF_ADDRESS,
    CONF_CHUNK_DELAY,
    CONF_CHUNK_SIZE,
    CONF_DENSITY,
    CONF_DIRECTION,
    CONF_GAP,
    CONF_INVERT,
    CONF_LABEL_LENGTH,
    CONF_LABEL_WIDTH,
    CONF_NAME,
    DEFAULT_NAME,
    DEFAULTS,
    DOMAIN,
    SERVICE_PRINT,
)
from .label import LabelSpec, build_job
from .printer import LW650Printer, PrinterError

_LOGGER = logging.getLogger(__name__)

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

PRINT_SCHEMA = vol.Schema(
    {
        vol.Optional(ATTR_ENTRY): cv.string,
        vol.Optional(ATTR_TEXT, default=""): cv.string,
        vol.Optional(ATTR_DATE): cv.date,
        vol.Optional(ATTR_SHOW_DATE, default=True): cv.boolean,
        vol.Optional(ATTR_EXTRA, default=""): cv.string,
        vol.Optional(ATTR_HALF, default=True): cv.boolean,
        vol.Optional(ATTR_QUANTITY, default=2): vol.All(vol.Coerce(int), vol.Range(min=1, max=100)),
    }
)


def _option(entry: ConfigEntry, key: str):
    return entry.options.get(key, DEFAULTS[key])


def _spec(entry: ConfigEntry) -> LabelSpec:
    return LabelSpec(
        width_mm=float(_option(entry, CONF_LABEL_WIDTH)),
        length_mm=float(_option(entry, CONF_LABEL_LENGTH)),
        gap_mm=float(_option(entry, CONF_GAP)),
        density=int(_option(entry, CONF_DENSITY)),
        direction=int(_option(entry, CONF_DIRECTION)),
    )


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    """Register the print action once for all printers."""

    async def handle_print(call: ServiceCall) -> ServiceResponse:
        entries = [
            e for e in hass.config_entries.async_entries(DOMAIN) if e.state is ConfigEntryState.LOADED
        ]
        if not entries:
            raise ServiceValidationError("No LW650 printer is set up.")
        entry_id = call.data.get(ATTR_ENTRY)
        if entry_id:
            entry = next((e for e in entries if e.entry_id == entry_id), None)
            if entry is None:
                raise ServiceValidationError(f"Unknown LW650 printer: {entry_id}")
        elif len(entries) == 1:
            entry = entries[0]
        else:
            raise ServiceValidationError("Several LW650 printers are set up; choose one with config_entry_id.")

        text: str = call.data[ATTR_TEXT]
        extra: str = call.data[ATTR_EXTRA]
        show_date: bool = call.data[ATTR_SHOW_DATE]
        date: dt.date | None = None
        if show_date:
            date = call.data.get(ATTR_DATE) or dt_util.now().date()
        if not (text.strip() or extra.strip() or date):
            raise ServiceValidationError("The label is empty: give a text, an extra line or the date.")

        data, labels, _ = await hass.async_add_executor_job(
            lambda: build_job(
                text=text,
                date=date,
                extra=extra,
                half=call.data[ATTR_HALF],
                pieces=call.data[ATTR_QUANTITY],
                spec=_spec(entry),
                invert=bool(_option(entry, CONF_INVERT)),
            )
        )
        printer: LW650Printer = entry.runtime_data
        try:
            await printer.async_send(
                data,
                chunk_size=int(_option(entry, CONF_CHUNK_SIZE)),
                delay_ms=int(_option(entry, CONF_CHUNK_DELAY)),
            )
        except PrinterError as err:
            raise HomeAssistantError(str(err)) from err
        _LOGGER.info("Printed %d label(s) on %s", labels, printer.name)
        return {"labels": labels, "bytes": len(data)}

    hass.services.async_register(
        DOMAIN, SERVICE_PRINT, handle_print, schema=PRINT_SCHEMA, supports_response=SupportsResponse.OPTIONAL
    )
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    entry.runtime_data = LW650Printer(
        hass, entry.data[CONF_ADDRESS].upper(), entry.data.get(CONF_NAME, DEFAULT_NAME)
    )
    entry.async_on_unload(entry.add_update_listener(_async_reload))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    return True


async def _async_reload(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)
