"""Service test inside a real (test) Home Assistant, printer transport mocked."""
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.lw650.const import DOMAIN
from custom_components.lw650.printer import PrinterError

pytestmark = pytest.mark.usefixtures("enable_custom_integrations")


@pytest.fixture(autouse=True)
def _no_bluetooth_deps():
    # bluetooth_adapters needs real hardware; the action itself does not
    from homeassistant.loader import Integration

    original = Integration.dependencies

    def deps(self):
        return [] if self.domain == DOMAIN else self.manifest.get("dependencies", [])

    with patch.object(Integration, "dependencies", property(deps)):
        yield


async def _setup(hass: HomeAssistant) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN, title="LW650", unique_id="AA:BB:CC:DD:EE:FF", data={"address": "aa:bb:cc:dd:ee:ff", "name": "LW650"}
    )
    entry.add_to_hass(hass)
    assert await async_setup_component(hass, DOMAIN, {})
    await hass.async_block_till_done()
    return entry


async def test_print_six_halves_sends_three_labels(hass: HomeAssistant) -> None:
    await _setup(hass)
    with patch("custom_components.lw650.printer.LW650Printer.async_send", new=AsyncMock()) as send:
        result = await hass.services.async_call(
            DOMAIN, "print_label", {"text": "Ingevroren", "quantity": 6}, blocking=True, return_response=True
        )
    assert result["labels"] == 3
    data = send.await_args.args[0]
    assert data.startswith(b"SIZE 28 mm,89 mm\r\n")
    assert data.endswith(b"PRINT 3,1\r\n")
    assert send.await_args.kwargs == {"chunk_size": 180, "delay_ms": 15}


async def test_empty_label_is_refused(hass: HomeAssistant) -> None:
    await _setup(hass)
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(DOMAIN, "print_label", {"text": " ", "show_date": False}, blocking=True)


async def test_printer_error_becomes_ha_error(hass: HomeAssistant) -> None:
    await _setup(hass)
    with patch(
        "custom_components.lw650.printer.LW650Printer.async_send", new=AsyncMock(side_effect=PrinterError("out of range"))
    ), pytest.raises(HomeAssistantError, match="out of range"):
        await hass.services.async_call(DOMAIN, "print_label", {"text": "Soep"}, blocking=True)


async def test_dashboard_fields_and_print_button(hass: HomeAssistant) -> None:
    await _setup(hass)
    assert hass.states.get("text.lw650_label_text").state == "Ingevroren"
    assert hass.states.get("number.lw650_stickers").state == "2"
    assert hass.states.get("switch.lw650_two_per_label").state == "on"

    await hass.services.async_call("text", "set_value", {"entity_id": "text.lw650_label_text", "value": "Soep"}, blocking=True)
    await hass.services.async_call("number", "set_value", {"entity_id": "number.lw650_stickers", "value": 6}, blocking=True)
    await hass.services.async_call("switch", "turn_off", {"entity_id": "switch.lw650_two_per_label"}, blocking=True)
    assert hass.states.get("text.lw650_label_text").state == "Soep"

    with patch("custom_components.lw650.printer.LW650Printer.async_send", new=AsyncMock()) as send:
        await hass.services.async_call("button", "press", {"entity_id": "button.lw650_print"}, blocking=True)
    data = send.await_args.args[0]
    assert data.endswith(b"PRINT 6,1\r\n")  # 6 stickers, one per label


async def test_print_button_reports_printer_error(hass: HomeAssistant) -> None:
    await _setup(hass)
    with patch(
        "custom_components.lw650.printer.LW650Printer.async_send", new=AsyncMock(side_effect=PrinterError("out of range"))
    ), pytest.raises(HomeAssistantError, match="out of range"):
        await hass.services.async_call("button", "press", {"entity_id": "button.lw650_print"}, blocking=True)



async def test_freezer_button_prints_ingevroren_halves(hass: HomeAssistant) -> None:
    await _setup(hass)
    await hass.services.async_call("text", "set_value", {"entity_id": "text.lw650_label_text", "value": "Soep"}, blocking=True)
    await hass.services.async_call("switch", "turn_off", {"entity_id": "switch.lw650_two_per_label"}, blocking=True)
    await hass.services.async_call("number", "set_value", {"entity_id": "number.lw650_stickers", "value": 6}, blocking=True)
    with patch("custom_components.lw650.runtime.build_job", wraps=__import__(
        "custom_components.lw650.label", fromlist=["build_job"]).build_job) as build, patch(
        "custom_components.lw650.printer.LW650Printer.async_send", new=AsyncMock()) as send:
        await hass.services.async_call("button", "press", {"entity_id": "button.lw650_freezer_labels"}, blocking=True)
    kwargs = build.call_args.kwargs
    assert kwargs["text"] == "Ingevroren" and kwargs["half"] is True and kwargs["date"] is not None
    assert send.await_args.args[0].endswith(b"PRINT 3,1\r\n")  # 6 stickers, two per label
