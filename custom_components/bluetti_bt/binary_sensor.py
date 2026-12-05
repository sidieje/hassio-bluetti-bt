"""Bluetti BT sensors."""

from __future__ import annotations
import logging
from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.const import EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.update_coordinator import (
    CoordinatorEntity,
)
from bluetti_bt_lib import FieldName
from bluetti_bt_lib.fields import OneWaySwitchField, SwitchField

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
    """Setup binary_sensor entities."""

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
    logger.info("Creating binary_sensors for device with address %s", config.address)
    device_info = dev_info(entry)

    # Add sensors
    bluetti_device = build_bluetti_device(config.dev_type, config.name)

    sensors_to_add = []
    bool_fields = bluetti_device.get_bool_fields()

    if config.use_encryption:
        # Every switch also gets a read-only mirror here, but a one-way switch
        # has nothing to mirror: it parses as off whatever the register holds,
        # so the mirror would be a permanently-off twin of the Shutdown button
        # that claims the same unique_id and gets dropped by the registry.
        bool_fields = bool_fields + [
            field
            for field in bluetti_device.get_switch_fields()
            if not isinstance(field, OneWaySwitchField)
        ]

    for field in bool_fields:
        # On encrypted stations every switch also gets a read-only binary
        # sensor next to the real switch entity, so those mirrors are filed
        # under Diagnostic instead of cluttering the main list.
        if config.use_encryption and isinstance(field, SwitchField):
            category = EntityCategory.DIAGNOSTIC
        else:
            category = get_category(FieldName(field.name))

        sensors_to_add.append(
            BluettiBinarySensor(
                coordinator,
                device_info,
                field.address,
                field.name,
                category=category,
                logger=logger,
            )
        )

    async_add_entities(sensors_to_add)


class BluettiBinarySensor(CoordinatorEntity, BinarySensorEntity):
    """Bluetti universal binary sensor."""

    def __init__(
        self,
        coordinator: PollingCoordinator,
        device_info: DeviceInfo,
        address: int,
        response_key: str,
        category: EntityCategory | None = None,
        logger: logging.Logger = logging.getLogger(),
    ):
        """Init binary entity."""
        super().__init__(coordinator)
        self.coordinator = coordinator
        self._logger = logger

        e_name = f"{device_name(device_info)} {response_key}"
        # Field register address; never read, since nothing here logs it. The
        # writable platforms' `address` is a different thing: the MAC.
        self._address = address
        self._response_key = response_key
        self._unavailable_counter = 0

        self._attr_has_entity_name = True
        self._attr_device_info = device_info
        self._attr_translation_key = response_key
        self._attr_available = False
        self._attr_entity_category = category
        self._attr_unique_id = get_unique_id(e_name)

    @property
    def available(self) -> bool:
        """Return if entity is available."""
        return debounced_available(self.coordinator, self._attr_available)

    def _set_available(self):
        """Set binary sensor as available."""
        self._attr_available = True
        self._unavailable_counter = 0
        self._attr_extra_state_attributes = {}
        self.async_write_ha_state()

    def _set_unavailable(self, cause: str = "Unknown"):
        """Set binary sensor as unavailable."""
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

        # A failed cycle reaches the entities through the coordinator's own
        # notification, and coordinator.data is still the last good dict rather
        # than None because Home Assistant leaves it alone when the refresh
        # raises. Treating that as fresh data would publish the stale readings
        # as available and clear the debounce.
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
                "Invalid data from coordinator (binary_sensor.%s)",
                unique_id_logable(self._attr_unique_id),
            )
            self._set_unavailable("Invalid data")
            return

        self._logger.debug(
            "Updating state of %s", unique_id_logable(self._attr_unique_id)
        )
        response_data = self.coordinator.data.get(self._response_key)
        if response_data is None:
            self._set_unavailable("No data")
            return

        if not isinstance(response_data, bool):
            self._logger.warning(
                "Invalid response data type from coordinator (binary_sensor.%s): %s has type %s",
                unique_id_logable(self._attr_unique_id),
                response_data,
                type(response_data),
            )
            self._set_unavailable("Invalid data type")
            return

        self._set_available()
        self._attr_is_on = response_data is True
        self.async_write_ha_state()
