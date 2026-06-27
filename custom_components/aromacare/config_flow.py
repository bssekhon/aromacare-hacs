"""Config flow for AromaCare, via Bluetooth discovery or manual address entry."""
from __future__ import annotations

import voluptuous as vol

from homeassistant.components.bluetooth import BluetoothServiceInfoBleak, async_discovered_service_info
from homeassistant.config_entries import ConfigFlow
from homeassistant.const import CONF_ADDRESS
from homeassistant.data_entry_flow import FlowResult

from .const import DOMAIN, LOCAL_NAME_PREFIX


def _is_aromacare(service_info: BluetoothServiceInfoBleak) -> bool:
    name = service_info.name or ""
    return name.lower().startswith(LOCAL_NAME_PREFIX)


class AromaCareConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for AromaCare."""

    VERSION = 1

    def __init__(self) -> None:
        self._discovered_devices: dict[str, str] = {}

    async def async_step_bluetooth(self, discovery_info: BluetoothServiceInfoBleak) -> FlowResult:
        await self.async_set_unique_id(discovery_info.address)
        self._abort_if_unique_id_configured()
        self._discovery_info = discovery_info
        self.context["title_placeholders"] = {"name": discovery_info.name or discovery_info.address}
        return await self.async_step_confirm()

    async def async_step_confirm(self, user_input: dict | None = None) -> FlowResult:
        if user_input is not None:
            return self.async_create_entry(
                title=self._discovery_info.name or self._discovery_info.address,
                data={CONF_ADDRESS: self._discovery_info.address},
            )
        self._set_confirm_only()
        return self.async_show_form(
            step_id="confirm",
            description_placeholders={"name": self._discovery_info.name or self._discovery_info.address},
        )

    async def async_step_user(self, user_input: dict | None = None) -> FlowResult:
        if user_input is not None:
            address = user_input[CONF_ADDRESS]
            await self.async_set_unique_id(address)
            self._abort_if_unique_id_configured()
            return self.async_create_entry(title=self._discovered_devices[address], data={CONF_ADDRESS: address})

        current_addresses = self._async_current_ids()
        for service_info in async_discovered_service_info(self.hass):
            if service_info.address in current_addresses:
                continue
            if not _is_aromacare(service_info):
                continue
            self._discovered_devices[service_info.address] = service_info.name or service_info.address

        if not self._discovered_devices:
            return self.async_abort(reason="no_devices_found")

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {vol.Required(CONF_ADDRESS): vol.In(self._discovered_devices)}
            ),
        )
