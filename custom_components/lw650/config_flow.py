"""Config flow: find the LW650 via Bluetooth (or type its address), plus options."""
from __future__ import annotations

import re
from typing import Any

import voluptuous as vol
from homeassistant.components.bluetooth import (
    BluetoothServiceInfoBleak,
    async_discovered_service_info,
)
from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import callback
from homeassistant.helpers.selector import (
    BooleanSelector,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
)

from .const import (
    CONF_ADDRESS,
    CONF_CHUNK_DELAY,
    CONF_CHUNK_SIZE,
    CONF_DEFAULT,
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
    PRINTER_SERVICES,
)

MANUAL = "manual"
MAC_RE = re.compile(r"^([0-9A-F]{2}:){5}[0-9A-F]{2}$")


def _looks_like_printer(info: BluetoothServiceInfoBleak) -> bool:
    uuids = {u.lower() for u in info.service_uuids}
    return bool(uuids & set(PRINTER_SERVICES)) or "lw650" in (info.name or "").lower()


class LW650ConfigFlow(ConfigFlow, domain=DOMAIN):
    """Set up one LW650."""

    VERSION = 1

    def __init__(self) -> None:
        self._discovered: BluetoothServiceInfoBleak | None = None

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return LW650OptionsFlow()

    async def async_step_bluetooth(self, discovery_info: BluetoothServiceInfoBleak) -> ConfigFlowResult:
        await self.async_set_unique_id(discovery_info.address.upper())
        self._abort_if_unique_id_configured()
        self._discovered = discovery_info
        self.context["title_placeholders"] = {"name": discovery_info.name or discovery_info.address}
        return await self.async_step_confirm()

    async def async_step_confirm(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        assert self._discovered is not None
        if user_input is not None:
            return await self._create(self._discovered.address, user_input.get(CONF_NAME) or DEFAULT_NAME)
        return self.async_show_form(
            step_id="confirm",
            data_schema=vol.Schema({vol.Optional(CONF_NAME, default=DEFAULT_NAME): str}),
            description_placeholders={"address": self._discovered.address},
        )

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            if user_input[CONF_ADDRESS] == MANUAL:
                return await self.async_step_manual()
            return await self._create(user_input[CONF_ADDRESS], user_input.get(CONF_NAME) or DEFAULT_NAME)

        configured = self._async_current_ids(include_ignore=False)
        found = [
            info
            for info in async_discovered_service_info(self.hass, connectable=True)
            if info.address.upper() not in configured and _looks_like_printer(info)
        ]
        if not found:
            return await self.async_step_manual()
        options = [
            SelectOptionDict(value=i.address, label=f"{i.name or 'naamloos'} ({i.address}, {i.rssi} dBm)")
            for i in found
        ] + [SelectOptionDict(value=MANUAL, label="Adres zelf invullen")]
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_ADDRESS): SelectSelector(
                        SelectSelectorConfig(options=options, mode=SelectSelectorMode.LIST)
                    ),
                    vol.Optional(CONF_NAME, default=DEFAULT_NAME): str,
                }
            ),
        )

    async def async_step_manual(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            address = user_input[CONF_ADDRESS].strip().upper()
            if MAC_RE.match(address):
                return await self._create(address, user_input.get(CONF_NAME) or DEFAULT_NAME)
            errors[CONF_ADDRESS] = "invalid_address"
        return self.async_show_form(
            step_id="manual",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_ADDRESS): str,
                    vol.Optional(CONF_NAME, default=DEFAULT_NAME): str,
                }
            ),
            errors=errors,
        )

    async def _create(self, address: str, name: str) -> ConfigFlowResult:
        address = address.upper()
        await self.async_set_unique_id(address)
        self._abort_if_unique_id_configured()
        return self.async_create_entry(title=name, data={CONF_ADDRESS: address, CONF_NAME: name})


def _num(minimum: float, maximum: float, step: float, unit: str | None = None) -> NumberSelector:
    config = NumberSelectorConfig(min=minimum, max=maximum, step=step, mode=NumberSelectorMode.BOX)
    if unit:
        config["unit_of_measurement"] = unit
    return NumberSelector(config)


class LW650OptionsFlow(OptionsFlow):
    """Roll size and transmission settings."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            user_input[CONF_DIRECTION] = int(user_input[CONF_DIRECTION])
            if user_input.get(CONF_DEFAULT):
                # only one printer can be the default
                for other in self.hass.config_entries.async_entries(DOMAIN):
                    if other.entry_id != self.config_entry.entry_id and other.options.get(CONF_DEFAULT):
                        self.hass.config_entries.async_update_entry(
                            other, options={**other.options, CONF_DEFAULT: False}
                        )
            return self.async_create_entry(data=user_input)
        current = {**DEFAULTS, **self.config_entry.options}
        schema = vol.Schema(
            {
                vol.Required(CONF_DEFAULT, default=current[CONF_DEFAULT]): BooleanSelector(),
                vol.Required(CONF_LABEL_WIDTH, default=current[CONF_LABEL_WIDTH]): _num(10, 62, 0.5, "mm"),
                vol.Required(CONF_LABEL_LENGTH, default=current[CONF_LABEL_LENGTH]): _num(10, 200, 0.5, "mm"),
                vol.Required(CONF_GAP, default=current[CONF_GAP]): _num(0, 10, 0.5, "mm"),
                vol.Required(CONF_DENSITY, default=current[CONF_DENSITY]): _num(1, 15, 1),
                vol.Required(CONF_DIRECTION, default=str(current[CONF_DIRECTION])): SelectSelector(
                    SelectSelectorConfig(
                        options=[
                            SelectOptionDict(value="1", label="Normaal"),
                            SelectOptionDict(value="0", label="180° gedraaid"),
                        ]
                    )
                ),
                vol.Required(CONF_INVERT, default=current[CONF_INVERT]): BooleanSelector(),
                vol.Required(CONF_CHUNK_SIZE, default=current[CONF_CHUNK_SIZE]): _num(20, 512, 1, "bytes"),
                vol.Required(CONF_CHUNK_DELAY, default=current[CONF_CHUNK_DELAY]): _num(0, 200, 1, "ms"),
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)
