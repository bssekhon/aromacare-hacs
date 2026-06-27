# AromaCare for Home Assistant

A Home Assistant custom integration for AromaCare BLE aroma diffusers, reverse engineered from the official Android app's local Bluetooth Low Energy protocol (no cloud account or internet access required).

## Features

- **Fan** entity — turn diffusion on/off, set intensity (low/medium/high)
- **Switch** entity — ambient light on/off
- **Sensors** — capsule type, fragrance/oil type, firmware version, capsule remaining %, session remaining time

## Requirements

- A Home Assistant host with Bluetooth (built-in adapter, USB BLE adapter, or an [ESPHome Bluetooth proxy](https://esphome.io/components/bluetooth_proxy.html) if the diffuser isn't in range of the HA host itself)
- The diffuser powered on within BLE range

## Installation

### Via HACS (custom repository)

1. HACS → the `⋮` menu (top right) → **Custom repositories**
2. Add this repository's URL, category **Integration**
3. Find **AromaCare** in HACS and install it
4. Restart Home Assistant

### Manual

1. Copy `custom_components/aromacare/` into `<your config dir>/custom_components/`
2. Restart Home Assistant

## Setup

Settings → Devices & Services. The diffuser should be auto-discovered (it advertises a BLE name starting with `aromacare`) — click **Configure**. If not discovered automatically, use **+ Add Integration → AromaCare** and pick it from the list of nearby devices.

## Notes / caveats

- Only one BLE client can hold a connection to the diffuser at a time — close the official AromaCare app before/while using this integration.
- The protocol was reverse engineered from decompiled app source rather than verified against every firmware revision, so some field semantics (e.g. on/off and mode state) are best-effort inference. Please open an issue with debug logs (`custom_components.aromacare` logger) if something looks wrong on your device.
- Currently supports single-box (single capsule) devices.

## License

MIT
