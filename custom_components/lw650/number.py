"""Number field: how many stickers to print."""
from __future__ import annotations

from homeassistant.components.number import NumberMode, RestoreNumber
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .entity import LW650FormEntity
from .runtime import LW650ConfigEntry


async def async_setup_entry(hass: HomeAssistant, entry: LW650ConfigEntry, add: AddEntitiesCallback) -> None:
    add([LW650Quantity(entry)])


class LW650Quantity(LW650FormEntity, RestoreNumber):
    _attr_icon = "mdi:counter"
    _attr_native_min_value = 1
    _attr_native_max_value = 50
    _attr_native_step = 1
    _attr_mode = NumberMode.BOX
    _attr_native_unit_of_measurement = "stickers"

    def __init__(self, entry: LW650ConfigEntry) -> None:
        super().__init__(entry, "quantity")
        self._form_key = "quantity"

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        last = await self.async_get_last_number_data()
        if last is not None and last.native_value is not None:
            self._data.form["quantity"] = int(last.native_value)

    @property
    def native_value(self) -> float:
        return self._data.form["quantity"]

    async def async_set_native_value(self, value: float) -> None:
        self._data.set_form("quantity", int(value))
