"""Bluetti BT buttons."""

from __future__ import annotations
import logging
import async_timeout
from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.const import EntityCategory
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.update_coordinator import (
    CoordinatorEntity,
)

from bluetti_bt_lib import BluettiDevice, FieldName
from bluetti_bt_lib.fields import OneWaySwitchField

from .types import FullDeviceConfig, get_category
from . import device_info as dev_info, device_name, get_unique_id
from .const import DATA_COORDINATOR, DOMAIN, UNAVAILABLE_AFTER_FAILED_CYCLES
from .coordinator import PollingCoordinator
from .utils import (
    build_bluetti_device,
    debounced_available,
    mac_loggable,
    unique_id_logable,
)


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Setup button entities."""

    config = FullDeviceConfig.from_dict(entry.data)
    if config is None:
        logging.getLogger(__name__).error("Unable to parse Bluetti config entry")
        return None

    coordinator = hass.data[DOMAIN][entry.entry_id][DATA_COORDINATOR]

    logger = logging.getLogger(
        f"{__name__}.{mac_loggable(config.address).replace(':', '_')}"
    )

    if not isinstance(coordinator, PollingCoordinator):
        logger.error("No coordinator found")
        return None

    # Generate device info
    logger.info("Creating buttons for device with address %s", config.address)
    device_info = dev_info(entry)

    # Add buttons
    bluetti_device = build_bluetti_device(config.dev_type, config.name)

    buttons_to_add = []
    # A one-way switch arrives with the switch fields, because that is what it
    # is: a control the station cannot be talked back out of. The switch
    # platform hands those over here rather than building a toggle out of them.
    for field in bluetti_device.get_switch_fields():
        if not isinstance(field, OneWaySwitchField):
            continue

        buttons_to_add.append(
            BluettiButton(
                bluetti_device,
                config.address,
                coordinator,
                device_info,
                field,
                category=get_category(FieldName(field.name)),
                logger=logger,
            )
        )

    async_add_entities(buttons_to_add)


class BluettiButton(CoordinatorEntity, ButtonEntity):
    """Bluetti one-way control: a press, and no state to show for it."""

    def __init__(
        self,
        bluetti_device: BluettiDevice,
        address: str,
        coordinator: PollingCoordinator,
        device_info: DeviceInfo,
        field: OneWaySwitchField,
        category: EntityCategory | None = None,
        logger: logging.Logger = logging.getLogger(),
    ):
        """Init entity."""
        super().__init__(coordinator)
        self.coordinator = coordinator
        self._logger = logger

        e_name = f"{device_name(device_info)} {field.name}"
        # Reads and writes both go through the coordinator, which owns the
        # device, so this is kept only for the shared writable signature.
        self._bluetti_device = bluetti_device
        self._address = address
        self._field = field
        self._response_key = field.name
        self._unavailable_counter = 0

        self._attr_has_entity_name = True
        self._attr_device_info = device_info
        self._attr_translation_key = field.name
        self._attr_available = False
        self._attr_unique_id = get_unique_id(e_name)
        self._attr_entity_category = category

    @property
    def available(self) -> bool:
        """Return if entity is available."""
        return debounced_available(self.coordinator, self._attr_available)

    def _set_available(self):
        """Set button as available."""
        self._attr_available = True
        self._unavailable_counter = 0
        self._attr_extra_state_attributes = {}
        self.async_write_ha_state()

    def _set_unavailable(self, cause: str = "Unknown"):
        """Set button as unavailable."""
        # Capped at the threshold, because the attributes are published with the
        # counter in them: once the entity is unavailable Home Assistant skips
        # the state write when nothing has changed, but only if the counter has
        # stopped moving. An outage would otherwise rewrite every entity of a
        # tower station on every cycle for as long as it lasted.
        if self._unavailable_counter < UNAVAILABLE_AFTER_FAILED_CYCLES:
            self._unavailable_counter += 1

        self._attr_extra_state_attributes = {
            "unavailable_counter": self._unavailable_counter,
            "unavailable_cause": cause,
        }

        if self._unavailable_counter >= UNAVAILABLE_AFTER_FAILED_CYCLES:
            self._attr_available = False

        self.async_write_ha_state()

    @callback
    def _handle_coordinator_update(self) -> None:
        """Handle updated data from the coordinator."""

        # A button publishes no reading, so all a cycle can say about it is
        # whether the station is answering. What the poll carries for the field
        # is deliberately not consulted: it is the constant the field reports
        # because there is no state behind the control, and a station that
        # answers without it is still a station a press can reach.
        if not self.coordinator.last_update_success:
            self._set_unavailable("Polling failed")
            return

        if self.coordinator.data is None:
            self._logger.debug(
                "Data from coordinator is None",
            )
            self._set_unavailable("Data is None")
            return

        if not isinstance(self.coordinator.data, dict):
            self._logger.warning(
                "Invalid data from coordinator (button.%s)",
                unique_id_logable(self._attr_unique_id),
            )
            self._set_unavailable("Invalid data")
            return

        self._set_available()

    async def async_press(self) -> None:
        """Press the button."""
        self._logger.debug(
            "Press %s on %s", self._response_key, mac_loggable(self._address)
        )
        await self.write_to_device()

    async def write_to_device(self):
        """Send the action and report a station that refused it.

        There is nothing to read back: the action is the station going away, so
        the library confirms the press from the ACK the station sends for the
        write and reports the control off whatever happens afterwards. A press
        the station took therefore ends here, and the entities go unavailable
        once the polling notices the station has stopped answering.
        """
        self._logger.debug(
            "Write %s on %s",
            self._response_key,
            mac_loggable(self._address),
        )

        try:
            async with async_timeout.timeout(60):
                result = await self.coordinator.async_write_verified(
                    self._field.name, True
                )
        except (TimeoutError, ConnectionError) as err:
            self._logger.error(
                "Write operation failed for %s: %s",
                self._response_key,
                err,
            )
            raise ServiceValidationError(
                f"Bluetti could not reach the device to press {self._response_key}"
            ) from err

        if result is None or not result.write_succeeded:
            self._logger.error(
                "Write failed for %s; the station did not take the action",
                self._response_key,
            )
            raise ServiceValidationError(
                f"The Bluetti device did not accept {self._response_key}"
            )

        self._logger.debug(
            "Write accepted for %s: the station was told to shut down",
            self._response_key,
        )
