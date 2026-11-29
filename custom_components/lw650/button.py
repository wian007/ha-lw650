"""The Print button: prints with the values in the dashboard fields."""
from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util import dt as dt_util

from .entity import LW650Entity
from .runtime import LW650ConfigEntry, async_print


async def async_setup_entry(hass: HomeAssistant, entry: LW650ConfigEntry, add: AddEntitiesCallback) -> None:
    add([LW650PrintButton(entry)])


class LW650PrintButton(LW650Entity, ButtonEntity):
    _attr_icon = "mdi:printer"

    def __init__(self, entry: LW650ConfigEntry) -> None:
        super().__init__(entry, "print")

    async def async_press(self) -> None:
        form = self._data.form
        await async_print(
            self.hass,
            self._entry,
            text=form["text"],
            extra=form["extra"],
            quantity=form["quantity"],
            half=form["half"],
            date=dt_util.now().date() if form["show_date"] else None,
        )
