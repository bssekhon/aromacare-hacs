"""Diagnostic/status sensors for AromaCare."""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.sensor import SensorEntity, SensorEntityDescription
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import CAPSULE_TYPES, DOMAIN, OIL_TYPES
from .coordinator import AromaCareCoordinator, AromaCareData


@dataclass(frozen=True, kw_only=True)
class AromaCareSensorDescription(SensorEntityDescription):
    value_fn: Callable[[AromaCareData], str | int | None] = lambda data: None


def _capsule_type_name(data: AromaCareData) -> str | None:
    if data.diffuser is None:
        return None
    return CAPSULE_TYPES.get(data.diffuser.capsule1_type, f"unknown_{data.diffuser.capsule1_type}")


def _oil_type_name(data: AromaCareData) -> str | None:
    if data.capsule is None or not data.capsule.oils_type:
        return None
    return OIL_TYPES.get(data.capsule.oils_type, f"unknown_{data.capsule.oils_type}")


def _firmware_version(data: AromaCareData) -> int | None:
    return data.diffuser.firmware_version if data.diffuser else None


def _capsule_remaining_pct(data: AromaCareData) -> int | None:
    if data.capsule is None or not data.capsule.capsule_max_second:
        return None
    used = data.capsule.capsule_used_second
    total = data.capsule.capsule_max_second
    return max(0, min(100, round((total - used) / total * 100)))


def _session_remaining_seconds(data: AromaCareData) -> int | None:
    if data.capsule is None:
        return None
    return data.capsule.session_remain_second


SENSOR_DESCRIPTIONS: tuple[AromaCareSensorDescription, ...] = (
    AromaCareSensorDescription(
        key="capsule_type",
        translation_key="capsule_type",
        icon="mdi:flask-outline",
        value_fn=_capsule_type_name,
    ),
    AromaCareSensorDescription(
        key="oil_type",
        translation_key="oil_type",
        icon="mdi:bottle-tonic-outline",
        value_fn=_oil_type_name,
    ),
    AromaCareSensorDescription(
        key="firmware_version",
        translation_key="firmware_version",
        entity_category="diagnostic",
        icon="mdi:chip",
        value_fn=_firmware_version,
    ),
    AromaCareSensorDescription(
        key="capsule_remaining",
        translation_key="capsule_remaining",
        icon="mdi:gauge",
        native_unit_of_measurement="%",
        value_fn=_capsule_remaining_pct,
    ),
    AromaCareSensorDescription(
        key="session_remaining",
        translation_key="session_remaining",
        icon="mdi:timer-outline",
        native_unit_of_measurement="s",
        value_fn=_session_remaining_seconds,
    ),
)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    coordinator: AromaCareCoordinator = entry.runtime_data
    async_add_entities(AromaCareSensor(coordinator, entry, description) for description in SENSOR_DESCRIPTIONS)


class AromaCareSensor(CoordinatorEntity[AromaCareCoordinator], SensorEntity):
    _attr_has_entity_name = True
    entity_description: AromaCareSensorDescription

    def __init__(
        self,
        coordinator: AromaCareCoordinator,
        entry: ConfigEntry,
        description: AromaCareSensorDescription,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{entry.data['address']}_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.data["address"])},
            name=entry.title,
            manufacturer="AromaCare",
        )

    @property
    def native_value(self) -> str | int | None:
        if self.coordinator.data is None:
            return None
        return self.entity_description.value_fn(self.coordinator.data)
