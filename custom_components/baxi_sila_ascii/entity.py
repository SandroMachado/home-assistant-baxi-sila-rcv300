"""Shared Baxi Sila entity."""

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import BaxiSilaCoordinator


class BaxiSilaEntity(CoordinatorEntity[BaxiSilaCoordinator]):
    """Base entity associated with one Sila device."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: BaxiSilaCoordinator, entry_id: str, key: str) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry_id)},
            name="Baxi Sila RCV 300",
            manufacturer="Baxi",
            model="Sila RCV 300",
        )

