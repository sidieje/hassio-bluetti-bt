"""Tests for the Bluetti button entity: a press, and nothing to read back.

availability_test.py drives the shared availability debounce through unbound
methods, but nothing exercised _handle_coordinator_update on this platform: the
guards that decide whether the station is reachable at all ran untested.

The button is built from OneWaySwitchField, which has no state behind it: it
parses as off whatever the register holds, and the action is the station going
away. Two consequences are pinned here rather than left to the library -- a
press the station acknowledged must not be treated as unverified the way a
switch write is, and a station that answers without the field in its payload is
still a station a press can reach.

The rest checks the handover between platforms. The field arrives with the
switch fields, so switch.py has to hand it over instead of building a toggle
that would sit permanently off, and the encrypted binary-sensor mirror has to
skip it or it claims the button's unique_id.
"""

import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import entity_registry as er

from bluetti_bt_lib import FieldName
from bluetti_bt_lib.devices import DEVICES
from bluetti_bt_lib.fields import OneWaySwitchField, SwitchField

import custom_components.bluetti_bt.binary_sensor as binary_sensor_platform
import custom_components.bluetti_bt.button as button_platform
import custom_components.bluetti_bt.switch as switch_platform
from custom_components.bluetti_bt.button import BluettiButton
from custom_components.bluetti_bt.const import DATA_COORDINATOR, DOMAIN
from custom_components.bluetti_bt.coordinator import PollingCoordinator

FIELD_NAME = FieldName.CTRL_POWER_OFF.value
ADDRESS = 2013

# Models that can only be switched off over Bluetooth, so the control is a
# button there. AC200L is the counterexample: it names the same field but ships
# an ordinary two-way switch, and must keep its toggle.
ONE_WAY_MODELS = ("EL100V2", "EL100mini", "AP300")
TOGGLE_MODELS = ("AC200L", "AC200M", "AC200PL", "EB3A")


def verified_result() -> SimpleNamespace:
    """What the library reports for a press the station acknowledged."""
    return SimpleNamespace(
        write_succeeded=True,
        readback_succeeded=True,
        verified=True,
        values={FIELD_NAME: False},
    )


class TestBluettiButtonPress(unittest.IsolatedAsyncioTestCase):
    """Test what a press sends and how a station that refused it is reported."""

    def make_button(self, result):
        """Create a button without initializing Home Assistant."""
        button = object.__new__(BluettiButton)
        button._logger = Mock()
        button._address = "AA:BB:CC:DD:EE:FF"
        button._response_key = FIELD_NAME
        button._field = SimpleNamespace(name=FIELD_NAME)
        button.coordinator = SimpleNamespace(
            async_write_verified=AsyncMock(return_value=result)
        )
        return button

    async def test_press_sends_the_action_once(self):
        """A press is the whole control, so it writes on and writes it once."""
        button = self.make_button(verified_result())

        await button.async_press()

        button.coordinator.async_write_verified.assert_awaited_once_with(
            FIELD_NAME, True
        )

    async def test_acknowledged_press_is_not_read_back(self):
        """The station going away is the expected outcome, so there is nothing
        to verify against and an acknowledged press must not be reported as a
        failure the way an unverified switch write is."""
        button = self.make_button(
            SimpleNamespace(
                write_succeeded=True,
                readback_succeeded=False,
                verified=False,
                values=None,
            )
        )

        await button.async_press()

        button._logger.warning.assert_not_called()
        button._logger.error.assert_not_called()

    async def test_refused_write_is_reported(self):
        """A station that did not take the action should be visible in the UI."""
        button = self.make_button(
            SimpleNamespace(
                write_succeeded=False,
                readback_succeeded=False,
                verified=False,
                values=None,
            )
        )

        with self.assertRaises(ServiceValidationError):
            await button.async_press()

        button._logger.error.assert_called_once_with(
            "Write failed for %s; the station did not take the action",
            FIELD_NAME,
        )

    async def test_missing_result_is_reported(self):
        """A coordinator that returns nothing did not confirm the press."""
        button = self.make_button(None)

        with self.assertRaises(ServiceValidationError):
            await button.async_press()

    async def test_lost_connection_is_reported(self):
        """A press that never reached the device should be visible in the UI."""
        button = self.make_button(None)
        button.coordinator.async_write_verified = AsyncMock(
            side_effect=ConnectionError("no response")
        )

        with self.assertRaises(ServiceValidationError) as raised:
            await button.async_press()

        self.assertIsInstance(raised.exception.__cause__, ConnectionError)
        button._logger.error.assert_called_once_with(
            "Write operation failed for %s: %s",
            FIELD_NAME,
            raised.exception.__cause__,
        )

    async def test_timeout_is_reported(self):
        """A station that stops answering mid-write still reads as a failure:
        the press is only confirmed by the ACK, and this one never got one."""
        button = self.make_button(None)
        button.coordinator.async_write_verified = AsyncMock(
            side_effect=TimeoutError("timed out")
        )

        with self.assertRaises(ServiceValidationError) as raised:
            await button.async_press()

        self.assertIsInstance(raised.exception.__cause__, TimeoutError)


class TestBluettiButtonUpdate(unittest.TestCase):
    """Test how a button turns a coordinator cycle into availability."""

    def make_button(self, data, last_update_success: bool = True):
        """Create a button without initializing Home Assistant."""
        button = object.__new__(BluettiButton)
        button._logger = Mock()
        button._response_key = FIELD_NAME
        button._field = SimpleNamespace(name=FIELD_NAME)
        button._attr_unique_id = "AABBCCDDEEFF_ctrl_power_off"
        button._attr_available = True
        button._attr_extra_state_attributes = {}
        button._unavailable_counter = 0
        button.coordinator = SimpleNamespace(
            data=data,
            last_update_success=last_update_success,
            consecutive_failures=0,
        )
        # A button publishes no state, so the only thing a write can carry is
        # availability; record it to catch a state that is only set after the
        # last write.
        button.writes: list[bool] = []
        button.async_write_ha_state = Mock(
            side_effect=lambda: button.writes.append(button._attr_available)
        )
        return button

    def assert_unavailable_reported(self, button, cause: str) -> None:
        """A rejected cycle should report the cause and not mark it available."""
        self.assertEqual(
            button._attr_extra_state_attributes.get("unavailable_cause"), cause
        )
        button.async_write_ha_state.assert_called_once_with()
        self.assertEqual(button.writes, [True])

    def test_failed_poll_is_not_read_as_fresh_data(self):
        """A failed cycle must not mark the button usable, even though data
        still holds the last good dict."""
        button = self.make_button({FIELD_NAME: False}, last_update_success=False)

        button._handle_coordinator_update()

        self.assert_unavailable_reported(button, "Polling failed")

    def test_none_data_reports_data_is_none(self):
        """No dict at all is a distinct cause from an empty one."""
        button = self.make_button(None)

        button._handle_coordinator_update()

        self.assert_unavailable_reported(button, "Data is None")
        button._logger.debug.assert_called_with("Data from coordinator is None")

    def test_non_dict_data_reports_invalid_data(self):
        """Coordinator data that is not a mapping cannot be indexed by key."""
        button = self.make_button("not a dict")

        button._handle_coordinator_update()

        self.assert_unavailable_reported(button, "Invalid data")

    def test_station_answered_without_the_field_is_still_pressable(self):
        """Unlike a switch, a button has no reading to be missing, so a station
        that answers without the control in its payload is still reachable."""
        button = self.make_button({"other_field": True})

        button._handle_coordinator_update()

        self.assertTrue(button.available)
        self.assertNotIn("unavailable_cause", button._attr_extra_state_attributes)
        self.assertEqual(button._unavailable_counter, 0)

    def test_field_value_is_never_consulted(self):
        """The field reports False whatever the register holds, so a False in
        the payload is not a reason to hide or disable the button."""
        button = self.make_button({FIELD_NAME: False})

        button._handle_coordinator_update()

        self.assertTrue(button.available)
        self.assertEqual(button.writes, [True])

    def test_a_good_cycle_clears_a_previous_outage(self):
        """The counter from an outage must not keep the button unavailable."""
        button = self.make_button({FIELD_NAME: False})
        button._unavailable_counter = 3
        button._attr_extra_state_attributes = {"unavailable_cause": "Invalid data"}

        button._handle_coordinator_update()

        self.assertEqual(button._unavailable_counter, 0)
        self.assertEqual(button._attr_extra_state_attributes, {})
        self.assertTrue(button.available)


class _HassStub:
    """Home Assistant stand-in holding just what platform setup reads."""

    def __init__(self, data: dict) -> None:
        self.data = data


def make_hass() -> _HassStub:
    registry = Mock()
    registry.async_get_entity_id.side_effect = lambda *args, **kwargs: None
    return _HassStub(
        {
            DOMAIN: {"entry-1": {DATA_COORDINATOR: Mock(spec=PollingCoordinator)}},
            er.DATA_REGISTRY: registry,
        }
    )


def make_entry(dev_type: str, use_encryption: bool = False) -> SimpleNamespace:
    return SimpleNamespace(
        entry_id="entry-1",
        title=dev_type,
        options={},
        data={
            "address": "AA:BB:CC:DD:EE:FF",
            "name": f"{dev_type}1234567",
            "type": dev_type,
            "use_encryption": use_encryption,
            "polling_interval": 20,
            "polling_timeout": 45,
            "max_retries": 5,
            "pack_poll_interval": 0,
        },
    )


async def create(platform, dev_type: str, use_encryption: bool = False) -> list:
    created: list = []
    await platform.async_setup_entry(
        make_hass(), make_entry(dev_type, use_encryption), created.extend
    )
    return created


class TestOneWayFieldIsHandedOver(unittest.IsolatedAsyncioTestCase):
    """The library ships the control with the switch fields; the platforms
    have to split it up without losing it or duplicating it."""

    def test_one_way_models_expose_the_control(self):
        """Each one-way model declares the field once, as a one-way switch at
        the shutdown register, and not as a sensor."""
        for dev_type in ONE_WAY_MODELS:
            device = DEVICES[dev_type]()
            with self.subTest(dev_type=dev_type):
                power_off = [
                    field
                    for field in device.get_switch_fields()
                    if field.name == FIELD_NAME
                ]

                self.assertEqual(len(power_off), 1)
                self.assertIsInstance(power_off[0], OneWaySwitchField)
                self.assertEqual(power_off[0].address, ADDRESS)
                self.assertNotIn(
                    FIELD_NAME,
                    [field.name for field in device.get_sensor_fields()],
                )

    async def test_button_platform_builds_it_and_switch_does_not(self):
        """A one-way model gets exactly one button and no toggle for it."""
        for dev_type in ONE_WAY_MODELS:
            with self.subTest(dev_type=dev_type):
                buttons = await create(button_platform, dev_type)
                switches = await create(switch_platform, dev_type)

                self.assertEqual(
                    [button.unique_id for button in buttons],
                    [f"{dev_type.lower()}_ctrl_power_off"],
                )
                self.assertIsInstance(buttons[0], BluettiButton)
                self.assertEqual(buttons[0]._attr_translation_key, FIELD_NAME)
                self.assertNotIn(
                    FIELD_NAME,
                    [switch._response_key for switch in switches],
                )

    async def test_toggle_models_keep_their_switch(self):
        """The same field name is an ordinary two-way switch on other models,
        so the exclusion has to be by field type and never by name."""
        for dev_type in TOGGLE_MODELS:
            device = DEVICES[dev_type]()
            with self.subTest(dev_type=dev_type):
                power_off = [
                    field
                    for field in device.get_switch_fields()
                    if field.name == FIELD_NAME
                ]

                self.assertEqual(len(power_off), 1)
                self.assertIsInstance(power_off[0], SwitchField)
                self.assertNotIsInstance(power_off[0], OneWaySwitchField)

                buttons = await create(button_platform, dev_type)
                switches = await create(switch_platform, dev_type)

                self.assertEqual(buttons, [])
                self.assertIn(
                    FIELD_NAME,
                    [switch._response_key for switch in switches],
                )

    async def test_models_without_the_control_get_no_button(self):
        """A model that never declares the field must not gain a dead button."""
        for dev_type in ("AC300", "AC500"):
            with self.subTest(dev_type=dev_type):
                self.assertEqual(await create(button_platform, dev_type), [])

    async def test_encrypted_station_does_not_mirror_it(self):
        """An encrypted station mirrors every switch as a read-only binary
        sensor, but this one has no state to mirror and the mirror would claim
        the button's unique_id, so the registry would drop one of the two."""
        buttons = await create(button_platform, "EL100V2", use_encryption=True)
        mirrors = await create(binary_sensor_platform, "EL100V2", use_encryption=True)

        self.assertEqual(
            [button.unique_id for button in buttons],
            ["el100v2_ctrl_power_off"],
        )
        self.assertNotIn(
            "el100v2_ctrl_power_off",
            [mirror.unique_id for mirror in mirrors],
        )
        # The other switches are still mirrored, so the exclusion is targeted.
        self.assertIn("el100v2_ctrl_ac", [mirror.unique_id for mirror in mirrors])


if __name__ == "__main__":
    unittest.main()
