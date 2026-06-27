"""BLE client + DataUpdateCoordinator for AromaCare diffusers."""
from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from datetime import datetime, timedelta

from bleak import BleakClient
from bleak.backends.device import BLEDevice
from bleak.exc import BleakError
from bleak_retry_connector import BLEAK_RETRY_EXCEPTIONS, BleakClientWithServiceCache, establish_connection

from homeassistant.components import bluetooth
from homeassistant.components.bluetooth import BluetoothScanningMode
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from . import protocol
from .const import CHAR_NOTIFY_UUID, CHAR_WRITE_UUID, DEFAULT_BOX

_LOGGER = logging.getLogger(__name__)

DISCONNECT_DELAY = 15
RESPONSE_TIMEOUT = 8
UPDATE_INTERVAL = timedelta(seconds=30)


@dataclass
class AromaCareData:
    diffuser: protocol.DiffuserStatus | None = None
    capsule: protocol.CapsuleStatus | None = None
    available: bool = True


class AromaCareBLEClient:
    """Owns the single GATT connection to one AromaCare device."""

    def __init__(self, hass: HomeAssistant, address: str) -> None:
        self.hass = hass
        self.address = address
        self._client: BleakClient | None = None
        self._lock = asyncio.Lock()
        self._disconnect_timer: asyncio.TimerHandle | None = None
        self._pending: dict[int, asyncio.Future] = {}

    def _ble_device(self) -> BLEDevice:
        device = bluetooth.async_ble_device_from_address(self.hass, self.address, connectable=True)
        if device is None:
            raise BleakError(f"AromaCare device {self.address} not found by bluetooth scanner")
        return device

    def _notification_handler(self, _sender, data: bytearray) -> None:
        if not protocol.verify_checksum(bytes(data)):
            _LOGGER.debug("Dropping packet with bad checksum from %s: %s", self.address, data.hex())
            return
        rsp_type = data[0]
        future = self._pending.pop(rsp_type, None)
        if future and not future.done():
            future.set_result(bytes(data))

    async def _ensure_connected(self) -> BleakClient:
        if self._client is not None and self._client.is_connected:
            self._reset_disconnect_timer()
            return self._client
        device = self._ble_device()
        _LOGGER.debug("Connecting to AromaCare %s", self.address)
        client = await establish_connection(
            BleakClientWithServiceCache,
            device,
            self.address,
            disconnected_callback=self._handle_disconnect,
        )
        await client.start_notify(CHAR_NOTIFY_UUID, self._notification_handler)
        self._client = client
        self._reset_disconnect_timer()
        return client

    def _handle_disconnect(self, _client: BleakClient) -> None:
        _LOGGER.debug("AromaCare %s disconnected", self.address)
        self._client = None
        for future in self._pending.values():
            if not future.done():
                future.set_exception(BleakError("Device disconnected"))
        self._pending.clear()

    def _reset_disconnect_timer(self) -> None:
        if self._disconnect_timer:
            self._disconnect_timer.cancel()
        self._disconnect_timer = self.hass.loop.call_later(DISCONNECT_DELAY, self._idle_disconnect)

    def _idle_disconnect(self) -> None:
        if self._client is not None:
            asyncio.create_task(self._client.disconnect())

    async def _send(self, payload: bytes, response_type: int | None) -> bytes | None:
        async with self._lock:
            client = await self._ensure_connected()
            future: asyncio.Future | None = None
            if response_type is not None:
                future = self.hass.loop.create_future()
                self._pending[response_type] = future
            try:
                await client.write_gatt_char(CHAR_WRITE_UUID, payload, response=False)
                if future is None:
                    return None
                return await asyncio.wait_for(future, RESPONSE_TIMEOUT)
            except asyncio.TimeoutError as err:
                self._pending.pop(response_type, None)
                raise UpdateFailed(f"Timed out waiting for AromaCare response 0x{response_type:02X}") from err
            except BLEAK_RETRY_EXCEPTIONS as err:
                raise UpdateFailed(f"Bluetooth error talking to AromaCare: {err}") from err

    async def get_diffuser_status(self) -> protocol.DiffuserStatus | None:
        data = await self._send(protocol.build_get_diffuser_status(), protocol.RSP_DIFFUSER_STATUS)
        return protocol.parse_diffuser_status(data) if data else None

    async def get_capsule_status(self, box: int = DEFAULT_BOX) -> protocol.CapsuleStatus | None:
        data = await self._send(protocol.build_get_capsule_status(box), protocol.RSP_CAPSULE_STATUS)
        return protocol.parse_capsule_status(data) if data else None

    async def start_session(self, box: int, cmd: int, capsule_type: int, power: int, duration: int, oils_type: int) -> None:
        await self._send(
            protocol.build_start_session(box, cmd, capsule_type, power, duration, oils_type),
            protocol.RSP_SESSION_STATUS,
        )

    async def set_fan_power(self, power: int) -> None:
        await self._send(protocol.build_set_fan_power(power), protocol.RSP_SET_FAN_POWER)

    async def set_light(self, enable: bool) -> None:
        await self._send(protocol.build_set_light(enable), protocol.RSP_SET_LIGHT)

    async def sync_datetime(self) -> None:
        await self._send(protocol.build_sync_datetime(datetime.now()), protocol.RSP_UPDATE_TIME)

    async def disconnect(self) -> None:
        if self._disconnect_timer:
            self._disconnect_timer.cancel()
        if self._client is not None:
            await self._client.disconnect()
            self._client = None


class AromaCareCoordinator(DataUpdateCoordinator[AromaCareData]):
    """Polls device status and exposes control methods to entities."""

    def __init__(self, hass: HomeAssistant, address: str, name: str) -> None:
        super().__init__(hass, _LOGGER, name=f"AromaCare {name}", update_interval=UPDATE_INTERVAL)
        self.address = address
        self.client = AromaCareBLEClient(hass, address)

    async def _async_update_data(self) -> AromaCareData:
        try:
            diffuser = await self.client.get_diffuser_status()
            capsule = await self.client.get_capsule_status(DEFAULT_BOX)
        except BleakError as err:
            raise UpdateFailed(f"Could not reach AromaCare device: {err}") from err
        return AromaCareData(diffuser=diffuser, capsule=capsule, available=True)

    async def async_shutdown(self) -> None:
        await self.client.disconnect()
        await super().async_shutdown()
