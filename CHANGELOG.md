# Changelog

## 1.9.0

- Added a per-device Polling interval control for the `number.set_value` action and dashboard cards.
- Saved interval changes across restarts and started the new countdown on the existing Bluetooth connection.

## 1.8.0

- Added optional ESP32 Bluetooth proxy firmware that keeps an established BLE-YC01 link open while Home Assistant restarts.
- Added an opt-in proxy setting and [ESPHome setup instructions](https://github.com/moryoav/ha-BLE-YC01/blob/v1.8.0/docs/esp32-proxy-retention.md).

## 1.7.3

- Added one immediate measurement read after automatic Bluetooth reconnection when polling is enabled.
- Preserved the regular polling schedule and kept a healthy connection open after a failed recovery read.
- Made measurement timeouts explicit in the Home Assistant log.

## 1.7.2

- Prepared BLE-YC01 for Marketplace with installation buttons, a brand icon, and community files.
- Added automatic GitHub releases with `ble_yc01.zip` and changelog notes on version tags.
- Added the Pools & spas Marketplace category.
- Kept concentration sensors on ppm without using a deprecated Home Assistant constant.

## 1.7.1

- Added Marketplace installation instructions and community contribution and support files.
- Bundled a brand icon and added release ZIP packaging and validation.

## 1.7.0

- Added a diagnostic Bluetooth connection binary sensor that reports connected or disconnected independently of measurement polling.
- Kept connection status readable during disconnects and measurement failures, using existing disconnect events and the 5-second fallback check.

## 1.6.0

- Added a diagnostic Bluetooth RSSI sensor in dBm using the last advertisement from a connectable scanner.
- Included the reporting source and original observation timestamp to identify potentially stale readings.
- Updated signal strength passively without changing the persistent connection or measurement schedule.

## 1.5.0

- Added an Estimated Bromine sensor in ppm, calculated as the chlorine reading multiplied by 2.25.
- Updated the estimate with each measurement read without additional Bluetooth traffic.

## 1.4.0

- Added a Refresh button to read measurements immediately without disconnecting.
- Restarted the polling countdown from each button press, replacing the previous scheduled read.
- Allowed manual reads while automatic polling is disabled.

## 1.3.0

- Added a data polling interval in minutes during setup and through Configure, defaulting to 30 minutes.
- Applied interval changes without reloading the integration, disconnecting, or reading measurements immediately.
- Preserved the 30-minute default for existing installations.

## 1.2.0

- Added a persistent Bluetooth connection to keep the device connected between measurements.
- Preserved the original FF02 measurement decoding and 30-minute polling interval.
- Added immediate reconnection after disconnects and 5-second retries without extra measurement reads.
- Added connection cleanup on setup failure, unload, and shutdown.
- Removed temporary connection probes from discovery and preserved existing measurement entity IDs.
