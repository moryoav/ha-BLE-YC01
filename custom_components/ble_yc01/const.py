"""Constants for YC01 BLE."""

from datetime import timedelta

DOMAIN = "ble_yc01"

CONF_POLL_INTERVAL = "poll_interval_minutes"
CONF_RETAINED_PROXY = "retained_proxy"
DEFAULT_POLL_INTERVAL = 30
MIN_POLL_INTERVAL = 1
MAX_POLL_INTERVAL = timedelta.max // timedelta(minutes=1)
