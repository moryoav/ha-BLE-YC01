# Contributing

I welcome bug reports, documentation fixes, and focused changes. Please follow the
[code of conduct](CODE_OF_CONDUCT.md) and use the [issue forms](https://github.com/moryoav/ha-BLE-YC01/issues/new/choose)
for reports or larger proposals.

Keep Home Assistant setup, connection handling, and entities in
`custom_components/ble_yc01/`. The bundled `BLE_YC01/` module decodes device
readings and ships with the integration. Preserve existing config entries and
entity IDs when making changes.

Run the [development checks](README.md#development) before opening a pull request.
Describe what you tested and whether it involved real hardware. For Bluetooth
changes, include the adapter or proxy type, and omit private configuration and
Bluetooth addresses from logs. Use [SECURITY.md](SECURITY.md) for vulnerabilities.

## Releases

Set the version in the integration manifest and add matching notes to
[CHANGELOG.md](CHANGELOG.md). After Tests, Validate (HACS), and Hassfest pass
on the commit, push a tag named `vX.Y.Z`. The Release workflow runs the checks
again, builds `ble_yc01.zip` from the tagged integration files, and publishes the
ZIP with the matching changelog notes on GitHub.
