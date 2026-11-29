"""Text fields: the label text and the extra line."""
from __future__ import annotations

from homeassistant.components.text import TextEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from .entity import LW650FormEntity
from .runtime import LW650ConfigEntry


async def async_setup_entry(hass: HomeAssistant, entry: LW650ConfigEntry, add: AddEntitiesCallback) -> None:
    add([LW650Text(entry, "text", "mdi:format-text"), LW650Text(entry, "extra", "mdi:text-short")])


class LW650Text(LW650FormEntity, TextEntity, RestoreEntity):
    _attr_native_max = 40

    def __init__(self, entry: LW650ConfigEntry, key: str, icon: str) -> None:
        super().__init__(entry, key)
        self._form_key = key
        self._attr_icon = icon

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        last = await self.async_get_last_state()
        if last is not None and last.state not in ("unknown", "unavailable"):
            self._data.form[self._form_key] = last.state

    @property
    def native_value(self) -> str:
        return self._data.form[self._form_key]

    async def async_set_value(self, value: str) -> None:
        self._data.set_form(self._form_key, value)
