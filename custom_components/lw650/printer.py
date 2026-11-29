"""Bluetooth transport for the LW650: connect, write a TSPL job, disconnect.

The connection goes through Home Assistant's Bluetooth stack, so a local
adapter or an ESPHome Bluetooth proxy near the printer both work. We connect
per print job and let go afterwards, so the printer stays free for the phone
app and the proxy keeps its connection slot.
"""
from __future__ import annotations

import asyncio
import logging

from bleak.backends.characteristic import BleakGATTCharacteristic
from bleak.exc import BleakError
from bleak_retry_connector import (
    BleakClientWithServiceCache,
    BleakNotFoundError,
    establish_connection,
)
from homeassistant.components import bluetooth
from homeassistant.core import HomeAssistant

from .const import PRINTER_SERVICES

_LOGGER = logging.getLogger(__name__)


class PrinterError(Exception):
    """The printer could not be reached or did not accept the job."""


def pick_write_characteristic(client: BleakClientWithServiceCache) -> BleakGATTCharacteristic:
    """First writable characteristic of the known printer services, by handle."""
    services = sorted(client.services, key=lambda s: s.handle)
    known = [s for s in services if s.uuid.lower() in PRINTER_SERVICES]
    for service in known:
        for char in sorted(service.characteristics, key=lambda c: c.handle):
            props = set(char.properties)
            if {"write-without-response", "write"} & props:
                return char
    found = ", ".join(s.uuid for s in services)
    raise PrinterError(f"No writable printer characteristic found (services: {found})")


class LW650Printer:
    """One LW650 on a known Bluetooth address."""

    def __init__(self, hass: HomeAssistant, address: str, name: str) -> None:
        self._hass = hass
        self.address = address
        self.name = name
        self._lock = asyncio.Lock()

    @property
    def available(self) -> bool:
        return bluetooth.async_address_present(self._hass, self.address, connectable=True)

    async def async_send(self, data: bytes, *, chunk_size: int, delay_ms: int) -> None:
        """Send one complete job."""
        async with self._lock:
            device = bluetooth.async_ble_device_from_address(self._hass, self.address, connectable=True)
            if device is None:
                raise PrinterError(
                    f"{self.name} ({self.address}) is not in Bluetooth range of Home Assistant "
                    "or of a Bluetooth proxy. Switch it on, or put a proxy closer."
                )
            try:
                client = await establish_connection(
                    BleakClientWithServiceCache, device, self.name, max_attempts=3, use_services_cache=True
                )
            except (BleakNotFoundError, BleakError, TimeoutError, OSError) as err:
                raise PrinterError(f"Could not connect to {self.name}: {err}") from err

            try:
                char = pick_write_characteristic(client)
                without_response = "write-without-response" in char.properties
                size = chunk_size
                mtu = getattr(client, "mtu_size", 0) or 0
                if mtu > 3:
                    size = min(size, mtu - 3)
                size = max(20, size)
                _LOGGER.debug(
                    "Sending %d bytes to %s on %s in %d-byte writes (response=%s)",
                    len(data), self.address, char.uuid, size, not without_response,
                )
                for offset in range(0, len(data), size):
                    await client.write_gatt_char(char, data[offset:offset + size], response=not without_response)
                    if delay_ms:
                        await asyncio.sleep(delay_ms / 1000)
                # give the printer time to take the last packets before we drop the link
                await asyncio.sleep(1.0)
            except (BleakError, TimeoutError, OSError) as err:
                raise PrinterError(f"Sending to {self.name} failed: {err}") from err
            finally:
                try:
                    await client.disconnect()
                except (BleakError, TimeoutError, OSError):
                    pass
