from typing import Dict
from homeassistant.components.sensor import SensorStateClass
from bluetti_bt_lib import FieldName


# Measured fields are MEASUREMENT; POWER_GENERATION is a counter and gets
# TOTAL_INCREASING. Three fields in FIELD_DEVICE_CLASS deliberately have no
# state class: REVERSE_CHARGING_TOP_UP_POWER is a threshold the user sets in
# watts for the station to pass through, and the Charger 2 charging voltage and
# charging power are settings the app writes that the station only echoes back.
# All three are reported so an owner can see a setting outside the app; a state
# class would pull configured settings into long-term statistics and graph them
# as live readings.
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
    FieldName.BATTERY_TEMPERATURE: SensorStateClass.MEASUREMENT,
    FieldName.BATTERY_VOLTAGE: SensorStateClass.MEASUREMENT,
    FieldName.BATTERY_CURRENT: SensorStateClass.MEASUREMENT,
    FieldName.BATTERY_POWER: SensorStateClass.MEASUREMENT,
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
