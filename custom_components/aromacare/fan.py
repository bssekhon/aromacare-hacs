"""Fan entity for AromaCare diffuser intensity + on/off control."""
from __future__ import annotations

from typing import Any

from homeassistant.components.fan import FanEntity, FanEntityFeature
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util.percentage import ordered_list_item_to_percentage, percentage_to_ordered_list_item

from .const import (
    DEFAULT_BOX,
    DOMAIN,
    FAN_PRESET_MODES,
    FAN_SPEED_BY_PRESET,
    PRESET_BY_FAN_SPEED,
    SESSION_CMD_START,
    SESSION_CMD_STOP,
)
from .coordinator import AromaCareCoordinator

SESSION_DURATION_CONTINUOUS = 0


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    coordinator: AromaCareCoordinator = entry.runtime_data
    async_add_entities([AromaCareFan(coordinator, entry)])


class AromaCareFan(CoordinatorEntity[AromaCareCoordinator], FanEntity):
    _attr_has_entity_name = True
    _attr_name = "Diffuser"
    _attr_supported_features = FanEntityFeature.SET_SPEED | FanEntityFeature.TURN_ON | FanEntityFeature.TURN_OFF
    _attr_speed_count = len(FAN_PRESET_MODES)

    def __init__(self, coordinator: AromaCareCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator)
        self._entry = entry
        self._attr_unique_id = f"{entry.data['address']}_fan"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.data["address"])},
            name=entry.title,
            manufacturer="AromaCare",
        )

    @property
    def is_on(self) -> bool | None:
        diffuser = self.coordinator.data.diffuser if self.coordinator.data else None
        if diffuser is None:
            return None
        return bool(diffuser.power_status)

    @property
    def percentage(self) -> int | None:
        diffuser = self.coordinator.data.diffuser if self.coordinator.data else None
        if diffuser is None or not diffuser.fan_power:
            return None
        preset = PRESET_BY_FAN_SPEED.get(diffuser.fan_power)
        if preset is None:
            return None
        return ordered_list_item_to_percentage(FAN_PRESET_MODES, preset)

    def _current_capsule_type(self) -> int:
        diffuser = self.coordinator.data.diffuser if self.coordinator.data else None
        return diffuser.capsule1_type if diffuser else 0

    def _current_oils_type(self) -> int:
        capsule = self.coordinator.data.capsule if self.coordinator.data else None
        return capsule.oils_type if capsule and capsule.oils_type else 0

    async def async_turn_on(
        self,
        percentage: int | None = None,
        preset_mode: str | None = None,
        **kwargs: Any,
    ) -> None:
        power = FAN_SPEED_BY_PRESET["medium"]
        if percentage is not None:
            preset = percentage_to_ordered_list_item(FAN_PRESET_MODES, percentage)
            power = FAN_SPEED_BY_PRESET[preset]
        await self.coordinator.client.start_session(
            box=DEFAULT_BOX,
            cmd=SESSION_CMD_START,
            capsule_type=self._current_capsule_type(),
            power=power,
            duration=SESSION_DURATION_CONTINUOUS,
            oils_type=self._current_oils_type(),
        )
        await self.coordinator.async_request_refresh()

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.coordinator.client.start_session(
            box=DEFAULT_BOX,
            cmd=SESSION_CMD_STOP,
            capsule_type=self._current_capsule_type(),
            power=0,
            duration=SESSION_DURATION_CONTINUOUS,
            oils_type=self._current_oils_type(),
        )
        await self.coordinator.async_request_refresh()

    async def async_set_percentage(self, percentage: int) -> None:
        if percentage == 0:
            await self.async_turn_off()
            return
        preset = percentage_to_ordered_list_item(FAN_PRESET_MODES, percentage)
        await self.coordinator.client.set_fan_power(FAN_SPEED_BY_PRESET[preset])
        await self.coordinator.async_request_refresh()
