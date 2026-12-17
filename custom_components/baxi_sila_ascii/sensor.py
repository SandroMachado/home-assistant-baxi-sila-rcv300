"""Sensors for Baxi Sila."""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorEntityDescription, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import PERCENTAGE, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import BaxiSilaCoordinator
from .entity import BaxiSilaEntity


@dataclass(frozen=True, kw_only=True)
class BaxiSensorDescription(SensorEntityDescription):
    data_key: str


SENSORS = (
    BaxiSensorDescription(key="speed", data_key="speed", name="Speed", icon="mdi:fan"),
    BaxiSensorDescription(key="bypass_setpoint", data_key="bypass_setpoint", name="Bypass setpoint", native_unit_of_measurement=UnitOfTemperature.CELSIUS),
    BaxiSensorDescription(key="postheater_setpoint", data_key="postheater_setpoint", name="Post-heater setpoint", native_unit_of_measurement=UnitOfTemperature.CELSIUS),
    BaxiSensorDescription(key="min_speed", data_key="min_speed", name="Minimum speed", native_unit_of_measurement=PERCENTAGE),
    BaxiSensorDescription(key="max_speed", data_key="max_speed", name="Maximum speed", native_unit_of_measurement=PERCENTAGE),
    BaxiSensorDescription(key="humidity", data_key="humidity", name="Humidity", device_class=SensorDeviceClass.HUMIDITY, native_unit_of_measurement=PERCENTAGE, state_class=SensorStateClass.MEASUREMENT),
    BaxiSensorDescription(key="voc", data_key="voc", name="VOC air quality", native_unit_of_measurement=PERCENTAGE, state_class=SensorStateClass.MEASUREMENT),
    BaxiSensorDescription(key="temp_inside", data_key="temp_inside", name="Indoor temperature", device_class=SensorDeviceClass.TEMPERATURE, native_unit_of_measurement=UnitOfTemperature.CELSIUS, state_class=SensorStateClass.MEASUREMENT),
    BaxiSensorDescription(key="temp_outside", data_key="temp_outside", name="Outdoor temperature", device_class=SensorDeviceClass.TEMPERATURE, native_unit_of_measurement=UnitOfTemperature.CELSIUS, state_class=SensorStateClass.MEASUREMENT),
    BaxiSensorDescription(key="temp_exhaust", data_key="temp_exhaust", name="Exhaust temperature", device_class=SensorDeviceClass.TEMPERATURE, native_unit_of_measurement=UnitOfTemperature.CELSIUS, state_class=SensorStateClass.MEASUREMENT),
    BaxiSensorDescription(key="temp_supply", data_key="temp_supply", name="Supply temperature", device_class=SensorDeviceClass.TEMPERATURE, native_unit_of_measurement=UnitOfTemperature.CELSIUS, state_class=SensorStateClass.MEASUREMENT),
    BaxiSensorDescription(key="alarms", data_key="alarms", name="Alarms", icon="mdi:alert-circle-outline"),
)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(BaxiSilaSensor(coordinator, entry.entry_id, description) for description in SENSORS)


class BaxiSilaSensor(BaxiSilaEntity, SensorEntity):
    entity_description: BaxiSensorDescription

    def __init__(self, coordinator: BaxiSilaCoordinator, entry_id: str, description: BaxiSensorDescription) -> None:
        super().__init__(coordinator, entry_id, description.key)
        self.entity_description = description

    @property
    def native_value(self):
        return self.coordinator.data.get(self.entity_description.data_key)

