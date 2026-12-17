"""Data coordinator for Baxi Sila."""

from __future__ import annotations

from datetime import timedelta
import logging

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import (
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    REG_ALARMS,
    REG_BYPASS_ACTIVE,
    REG_BYPASS_SETPOINT,
    REG_HUMIDITY,
    REG_MAX_SPEED,
    REG_MIN_SPEED,
    REG_NOFROST_ACTIVE,
    REG_POSTHEATER_ACTIVE,
    REG_POSTHEATER_SETPOINT,
    REG_POWER,
    REG_SPEED,
    REG_TEMP_EXHAUST,
    REG_TEMP_INSIDE,
    REG_TEMP_OUTSIDE,
    REG_TEMP_SUPPLY,
    REG_VOC,
    MAX_CONSECUTIVE_FAILURES,
)
from .modbus_ascii import ModbusAsciiError, ModbusAsciiTcpClient
from .telemetry import boolean, optional, signed, temperatures

_LOGGER = logging.getLogger(__name__)


class BaxiSilaCoordinator(DataUpdateCoordinator[dict[str, int | bool | None]]):
    """Poll the Sila using four compact requests."""

    def __init__(self, hass: HomeAssistant, client: ModbusAsciiTcpClient) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(seconds=DEFAULT_SCAN_INTERVAL),
        )
        self.client = client
        self._consecutive_failures = 0

    async def _read_registers(
        self, stage: str, function: int, address: int, count: int
    ) -> list[int]:
        """Read one block and retain the failing stage in diagnostics."""
        try:
            return await self.client.read_registers(function, address, count)
        except ModbusAsciiError as err:
            raise ModbusAsciiError(f"{stage}: {err}") from err

    async def _async_update_data(self) -> dict[str, int | bool | None]:
        try:
            # Although the manual labels ON/OFF as BOOL, this controller reads
            # it through FC03. FC01 returns a malformed exception response.
            holding = await self._read_registers("holding", 0x03, REG_POWER, 4)
            # The registers between VMIN and VMAX are not readable on every
            # firmware; querying the whole range makes the device stay silent.
            min_speed = (
                await self._read_registers("minimum speed", 0x04, REG_MIN_SPEED, 1)
            )[0]
            max_speed = (
                await self._read_registers("maximum speed", 0x04, REG_MAX_SPEED, 1)
            )[0]
            status = await self._read_registers("telemetry", 0x04, REG_HUMIDITY, 11)
        except ModbusAsciiError as err:
            self._consecutive_failures += 1
            if self.data is not None and self._consecutive_failures < MAX_CONSECUTIVE_FAILURES:
                _LOGGER.warning(
                    "Transient Baxi Sila communication failure %d/%d; preserving the last valid data: %s",
                    self._consecutive_failures,
                    MAX_CONSECUTIVE_FAILURES,
                    err,
                )
                return self.data
            raise UpdateFailed(
                f"{err} ({self._consecutive_failures} consecutive failures)"
            ) from err

        if self._consecutive_failures:
            _LOGGER.info(
                "Baxi Sila communication recovered after %d failed update(s)",
                self._consecutive_failures,
            )
            self._consecutive_failures = 0

        temp_inside, temp_outside, temp_exhaust, temp_supply = temperatures(
            status[REG_TEMP_INSIDE - REG_HUMIDITY],
            status[REG_TEMP_OUTSIDE - REG_HUMIDITY],
            status[REG_TEMP_EXHAUST - REG_HUMIDITY],
            status[REG_TEMP_SUPPLY - REG_HUMIDITY],
        )

        return {
            "power": bool(holding[REG_POWER - REG_POWER]),
            "speed": optional(holding[REG_SPEED - REG_POWER]),
            "bypass_setpoint": signed(holding[REG_BYPASS_SETPOINT - REG_POWER]),
            "postheater_setpoint": signed(holding[REG_POSTHEATER_SETPOINT - REG_POWER]),
            "min_speed": optional(min_speed),
            "max_speed": optional(max_speed),
            "humidity": optional(status[REG_HUMIDITY - REG_HUMIDITY]),
            "voc": optional(status[REG_VOC - REG_HUMIDITY]),
            "temp_inside": temp_inside,
            "temp_outside": temp_outside,
            "temp_exhaust": temp_exhaust,
            "temp_supply": temp_supply,
            "bypass_active": boolean(status[REG_BYPASS_ACTIVE - REG_HUMIDITY]),
            "nofrost_active": boolean(status[REG_NOFROST_ACTIVE - REG_HUMIDITY]),
            "postheater_active": boolean(status[REG_POSTHEATER_ACTIVE - REG_HUMIDITY]),
            "alarms": optional(status[REG_ALARMS - REG_HUMIDITY]),
        }
