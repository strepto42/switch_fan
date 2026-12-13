"""Constants for the Switch Fan integration."""

from datetime import timedelta

DOMAIN = "switch_fan"

CONF_HIDE_MEMBERS = "hide_members"
CONF_INTERLOCKED = "interlocked"

ATTR_LAST_PERCENTAGE = "last_percentage"

# After the fan turns a switch off, that switch turning on again within this
# time is a late report from the device, not a press.
LATE_REPORT_WINDOW = timedelta(seconds=5)
