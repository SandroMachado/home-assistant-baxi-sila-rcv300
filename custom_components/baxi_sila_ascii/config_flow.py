"""Config flow for Baxi Sila."""

from __future__ import annotations

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.data_entry_flow import FlowResult

from .const import CONF_SLAVE, DEFAULT_NAME, DEFAULT_PORT, DEFAULT_SLAVE, DOMAIN, REG_SPEED
from .modbus_ascii import ModbusAsciiError, ModbusAsciiTcpClient


class BaxiSilaConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Configure a Baxi Sila connection."""

    VERSION = 1

    async def async_step_user(self, user_input: dict | None = None) -> FlowResult:
        """Handle user setup."""
        errors: dict[str, str] = {}
        if user_input is not None:
            client = ModbusAsciiTcpClient(
                user_input[CONF_HOST], user_input[CONF_PORT], user_input[CONF_SLAVE]
            )
            try:
                await client.read_registers(0x03, REG_SPEED, 1)
            except ModbusAsciiError:
                errors["base"] = "cannot_connect"
            else:
                unique = f"{user_input[CONF_HOST]}:{user_input[CONF_PORT]}:{user_input[CONF_SLAVE]}"
                await self.async_set_unique_id(unique)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(title=DEFAULT_NAME, data=user_input)
            finally:
                await client.close()

        schema = vol.Schema(
            {
                vol.Required(CONF_HOST, default="192.168.1.174"): str,
                vol.Required(CONF_PORT, default=DEFAULT_PORT): vol.All(
                    vol.Coerce(int), vol.Range(min=1, max=65535)
                ),
                vol.Required(CONF_SLAVE, default=DEFAULT_SLAVE): vol.All(
                    vol.Coerce(int), vol.Range(min=1, max=247)
                ),
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)

