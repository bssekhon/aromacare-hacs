"""Switch entity for the AromaCare ambient light."""
from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import AromaCareCoordinator


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    coordinator: AromaCareCoordinator = entry.runtime_data
    async_add_entities([AromaCareLightSwitch(coordinator, entry)])


class AromaCareLightSwitch(CoordinatorEntity[AromaCareCoordinator], SwitchEntity):
    _attr_has_entity_name = True
    _attr_name = "Light"
    _attr_icon = "mdi:lightbulb"

    def __init__(self, coordinator: AromaCareCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.data['address']}_light"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.data["address"])},
            name=entry.title,
            manufacturer="AromaCare",
        )
        self._is_on: bool | None = None

    @property
    def is_on(self) -> bool | None:
        capsule = self.coordinator.data.capsule if self.coordinator.data else None
        if capsule is not None:
            return bool(capsule.light_status)
        return self._is_on

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.coordinator.client.set_light(True)
        self._is_on = True
        self.async_write_ha_state()
        await self.coordinator.async_request_refresh()

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.coordinator.client.set_light(False)
        self._is_on = False
        self.async_write_ha_state()
        await self.coordinator.async_request_refresh()
