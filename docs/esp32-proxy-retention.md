# Keep the meter connected during a Home Assistant restart

An ESP32 running this optional ESPHome patch can keep one established BLE-YC01
connection open while Home Assistant is offline. The integration still takes
the measurements through the proxy. Measurements can be temporarily unavailable
during startup, and the integration may briefly reconnect when it resumes.

I tested this with ESPHome **2026.11.3** on an ESP32-S3 proxy and Home Assistant
**2026.12.2**. Use BLE-YC01 **1.8.0** or later. The patch targets the
ESPHome 2026.11.3 source and requires an ESP32 proxy that supports active
Bluetooth connections.

## Prepare the firmware

1. Back up the existing proxy YAML. Download the
   [ESPHome 2026.11.3 patch](../firmware/esphome-2026.11.3-bluetooth-proxy.patch)
   and save it as a local file.
2. On a computer with Git, get the upstream component and apply the patch.
   Replace the patch path with the location of the downloaded file.

   ```sh
   git clone --depth 1 --branch 2026.11.3 --filter=blob:none --sparse https://github.com/esphome/esphome.git esphome-2026.11.3
   cd esphome-2026.11.3
   git sparse-checkout set esphome/components/bluetooth_proxy
   git apply "/path/to/esphome-2026.11.3-bluetooth-proxy.patch"
   ```

3. Copy the patched `esphome/components/bluetooth_proxy` folder to
   `yc01_proxy/components/bluetooth_proxy` next to the proxy's existing YAML
   file. This folder should contain `__init__.py`, `bluetooth_proxy.cpp`, and
   `bluetooth_proxy.h`.
4. Merge these settings into the existing proxy YAML. Keep your existing
   settings, including API encryption, and add the override to the existing
   `external_components` list if there is one. Replace the example MAC with
   the **meter's Bluetooth address**, which appears in the BLE-YC01 config entry
   title by default. The API timeout setting allows the proxy to stay up
   during a longer Home Assistant outage.

   ```yaml
   api:
     reboot_timeout: 0s

   external_components:
     - source:
         type: local
         path: yc01_proxy/components
       components: [bluetooth_proxy]

   bluetooth_proxy:
     active: true
     retained_address: "AA:BB:CC:DD:EE:FF"
   ```

5. Validate the YAML, then build and install it on your existing proxy using
   ESPHome 2026.11.3. This installation restarts the proxy, so you may need
   to wake the meter once afterward.

## Enable it in Home Assistant

1. Find the **proxy's Bluetooth MAC address**. In the Home Assistant Bluetooth
   integration diagnostics, use the `source` value for the scanner that
   corresponds to your proxy.
2. In **Settings** > **Devices & services**, open **Configure** on your
   BLE-YC01 entry. Enter that proxy address in **Link-retaining ESPHome proxy
   MAC address** and save. This field expects the proxy address. The firmware
   YAML uses the meter address.
3. With the meter awake, reload the BLE-YC01 entry to apply the setting to
   the connection. Confirm that **Bluetooth connection** shows **Connected**
   and that **Refresh** returns a reading.
4. Restart Home Assistant and check that readings come back on their own.
   The proxy must stay powered and within Bluetooth range for it to hold
   the link while Core is down.

To return to standard behavior, clear the proxy MAC address in BLE-YC01,
restore your original ESPHome YAML, and reinstall the original firmware.
Check the patch against the target ESPHome release before updating the proxy
firmware to another version.

The patch modifies the upstream [ESPHome Bluetooth proxy](https://github.com/esphome/esphome/tree/2026.11.3/esphome/components/bluetooth_proxy).
See the [ESPHome license](../firmware/LICENSE-ESPHome) and
[external components documentation](https://esphome.io/components/external_components/).
