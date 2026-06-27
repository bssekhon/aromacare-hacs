"""The AromaCare integration."""
from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_ADDRESS, Platform
from homeassistant.core import HomeAssistant

from .const import DOMAIN
from .coordinator import AromaCareCoordinator

PLATFORMS: list[Platform] = [Platform.FAN, Platform.SWITCH, Platform.SENSOR]

type AromaCareConfigEntry = ConfigEntry[AromaCareCoordinator]


async def async_setup_entry(hass: HomeAssistant, entry: AromaCareConfigEntry) -> bool:
    address = entry.data[CONF_ADDRESS]
    coordinator = AromaCareCoordinator(hass, address, entry.title)
    await coordinator.async_config_entry_first_refresh()

    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: AromaCareConfigEntry) -> bool:
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        await entry.runtime_data.async_shutdown()
    return unloaded
