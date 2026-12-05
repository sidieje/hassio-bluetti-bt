"""Constants for the Bluetti BT integration."""

DOMAIN = "bluetti_bt"
MANUFACTURER = "Bluetti"

DATA_COORDINATOR = "coordinator"

# How many consecutive failed poll cycles an entity waits before it goes
# unavailable. Four platforms once initialised _unavailable_counter to 5 while
# sensor used 0, so one failed cycle at startup dropped the former but not the
# latter. All six now start at 0 and compare against this shared constant.
#
# The window is deliberately counted in cycles rather than in seconds, so the
# detection latency is 5 x polling_interval: about 100s at the 20s default and
# 25s at the 5s floor, but longer if the interval is raised. Timing it in
# seconds instead would need the coordinator to record its own last success,
# because Home Assistant only keeps last_update_success_time on
# TimestampDataUpdateCoordinator, which this integration does not use.
#
# Both counters behind this threshold reset on any successful cycle: the
# coordinator's consecutive_failures in _async_poll, and each entity's own
# _unavailable_counter in _set_available. A station that answers one poll in
# five is therefore never marked unavailable. That is the anti-flap tradeoff
# rather than a bug: an intermittent station would otherwise flicker its
# entities every other cycle. Lower this constant if latency matters more than
# flapping.
UNAVAILABLE_AFTER_FAILED_CYCLES = 5
