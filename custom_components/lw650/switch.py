"""Switches: two stickers per label, and the date on the label."""
from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from .entity import LW650FormEntity
from .runtime import LW650ConfigEntry


async def async_setup_entry(hass: HomeAssistant, entry: LW650ConfigEntry, add: AddEntitiesCallback) -> None:
    add([LW650Switch(entry, "half", "mdi:content-cut"), LW650Switch(entry, "show_date", "mdi:calendar-today")])


class LW650Switch(LW650FormEntity, SwitchEntity, RestoreEntity):
    def __init__(self, entry: LW650ConfigEntry, key: str, icon: str) -> None:
        super().__init__(entry, key)
        self._form_key = key
        self._attr_icon = icon

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        last = await self.async_get_last_state()
        if last is not None and last.state in ("on", "off"):
            self._data.form[self._form_key] = last.state == "on"

    @property
    def is_on(self) -> bool:
        return bool(self._data.form[self._form_key])

    async def async_turn_on(self, **kwargs: Any) -> None:
        self._data.set_form(self._form_key, True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        self._data.set_form(self._form_key, False)
