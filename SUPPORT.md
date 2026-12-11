# Support

Start with the [installation and configuration instructions](README.md#installation).

## The monitor does not appear

Wake the monitor so it advertises. Close any phone app connected to it, then check
that Home Assistant has a Bluetooth adapter or ESPHome Bluetooth proxy that can
make active connections.

## Readings stop updating

Check the **Bluetooth connection** entity. If it is disconnected, check the
adapter or proxy and wake the monitor if needed. If it is connected, check the
polling interval and whether **Enable polling for updates** is enabled. Use
**Refresh** to request a reading over the current connection.

## Report an issue

Use the [issue forms](https://github.com/moryoav/ha-BLE-YC01/issues/new/choose). Include
the Home Assistant and BLE-YC01 versions, adapter or proxy type, device model, and
steps to reproduce the problem. If you have relevant logs, remove Bluetooth
addresses, network details, and other private information before sharing them.
Use the [security policy](SECURITY.md) for vulnerabilities.
