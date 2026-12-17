"""Fan entity for Baxi Sila."""

from __future__ import annotations

from math import ceil

from homeassistant.components.fan import FanEntity, FanEntityFeature
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN, REG_POWER, REG_SPEED
from .coordinator import BaxiSilaCoordinator
from .entity import BaxiSilaEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([BaxiSilaFan(coordinator, entry.entry_id)])


class BaxiSilaFan(BaxiSilaEntity, FanEntity):
    """Main ventilation control."""

    _attr_name = None
    # Three normal levels make Home Assistant render the familiar
    # Low / Medium / High / Off control (33 / 66 / 100%). On this controller,
    # value 4 is the special Holiday mode, not a fourth/boost speed.
    _attr_speed_count = 3
    _attr_preset_modes = ["Holiday"]
    _attr_supported_features = (
        FanEntityFeature.TURN_ON
        | FanEntityFeature.TURN_OFF
        | FanEntityFeature.SET_SPEED
        | FanEntityFeature.PRESET_MODE
    )

    def __init__(self, coordinator: BaxiSilaCoordinator, entry_id: str) -> None:
        super().__init__(coordinator, entry_id, "fan")

    @property
    def is_on(self) -> bool | None:
        return bool(self.coordinator.data.get("power"))

    @property
    def percentage(self) -> int | None:
        speed = self.coordinator.data.get("speed")
        if not isinstance(speed, int) or not 1 <= speed <= 4:
            return None
        # Holiday runs below minimum, so do not claim a normal percentage.
        return None if speed == 4 else round(speed * 100 / 3)

    @property
    def preset_mode(self) -> str | None:
        return "Holiday" if self.coordinator.data.get("speed") == 4 else None

    async def async_turn_on(
        self,
        percentage: int | None = None,
        preset_mode: str | None = None,
        **kwargs,
    ) -> None:
        if percentage is not None and percentage <= 0:
            await self.async_turn_off()
            return
        if preset_mode is not None:
            if preset_mode not in ("Holiday", "Férias"):
                raise ValueError(f"Unsupported preset mode: {preset_mode}")
            await self.coordinator.client.write_registers(REG_SPEED, [4])
        elif percentage is not None:
            speed = max(1, min(3, ceil(percentage * 3 / 100)))
            await self.coordinator.client.write_registers(REG_SPEED, [speed])
        # This Sila firmware exposes ON/OFF as a holding register. Despite the
        # manual documenting FC15, the unit returns a malformed exception for
        # it and accepts FC16 at the same address.
        await self.coordinator.client.write_registers(REG_POWER, [1])
        await self.coordinator.async_request_refresh()

    async def async_turn_off(self, **kwargs) -> None:
        await self.coordinator.client.write_registers(REG_POWER, [0])
        await self.coordinator.async_request_refresh()

    async def async_set_percentage(self, percentage: int) -> None:
        if percentage <= 0:
            await self.async_turn_off()
            return
        speed = max(1, min(3, ceil(percentage * 3 / 100)))
        await self.coordinator.client.write_registers(REG_SPEED, [speed])
        if not self.is_on:
            await self.coordinator.client.write_registers(REG_POWER, [1])
        await self.coordinator.async_request_refresh()

    async def async_set_preset_mode(self, preset_mode: str) -> None:
        if preset_mode not in ("Holiday", "Férias"):
            raise ValueError(f"Unsupported preset mode: {preset_mode}")
        await self.coordinator.client.write_registers(REG_SPEED, [4])
        if not self.is_on:
            await self.coordinator.client.write_registers(REG_POWER, [1])
        await self.coordinator.async_request_refresh()
