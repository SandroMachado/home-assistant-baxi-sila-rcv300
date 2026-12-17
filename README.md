# Baxi Sila RCV 300 for Home Assistant

Unofficial Home Assistant custom integration for the **Baxi Sila RCV 300** heat-recovery ventilation unit. It communicates over **Modbus ASCII** through a transparent TCP-to-RS-485 gateway such as the PUSR/USR-W610.

The integration is local-only: no cloud service or external account is required.

## Features

- Fan control with Off, Low, Medium and High levels
- Holiday mode as a separate preset
- Indoor, outdoor, exhaust and supply temperatures
- Humidity and VOC readings when the optional sensors are installed
- Bypass, frost-protection and post-heater status
- Minimum and maximum speed, setpoints and alarm word
- UI-based setup through Home Assistant's integration flow

## Requirements

- Baxi Sila RCV 300
- A transparent TCP-to-RS-485 gateway tested with a PUSR/USR-W610
- Home Assistant 2024.1 or newer
- Exclusive access to the gateway while the integration is connected

## Wiring and gateway setup

Power down both devices before changing the wiring. Use the Sila's dedicated **MODBUS A/B/GND** terminals, not HMI or BOOST.

- Connect `A` to `A` and `B` to `B`.
- If the gateway only exposes A/B, leave the Sila GND isolated.
- Never connect the Sila GND terminal to a power-supply negative terminal.

Configure the gateway as follows:

- Wi-Fi STA mode
- TCP Server, port `8899`
- Transparent serial transport
- RS-485 enabled
- `19200` baud, 8 data bits, no parity, 2 stop bits (`8N2`)
- One TCP client
- RFC2217, AutoFrame, registration, heartbeat, Modbus polling and Socket B disabled

Apply each section and reboot the gateway after changing its settings.

## Installation

### HACS custom repository

1. In HACS, open **Integrations**.
2. Open the menu and choose **Custom repositories**.
3. Add this GitHub repository as an **Integration**.
4. Install **Baxi Sila RCV 300 (Modbus ASCII)** and restart Home Assistant.

### Manual installation

1. Copy `custom_components/baxi_sila_ascii` to `/config/custom_components/`.
2. Restart Home Assistant.

## Configuration

1. Open **Settings → Devices & services → Add integration**.
2. Search for **Baxi Sila RCV 300 (Modbus ASCII)**.
3. Enter the gateway IP address, TCP port (default `8899`) and Modbus address (default `1`).

Do not keep an old Home Assistant `modbus:` configuration for this unit active at the same time. Home Assistant's native RTU-over-TCP client sends binary Modbus RTU frames; this unit requires text-based Modbus ASCII frames.

## Notes

- Normal fan levels map to register values 1, 2 and 3. Value 4 is Holiday mode, not Boost.
- Optional sensors returning `0xFFFF` or `0x5A5A` are shown as unavailable instead of a false measurement.
- Isolated Modbus timeouts retain the last valid state; the device is marked
  unavailable only after three consecutive failed updates.
- Some firmware returns the invalid temperature block `0, 0, 0, 0x5A5A` even
  though the internal controller continues to operate normally. Version 1.2.1
  shows this block as unavailable instead of reporting three false `0 °C`
  measurements.
- The tested firmware accepts FC16 writes for fan speed and power state.
- Existing Portuguese automations using the `Férias` preset remain accepted for backward compatibility, while the UI now exposes `Holiday`.

## Troubleshooting

- **No gateway TX LED:** verify TCP server mode, port and transparent transport.
- **TX but no RX:** verify the MODBUS connector, A/B wiring and `19200 8N2` serial settings.
- **TX and RX but setup fails:** check the Modbus address and make sure no other TCP client owns the gateway.
- **Optional entity unavailable:** the physical sensor may not be installed; this is expected.

Enable debug logging if more detail is required:

```yaml
logger:
  logs:
    custom_components.baxi_sila_ascii: debug
```

## Development

Run the protocol tests without installing Home Assistant:

```bash
python test_protocol.py
```

An optional, read-only live test is available when the gateway is reachable:

```bash
python test_protocol.py --live --host 192.168.1.174 --port 8899
```

## Disclaimer

This community project is not affiliated with or endorsed by Baxi. Use it at your own risk. Validate wiring and register behavior against the documentation and firmware of your own unit before enabling controls.

## License

MIT
