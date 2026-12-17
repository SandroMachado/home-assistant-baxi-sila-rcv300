"""Baxi Sila RCV 300 Modbus ASCII integration."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant

from .const import CONF_SLAVE, DOMAIN, PLATFORMS
from .coordinator import BaxiSilaCoordinator
from .modbus_ascii import ModbusAsciiTcpClient


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up from a config entry."""
    client = ModbusAsciiTcpClient(
        entry.data[CONF_HOST], entry.data[CONF_PORT], entry.data[CONF_SLAVE]
    )
    coordinator = BaxiSilaCoordinator(hass, client)
    await coordinator.async_config_entry_first_refresh()
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    if await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        coordinator: BaxiSilaCoordinator = hass.data[DOMAIN].pop(entry.entry_id)
        await coordinator.client.close()
        return True
    return False

