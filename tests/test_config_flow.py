"""Config flow through the real HTTP API (what the frontend calls)."""
from unittest.mock import patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component

from custom_components.lw650.const import DOMAIN

pytestmark = pytest.mark.usefixtures("enable_custom_integrations")


@pytest.fixture(autouse=True)
def _no_bluetooth_deps():
    from homeassistant.loader import Integration

    original = Integration.dependencies

    def deps(self):
        return [] if self.domain == DOMAIN else self.manifest.get("dependencies", [])

    with patch.object(Integration, "dependencies", property(deps)):
        yield


@pytest.fixture(autouse=True)
def _no_discovered_devices():
    with patch("custom_components.lw650.config_flow.async_discovered_service_info", return_value=[]):
        yield


async def test_user_flow_manual(hass: HomeAssistant) -> None:
    import voluptuous_serialize
    from homeassistant.helpers import config_validation as cv

    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    assert result["type"] == "form", result
    assert result["step_id"] == "manual"
    voluptuous_serialize.convert(result["data_schema"], custom_serializer=cv.custom_serializer)

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"address": "aa:bb:cc:dd:ee:ff", "name": "LW650"}
    )
    assert result["type"] == "create_entry", result
    assert result["data"] == {"address": "AA:BB:CC:DD:EE:FF", "name": "LW650"}


async def test_options_flow_serializes(hass: HomeAssistant) -> None:
    import voluptuous_serialize
    from homeassistant.helpers import config_validation as cv
    from pytest_homeassistant_custom_component.common import MockConfigEntry

    entry = MockConfigEntry(domain=DOMAIN, unique_id="AA:BB:CC:DD:EE:FF", data={"address": "AA:BB:CC:DD:EE:FF", "name": "LW650"})
    entry.add_to_hass(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] == "form", result
    voluptuous_serialize.convert(result["data_schema"], custom_serializer=cv.custom_serializer)


def _info(address="AA:BB:CC:DD:EE:FF", name=""):
    from bleak.backends.device import BLEDevice
    from bleak.backends.scanner import AdvertisementData
    from homeassistant.components.bluetooth import BluetoothServiceInfoBleak

    uuid = "0000fee7-0000-1000-8000-00805f9b34fb"
    adv = AdvertisementData(
        local_name=name or None, manufacturer_data={}, service_data={}, service_uuids=[uuid],
        tx_power=None, rssi=-60, platform_data=(),
    )
    return BluetoothServiceInfoBleak(
        name=name, address=address, rssi=-60, manufacturer_data={}, service_data={}, service_uuids=[uuid],
        source="local", device=BLEDevice(address, name, {}), advertisement=adv, connectable=True,
        time=0, tx_power=None,
    )


async def test_user_flow_picks_discovered_printer(hass: HomeAssistant) -> None:
    import voluptuous_serialize
    from homeassistant.helpers import config_validation as cv

    with patch("custom_components.lw650.config_flow.async_discovered_service_info", return_value=[_info()]):
        result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    assert result["type"] == "form" and result["step_id"] == "user", result
    voluptuous_serialize.convert(result["data_schema"], custom_serializer=cv.custom_serializer)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"address": "AA:BB:CC:DD:EE:FF", "name": "Keukenprinter"}
    )
    assert result["type"] == "create_entry", result


async def test_bluetooth_discovery_flow(hass: HomeAssistant) -> None:
    import voluptuous_serialize
    from homeassistant.helpers import config_validation as cv

    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "bluetooth"}, data=_info())
    assert result["type"] == "form" and result["step_id"] == "confirm", result
    voluptuous_serialize.convert(result["data_schema"], custom_serializer=cv.custom_serializer)
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"name": "LW650"})
    assert result["type"] == "create_entry", result
