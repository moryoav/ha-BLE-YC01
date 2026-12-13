# BLE-YC01 for Home Assistant

<!-- ha-marketplace:exclude-start -->

[![Release][release-badge]][release-url]
[![Marketplace][marketplace-badge]][marketplace-url]
[![Validate][validate-badge]][validate-url]
[![License][license-badge]][license-url]

<!-- ha-marketplace:exclude-end -->

---

## ❤️ Help support this project

If BLE-YC01 is useful to you, you can support my work on Ko-fi or GitHub Sponsors.

<p>
  <a href="https://ko-fi.com/Y5B124NZ2L"><img src="https://img.shields.io/badge/Support_on_Ko--fi-FF5E5B?style=for-the-badge&amp;logo=kofi&amp;logoColor=white" alt="Support on Ko-fi" height="36"></a>
  &nbsp;
  <a href="https://github.com/sponsors/moryoav"><img src="https://img.shields.io/badge/Sponsor_on_GitHub-EA4AAA?style=for-the-badge&amp;logo=githubsponsors&amp;logoColor=white" alt="Sponsor on GitHub" height="36"></a>
</p>

---

A Home Assistant custom integration for the Yieryi BLE-YC01 pool monitor. It reads
water measurements over local Bluetooth and keeps the connection open between
readings to help the monitor stay awake.

[View the BLE-YC01 on AliExpress](https://s.click.aliexpress.com/e/_c43HfjBx)

<img src="assets/ble-yc01.jpg" alt="BLE-YC01 pool monitor, display, and companion app" width="360">

## Features

- **Pool measurements** for water temperature, pH, free chlorine, oxidation-reduction
  potential (ORP), electrical conductivity, dissolved solids, and salinity.
- **Battery level** and an estimated bromine sensor derived from the chlorine reading.
- **Persistent Bluetooth connection** with automatic reconnection and a connection status sensor.
- **Optional ESP32 proxy firmware** that keeps an established link open while Home Assistant restarts.
- **Polling interval** control for actions and dashboards, with a 30-minute
  default and a **Refresh** button for immediate readings.
- **Bluetooth signal diagnostics** based on the last advertisement.

<!-- ha-marketplace:exclude-start -->

## Installation

Use a connectable Bluetooth adapter or an ESPHome Bluetooth proxy with active
connections enabled. Close any phone app connected to the monitor before setup.

### Home Assistant Marketplace

[![Open BLE-YC01 in the Home Assistant Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=moryoav&repository=ha-BLE-YC01&category=integration)

On Home Assistant 2026.11 or later, BLE-YC01 is available as a custom repository.

1. Open **Settings** > **Marketplace**. If the button above does not open the
   repository, select **Add from link** and enter `https://github.com/moryoav/ha-BLE-YC01`.
   Connect GitHub if prompted and select **Integration** if asked for a type.
2. Open **BLE-YC01**, select **Install**, and confirm the installation.
3. Restart Home Assistant if prompted, then follow [Configuration](#configuration).

On older Home Assistant versions with HACS, add the same URL as a custom
**Integration** repository, download **BLE-YC01**, and restart Home Assistant.

### Manual

1. Download `ble_yc01.zip` from the [latest release][release-url].
2. Extract it into `config/custom_components/ble_yc01` so `manifest.json` is
   directly inside that directory.
3. Restart Home Assistant, then follow [Configuration](#configuration).

### Updating

Update the files through Marketplace, HACS, or the manual method, then restart
Home Assistant. For an existing setup, keep your BLE-YC01 entry and its entities.

<!-- ha-marketplace:exclude-end -->

## Configuration

[![Add the BLE-YC01 integration](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=ble_yc01)

Wake the monitor and add the discovered device under **Settings** > **Devices &
services**. You can also select **Add integration** and search for **BLE-YC01**.

Set **Data polling interval (minutes)** during setup or later using **Configure**
on the integration entry. The default is **30 minutes**. Enter a positive
whole number. Saving the interval starts the new countdown without reading
measurements or interrupting the connection.

### Optional ESP32 proxy setup

If your meter needs to be woken after a Home Assistant restart, you can set up an
[ESP32 Bluetooth proxy to retain its connection](docs/esp32-proxy-retention.md).
This requires the optional ESPHome firmware patch and a setting on the BLE-YC01
integration entry.

## Supported functionality

### Connection and measurements

The integration connects when its configuration entry loads, reads the initial measurements from `FF02`, and **keeps that connection open**. It reads measurements again every **30 minutes by default** over the same connection.

If the link drops, the integration attempts to reconnect immediately. Failed
attempts retry after 5 seconds. It also checks the client's local connection
state every 5 seconds in case a disconnect callback is missed. With automatic
polling enabled, a successful reconnect triggers one measurement read. The
next scheduled poll stays at its original time.

If a recovery read fails while Bluetooth is still connected, the integration
keeps the link open. If the meter drops the link again during that read, the
integration reconnects and leaves the next measurement to the scheduled poll.

One Bluetooth proxy connection slot stays occupied while connected. Measurement entities become unavailable while the connection is down. Disabling or unloading the integration closes the connection and stops reconnection attempts. With standard firmware and settings, stopping Home Assistant also closes the connection.

The connection worker remains active even if all sensor entities are disabled or Home Assistant's **Enable polling for updates** option is turned off. That option controls both scheduled and reconnect reads.

If radio interference or a proxy outage drops the link and the meter falls asleep, wake it manually so the integration can reconnect.

### Bluetooth connection status

The diagnostic binary sensor **Bluetooth connection** shows **Connected** (`on`) while the integration holds a usable connection and **Disconnected** (`off`) when it loses that connection, including during reconnection attempts. It stays available during disconnects so automations can trigger on `off`.

The sensor updates as soon as Home Assistant receives the Bluetooth disconnect notification, independently of the measurement interval. If that callback is missed but the client reports disconnected, the existing 5-second connection check detects it. Actual detection still depends on when the adapter or proxy reports the loss. Reconnection changes the sensor back to `on` without waiting for a measurement read.

The status sensor works with automatic measurement polling disabled. A decoding failure alone does not mean Bluetooth is disconnected. Unloading the integration or stopping Home Assistant makes its entities unavailable, as usual.

### Bluetooth signal strength

The diagnostic sensor **Bluetooth RSSI (last advertisement)** reports signal strength in dBm from Home Assistant's preferred connectable scanner. A value closer to zero means stronger reception. The `source` attribute identifies the reporting adapter or proxy, and `last_received` records when that advertisement was observed.

This value comes from the [last advertisement](https://developers.home-assistant.io/docs/core/bluetooth/api/). The reporting proxy may differ from the proxy holding that connection. If the YC01 stops advertising while connected, the sensor keeps its last value and original timestamp. It is unavailable until RSSI data is available.

Updates use passive advertisement callbacks, independently of measurement polling. They add no GATT reads, connections, or disconnections.

### Estimated bromine

**Estimated Bromine** is calculated as **Free Chlorine × 2.25**, in ppm, and updates with each successful measurement read. For example, 0.8 ppm chlorine-equivalent gives 1.8 ppm estimated bromine. It uses the same reading and adds no Bluetooth requests.

The factor follows [Hach's chlorine-to-bromine conversion table](https://cdn.hach.com/7FYZVWYB/at/338grtph9r8n6xvj83f6sn/DOC3165301173.pdf). The entity expresses a chlorine-equivalent reading on a bromine scale. The monitor reports the chlorine value used for the estimate.

### Change the polling interval

Use **Polling interval** on the BLE-YC01 device page or target that entity with
`number.set_value` in **Developer tools → Actions**, a script, or an automation.
Enter whole minutes, starting at 1.
Each change starts a new countdown on the existing Bluetooth connection. Home
Assistant saves the interval across restarts. [Home Assistant action reference](https://www.home-assistant.io/actions/number.set_value/)

This example sets the interval to five minutes. Replace the example entity ID
with your device's **Polling interval** entity.

```yaml
action: number.set_value
target:
  entity_id: number.ble_yc01_polling_interval
data:
  value: 5
```

Add the same number entity to an **Entities** card for a numeric input on your
dashboard. Use **Refresh** to take an immediate reading.

### Manual refresh

Press the device's **Refresh** button to read measurements immediately over the existing Bluetooth connection. Each press restarts the polling countdown from the time you pressed it. For example, with a 30-minute interval, pressing Refresh 15 minutes after the last read updates the data now and schedules the next read 30 minutes after the press.

The button also works when **Enable polling for updates** is turned off, performing one read without enabling scheduled polling. A failed read reports an error; the button is unavailable while Bluetooth is disconnected.

## Troubleshooting and support

See [SUPPORT.md](SUPPORT.md) for discovery and connection troubleshooting.
Use the [issue forms](https://github.com/moryoav/ha-BLE-YC01/issues/new/choose) to report
a bug or suggest an improvement.

## Development

I run the tests on Linux with Python 3.14:

```sh
python -m pip install -r requirements-test.txt
python -m pytest
ruff check .
ruff format --check .
```

The tests run Home Assistant with mocked Bluetooth transport. See [CONTRIBUTING.md](CONTRIBUTING.md) for contributor and release instructions.

## Credits

This fork is based on [jdeath/BLE-YC01](https://github.com/jdeath/BLE-YC01). The original decoding work came from @anasm2010, @RubenKona, and contributors to the [Home Assistant community discussion](https://community.home-assistant.io/t/pool-monitor-device-yieryi-ble-yc01).

[release-badge]: https://img.shields.io/github/v/release/moryoav/ha-BLE-YC01?style=flat-square
[release-url]: https://github.com/moryoav/ha-BLE-YC01/releases/latest
[marketplace-badge]: https://img.shields.io/badge/Marketplace-custom%20repository-41BDF5?style=flat-square
[marketplace-url]: #home-assistant-marketplace
[validate-badge]: https://github.com/moryoav/ha-BLE-YC01/actions/workflows/validate.yaml/badge.svg
[validate-url]: https://github.com/moryoav/ha-BLE-YC01/actions/workflows/validate.yaml
[license-badge]: https://img.shields.io/github/license/moryoav/ha-BLE-YC01?style=flat-square
[license-url]: LICENSE
