from typing import Dict
from homeassistant.components.sensor import SensorStateClass
from bluetti_bt_lib import FieldName


# Every field the station measures is listed here as MEASUREMENT, and every
# field in FIELD_DEVICE_CLASS appears here too, with one deliberate exception:
# REVERSE_CHARGING_TOP_UP_POWER is a threshold the user sets in watts for the
# station to pass through, not a reading the station reports, so it keeps its
# power device class but has no state class. Marking it MEASUREMENT would pull
# a configured setting into long-term statistics and graph it as if it were a
# live power reading. The Charger 2 charging voltage and charging power are the
# same case: the app writes them and the station only echoes them back, so they
# are reported so an owner can see the setting outside the app, not tracked as
# measurements of what the unit is doing.
FIELD_STATE_CLASS: Dict[FieldName, SensorStateClass] = {
    FieldName.AC_INPUT_CURRENT: SensorStateClass.MEASUREMENT,
    FieldName.AC_INPUT_FREQUENCY: SensorStateClass.MEASUREMENT,
    FieldName.AC_INPUT_POWER: SensorStateClass.MEASUREMENT,
    FieldName.AC_INPUT_VOLTAGE: SensorStateClass.MEASUREMENT,
    FieldName.AC_OUTPUT_FREQUENCY: SensorStateClass.MEASUREMENT,
    FieldName.AC_OUTPUT_CURRENT: SensorStateClass.MEASUREMENT,
    FieldName.AC_OUTPUT_POWER: SensorStateClass.MEASUREMENT,
    FieldName.AC_OUTPUT_VOLTAGE: SensorStateClass.MEASUREMENT,
    FieldName.AC_P1_CURRENT: SensorStateClass.MEASUREMENT,
    FieldName.AC_P1_POWER: SensorStateClass.MEASUREMENT,
    FieldName.AC_P1_VOLTAGE: SensorStateClass.MEASUREMENT,
    FieldName.AC_P2_CURRENT: SensorStateClass.MEASUREMENT,
    FieldName.AC_P2_POWER: SensorStateClass.MEASUREMENT,
    FieldName.AC_P2_VOLTAGE: SensorStateClass.MEASUREMENT,
    FieldName.AC_P3_CURRENT: SensorStateClass.MEASUREMENT,
    FieldName.AC_P3_POWER: SensorStateClass.MEASUREMENT,
    FieldName.AC_P3_VOLTAGE: SensorStateClass.MEASUREMENT,
    FieldName.B_VOLTAGE: SensorStateClass.MEASUREMENT,
    FieldName.B_CURRENT: SensorStateClass.MEASUREMENT,
    FieldName.B_IO_POWER: SensorStateClass.MEASUREMENT,
    FieldName.B_ALT_VOLTAGE: SensorStateClass.MEASUREMENT,
    FieldName.B_ALT_CURRENT: SensorStateClass.MEASUREMENT,
    FieldName.B_ALT_IO_POWER: SensorStateClass.MEASUREMENT,
    FieldName.BATTERY_SOC: SensorStateClass.MEASUREMENT,
    FieldName.DC_2_OUTPUT_VOLTAGE: SensorStateClass.MEASUREMENT,
    FieldName.DC_2_OUTPUT_CURRENT: SensorStateClass.MEASUREMENT,
    FieldName.DC_2_OUTPUT_POWER_TOTAL: SensorStateClass.MEASUREMENT,
    FieldName.DC_INPUT_CURRENT: SensorStateClass.MEASUREMENT,
    FieldName.DC_INPUT_POWER: SensorStateClass.MEASUREMENT,
    FieldName.DC_INPUT_VOLTAGE: SensorStateClass.MEASUREMENT,
    FieldName.DC_OUTPUT_POWER: SensorStateClass.MEASUREMENT,
    FieldName.GRID_FREQUENCY: SensorStateClass.MEASUREMENT,
    FieldName.GRID_P1_CURRENT: SensorStateClass.MEASUREMENT,
    FieldName.GRID_P1_POWER: SensorStateClass.MEASUREMENT,
    FieldName.GRID_P1_VOLTAGE: SensorStateClass.MEASUREMENT,
    FieldName.GRID_P2_CURRENT: SensorStateClass.MEASUREMENT,
    FieldName.GRID_P2_POWER: SensorStateClass.MEASUREMENT,
    FieldName.GRID_P2_VOLTAGE: SensorStateClass.MEASUREMENT,
    FieldName.GRID_P3_CURRENT: SensorStateClass.MEASUREMENT,
    FieldName.GRID_P3_POWER: SensorStateClass.MEASUREMENT,
    FieldName.GRID_P3_VOLTAGE: SensorStateClass.MEASUREMENT,
    FieldName.INTERNAL_AC_FREQUENCY: SensorStateClass.MEASUREMENT,
    FieldName.INTERNAL_AC_VOLTAGE: SensorStateClass.MEASUREMENT,
    FieldName.INTERNAL_DC_INPUT_CURRENT: SensorStateClass.MEASUREMENT,
    FieldName.INTERNAL_DC_INPUT_POWER: SensorStateClass.MEASUREMENT,
    FieldName.INTERNAL_DC_INPUT_VOLTAGE: SensorStateClass.MEASUREMENT,
    FieldName.POWER_GENERATION: SensorStateClass.TOTAL_INCREASING,
    FieldName.PV_S1_CURRENT: SensorStateClass.MEASUREMENT,
    FieldName.PV_S1_POWER: SensorStateClass.MEASUREMENT,
    FieldName.PV_S1_VOLTAGE: SensorStateClass.MEASUREMENT,
    FieldName.PV_S2_CURRENT: SensorStateClass.MEASUREMENT,
    FieldName.PV_S2_POWER: SensorStateClass.MEASUREMENT,
    FieldName.PV_S2_VOLTAGE: SensorStateClass.MEASUREMENT,
    FieldName.SM_P1_CURRENT: SensorStateClass.MEASUREMENT,
    FieldName.SM_P1_POWER: SensorStateClass.MEASUREMENT,
    FieldName.SM_P1_VOLTAGE: SensorStateClass.MEASUREMENT,
    FieldName.SM_P2_CURRENT: SensorStateClass.MEASUREMENT,
    FieldName.SM_P2_POWER: SensorStateClass.MEASUREMENT,
    FieldName.SM_P2_VOLTAGE: SensorStateClass.MEASUREMENT,
    FieldName.SM_P3_CURRENT: SensorStateClass.MEASUREMENT,
    FieldName.SM_P3_POWER: SensorStateClass.MEASUREMENT,
    FieldName.SM_P3_VOLTAGE: SensorStateClass.MEASUREMENT,
    FieldName.TIME_REMAINING: SensorStateClass.MEASUREMENT,
    # Battery packs
    FieldName.PACK_BATTERY_SOC: SensorStateClass.MEASUREMENT,
    FieldName.PACK_VOLTAGE: SensorStateClass.MEASUREMENT,
}


def get_state_class(field: FieldName) -> str | None:
    state_class = FIELD_STATE_CLASS.get(field)

    if state_class is None:
        return None

    return state_class.value
