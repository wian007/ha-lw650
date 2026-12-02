"""123inkt LW650 label printer over Bluetooth.

Offers the action `lw650.print_label` (text, optional date and extra line,
two stickers per label or one, number of stickers) and a device with
dashboard fields and a Print button that use the same routine.
"""
from __future__ import annotations

import datetime as dt

import voluptuous as vol
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, ServiceCall, ServiceResponse, SupportsResponse
from homeassistant.exceptions import ServiceValidationError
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
    CONF_DEFAULT,
    CONF_NAME,
    DEFAULT_NAME,
    DOMAIN,
    SERVICE_PRINT,
)
from .printer import LW650Printer
from .runtime import LW650ConfigEntry, LW650Data, async_print

PLATFORMS = [Platform.BUTTON, Platform.NUMBER, Platform.SWITCH, Platform.TEXT]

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
            defaults = [e for e in entries if e.options.get(CONF_DEFAULT)]
            if len(defaults) != 1:
                raise ServiceValidationError(
                    "Several label printers are set up. Mark one as default printer "
                    "(Configure on the integration) or choose one with config_entry_id."
                )
            entry = defaults[0]

        date: dt.date | None = None
        if call.data[ATTR_SHOW_DATE]:
            date = call.data.get(ATTR_DATE) or dt_util.now().date()
        return await async_print(
            hass,
            entry,
            text=call.data[ATTR_TEXT],
            extra=call.data[ATTR_EXTRA],
            quantity=call.data[ATTR_QUANTITY],
            half=call.data[ATTR_HALF],
            date=date,
        )

    hass.services.async_register(
        DOMAIN, SERVICE_PRINT, handle_print, schema=PRINT_SCHEMA, supports_response=SupportsResponse.OPTIONAL
    )
    return True


async def async_setup_entry(hass: HomeAssistant, entry: LW650ConfigEntry) -> bool:
    entry.runtime_data = LW650Data(
        LW650Printer(hass, entry.data[CONF_ADDRESS].upper(), entry.data.get(CONF_NAME, DEFAULT_NAME))
    )
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_reload))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: LW650ConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def _async_reload(hass: HomeAssistant, entry: LW650ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)
