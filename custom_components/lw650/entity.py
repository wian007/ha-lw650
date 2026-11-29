"""Base entity: one device per printer."""
from __future__ import annotations

from homeassistant.helpers.device_registry import CONNECTION_BLUETOOTH, DeviceInfo
from homeassistant.helpers.entity import Entity

from .const import DOMAIN
from .runtime import LW650ConfigEntry


class LW650Entity(Entity):
    _attr_has_entity_name = True

    def __init__(self, entry: LW650ConfigEntry, key: str) -> None:
        self._entry = entry
        self._data = entry.runtime_data
        address = self._data.printer.address
        self._attr_unique_id = f"{address}_{key}"
        self._attr_translation_key = key
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, address)},
            connections={(CONNECTION_BLUETOOTH, address)},
            name=entry.title,
            manufacturer="123inkt",
            model="LW650",
        )


class LW650FormEntity(LW650Entity):
    """An entity that edits one value of the print form."""

    _form_key: str

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.async_on_remove(self._data.add_listener(self.async_write_ha_state))
