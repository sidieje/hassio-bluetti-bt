from homeassistant.const import EntityCategory
from bluetti_bt_lib import FieldName


# Identity, firmware and hardware detail: useful for support, not for daily
# use. These are the same fields on every power station, so the grouping is
# shared rather than repeated per device.
DIAGNOSTICS = [
    FieldName.DEVICE_SN,
    FieldName.DEVICE_TYPE,
    FieldName.WIFI_NAME,
    FieldName.VER_ARM,
    FieldName.VER_DSP,
    FieldName.VER_BMS,
    # How many packs the station reports as installed, which says something
    # about the hardware fitment rather than what the user controls.
    FieldName.PACK_NUM,
    # Split phase wiring is a one-off install setting, not an everyday control.
    FieldName.CTRL_SPLIT_PHASE,
    FieldName.CTRL_SPLIT_PHASE_MODE,
]

# Settings that tune how a station behaves. Kept field-keyed so every device
# that declares the field gets the same layout for free.
CONFIGS = [
    FieldName.BATTERY_SOC_RANGE_END,
    FieldName.BATTERY_SOC_RANGE_START,
    FieldName.CTRL_CHARGING_MODE,
    FieldName.CTRL_DISPLAY_TIMEOUT,
    FieldName.CTRL_ECO_MIN_POWER_AC,
    FieldName.CTRL_ECO_MIN_POWER_DC,
    FieldName.CTRL_ECO_TIME_MODE,
    FieldName.CTRL_ECO_TIME_MODE_AC,
    FieldName.CTRL_ECO_TIME_MODE_DC,
    FieldName.CTRL_GRID_CHARGE_ON,
    FieldName.CTRL_GRID_STABILIZING,
    FieldName.CTRL_TIME_CONTROL_ON,
    FieldName.CTRL_UPS_MODE,
]


def get_category(field: FieldName, writable: bool = True) -> EntityCategory | None:
    """Category used to group an entity on the Home Assistant device page.

    Home Assistant puts uncategorized switch/number/select entities in the
    "Controls" section, so the power and eco toggles (CTRL_AC, CTRL_DC,
    CTRL_ECO_AC, CTRL_ECO_DC, CTRL_POWER_LIFTING, CTRL_SLEEP_MODE)
    deliberately have no category here; everything that tunes how a device
    behaves is CONFIG and lands in the "Configuration" section.

    CTRL_POWER_OFF is uncategorized on both platforms that build it. On the
    models that can be talked back out of it it is an ordinary toggle, and on
    the ones that cannot it is the Shutdown button, where filing it under a
    category would bury a control the owner asked for one press away.

    A setting that this particular model cannot write (the eco thresholds are
    writable on the EL portables but read-only on the AC70 and AC180) is only
    informative there, so it is filed under Diagnostic instead. Only the sensor
    platform passes writable; the switch, number and select platforms use the
    default.
    """
    if field in DIAGNOSTICS:
        return EntityCategory.DIAGNOSTIC
    if field in CONFIGS:
        return EntityCategory.CONFIG if writable else EntityCategory.DIAGNOSTIC
    return None
