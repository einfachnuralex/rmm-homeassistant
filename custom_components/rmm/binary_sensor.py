"""Binary sensor for RMM client online status."""
from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import RMMCoordinator


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: RMMCoordinator = hass.data[DOMAIN][entry.entry_id]
    entities = [
        RMMOnlineSensor(coordinator, client_id)
        for client_id in coordinator.data
    ]
    async_add_entities(entities, update_before_add=True)


class RMMOnlineSensor(CoordinatorEntity, BinarySensorEntity):
    """Represents whether an RMM client is online."""

    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
    # Only write to the database when the state actually changes (on -> off or vice versa).
    # HA's default is already force_update=False, but we make it explicit here.
    _attr_force_update = False

    def __init__(self, coordinator: RMMCoordinator, client_id: str) -> None:
        super().__init__(coordinator)
        self._client_id = client_id
        self._attr_unique_id = f"rmm_{client_id}_online"
        self._attr_name = f"{client_id} Online"

    @property
    def device_info(self) -> DeviceInfo:
        client = self.coordinator.data.get(self._client_id, {})
        return DeviceInfo(
            identifiers={(DOMAIN, self._client_id)},
            name=client.get("hostname", self._client_id),
            model=f"{client.get('os', '')} / {client.get('arch', '')}",
            manufacturer="RMM",
        )

    @property
    def is_on(self) -> bool:
        client = self.coordinator.data.get(self._client_id, {})
        return client.get("online", False)
