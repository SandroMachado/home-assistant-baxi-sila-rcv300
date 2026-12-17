"""Pure telemetry decoding helpers for Baxi Sila registers."""

from __future__ import annotations


UNAVAILABLE_VALUES = frozenset({0xFFFF, 0x5A5A})


def optional(raw: int) -> int | None:
    """Return ``None`` for firmware sentinel values."""
    return None if raw in UNAVAILABLE_VALUES else raw


def signed(raw: int) -> int | None:
    """Decode a signed 16-bit value while preserving unavailable values."""
    if raw in UNAVAILABLE_VALUES:
        return None
    return raw - 0x10000 if raw & 0x8000 else raw


def boolean(raw: int) -> bool | None:
    """Decode a Sila boolean while preserving unavailable values."""
    return None if raw in UNAVAILABLE_VALUES else bool(raw)


def temperatures(
    inside: int, outside: int, exhaust: int, supply: int
) -> tuple[int | None, int | None, int | None, int | None]:
    """Decode the four NTC registers and reject a known invalid block.

    Some Sila RCV 300 firmware returns 0 for INT, EXT and EXH while returning
    an unavailable sentinel for SUP.  Those three simultaneous zero readings
    are not credible room/duct temperatures and must not be exposed as 0 °C.

    A genuine 0 °C reading remains valid when the other probes provide
    plausible values.
    """
    if inside == outside == exhaust == 0 and supply in UNAVAILABLE_VALUES | {0}:
        return (None, None, None, None)
    return tuple(signed(raw) for raw in (inside, outside, exhaust, supply))
