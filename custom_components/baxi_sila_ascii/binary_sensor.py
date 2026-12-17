"""Binary sensors for Baxi Sila."""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.components.binary_sensor import BinarySensorEntity, BinarySensorEntityDescription
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import BaxiSilaCoordinator
from .entity import BaxiSilaEntity


@dataclass(frozen=True, kw_only=True)
class BaxiBinaryDescription(BinarySensorEntityDescription):
    data_key: str


BINARY_SENSORS = (
    BaxiBinaryDescription(key="bypass_active", data_key="bypass_active", name="Bypass active", icon="mdi:swap-horizontal"),
    BaxiBinaryDescription(key="nofrost_active", data_key="nofrost_active", name="Frost protection active", icon="mdi:snowflake-alert"),
    BaxiBinaryDescription(key="postheater_active", data_key="postheater_active", name="Post-heater active", icon="mdi:radiator"),
)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(BaxiSilaBinarySensor(coordinator, entry.entry_id, description) for description in BINARY_SENSORS)


class BaxiSilaBinarySensor(BaxiSilaEntity, BinarySensorEntity):
    entity_description: BaxiBinaryDescription

    def __init__(self, coordinator: BaxiSilaCoordinator, entry_id: str, description: BaxiBinaryDescription) -> None:
        super().__init__(coordinator, entry_id, description.key)
        self.entity_description = description

    @property
    def is_on(self) -> bool | None:
        value = self.coordinator.data.get(self.entity_description.data_key)
        return value if isinstance(value, bool) else None
