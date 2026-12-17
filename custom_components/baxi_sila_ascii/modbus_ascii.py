"""Minimal asynchronous Modbus ASCII client over a transparent TCP socket."""

from __future__ import annotations

import asyncio
from collections.abc import Iterable


class ModbusAsciiError(Exception):
    """Base communication error."""


class ModbusAsciiProtocolError(ModbusAsciiError):
    """Invalid or exception response from the device."""


def lrc(data: bytes) -> int:
    """Return the Modbus ASCII longitudinal redundancy check."""
    return (-sum(data)) & 0xFF


def encode_frame(payload: bytes) -> bytes:
    """Encode a payload as a Modbus ASCII frame."""
    framed = payload + bytes((lrc(payload),))
    return b":" + framed.hex().upper().encode("ascii") + b"\r\n"


def decode_frame(frame: bytes) -> bytes:
    """Decode and validate a Modbus ASCII frame, excluding its LRC."""
    frame = frame.strip()
    if not frame.startswith(b":"):
        raise ModbusAsciiProtocolError("Response does not start with ':'")
    try:
        raw = bytes.fromhex(frame[1:].decode("ascii"))
    except (UnicodeDecodeError, ValueError) as err:
        raise ModbusAsciiProtocolError("Response contains invalid hexadecimal data") from err
    if len(raw) < 3 or sum(raw) & 0xFF:
        raise ModbusAsciiProtocolError("Invalid response LRC")
    return raw[:-1]


class ModbusAsciiTcpClient:
    """One-master Modbus ASCII client for a transparent TCP/RS485 gateway."""

    def __init__(self, host: str, port: int, slave: int, timeout: float = 4.0) -> None:
        self.host = host
        self.port = port
        self.slave = slave
        self.timeout = timeout
        self._reader: asyncio.StreamReader | None = None
        self._writer: asyncio.StreamWriter | None = None
        self._lock = asyncio.Lock()
        self.retry_delay = 1.0

    async def connect(self) -> None:
        """Open the socket if necessary."""
        if self._writer is not None and not self._writer.is_closing():
            return
        self._reader, self._writer = await asyncio.wait_for(
            asyncio.open_connection(self.host, self.port), self.timeout
        )

    async def close(self) -> None:
        """Close the socket."""
        writer, self._writer, self._reader = self._writer, None, None
        if writer is not None:
            writer.close()
            try:
                await writer.wait_closed()
            except (ConnectionError, OSError):
                pass

    async def _exchange(self, function: int, body: bytes) -> bytes:
        async with self._lock:
            for attempt in range(2):
                try:
                    await self.connect()
                    assert self._reader is not None and self._writer is not None
                    self._writer.write(encode_frame(bytes((self.slave, function)) + body))
                    await asyncio.wait_for(self._writer.drain(), self.timeout)
                    frame = await asyncio.wait_for(self._reader.readuntil(b"\r\n"), self.timeout)
                    response = decode_frame(frame)
                    if len(response) < 2 or response[0] != self.slave:
                        raise ModbusAsciiProtocolError("Response has an unexpected slave address")
                    if response[1] == (function | 0x80):
                        code = response[2] if len(response) > 2 else -1
                        raise ModbusAsciiProtocolError(f"Modbus exception {code}")
                    if response[1] != function:
                        raise ModbusAsciiProtocolError("Response has an unexpected function")
                    return response[2:]
                except (asyncio.TimeoutError, ConnectionError, OSError, asyncio.IncompleteReadError):
                    await self.close()
                    if attempt:
                        raise ModbusAsciiError("No response from Baxi Sila")
                    # The W610 accepts a single TCP client.  Give it time to
                    # release the failed session before opening the retry.
                    await asyncio.sleep(self.retry_delay)
            raise ModbusAsciiError("No response from Baxi Sila")

    async def read_coils(self, address: int, count: int = 1) -> list[bool]:
        """Read coils with function 01."""
        data = await self._exchange(0x01, address.to_bytes(2, "big") + count.to_bytes(2, "big"))
        if not data or len(data) != data[0] + 1:
            raise ModbusAsciiProtocolError("Invalid coil response length")
        return [bool(data[1 + index // 8] & (1 << (index % 8))) for index in range(count)]

    async def read_registers(self, function: int, address: int, count: int) -> list[int]:
        """Read holding (03) or input (04) registers."""
        if function not in (0x03, 0x04):
            raise ValueError("Only functions 03 and 04 are supported")
        data = await self._exchange(function, address.to_bytes(2, "big") + count.to_bytes(2, "big"))
        if not data or data[0] != count * 2 or len(data) != count * 2 + 1:
            raise ModbusAsciiProtocolError("Invalid register response length")
        return [int.from_bytes(data[1 + i * 2 : 3 + i * 2], "big") for i in range(count)]

    async def write_coil(self, address: int, value: bool) -> None:
        """Write one coil using the documented multiple-coil function 15."""
        packed = b"\x01" if value else b"\x00"
        body = address.to_bytes(2, "big") + b"\x00\x01\x01" + packed
        data = await self._exchange(0x0F, body)
        if data != address.to_bytes(2, "big") + b"\x00\x01":
            raise ModbusAsciiProtocolError("Write-coil acknowledgement mismatch")

    async def write_registers(self, address: int, values: Iterable[int]) -> None:
        """Write holding registers using the documented function 16."""
        values = list(values)
        payload = b"".join(int(value).to_bytes(2, "big", signed=False) for value in values)
        body = address.to_bytes(2, "big") + len(values).to_bytes(2, "big") + bytes((len(payload),)) + payload
        data = await self._exchange(0x10, body)
        if data != address.to_bytes(2, "big") + len(values).to_bytes(2, "big"):
            raise ModbusAsciiProtocolError("Write-register acknowledgement mismatch")

