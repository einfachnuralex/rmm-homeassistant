"""Button entities for RMM custom commands."""
from __future__ import annotations

import logging

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import CONF_COMMAND_CMD, CONF_COMMAND_NAME, CONF_COMMANDS, DOMAIN
from .coordinator import RMMCoordinator

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: RMMCoordinator = hass.data[DOMAIN][entry.entry_id]
    commands: list[dict] = entry.data.get(CONF_COMMANDS, [])

    entities = [
        RMMCommandButton(coordinator, client_id, cmd)
        for client_id in coordinator.data
        for cmd in commands
    ]
    async_add_entities(entities, update_before_add=False)


class RMMCommandButton(ButtonEntity):
    """A button that sends a custom exec task to an RMM client."""

    def __init__(
        self,
        coordinator: RMMCoordinator,
        client_id: str,
        command: dict,
    ) -> None:
        self._coordinator = coordinator
        self._client_id = client_id
        self._command = command[CONF_COMMAND_CMD]
        cmd_name = command[CONF_COMMAND_NAME]
        self._attr_name = f"{client_id} – {cmd_name}"
        self._attr_unique_id = f"rmm_{client_id}_cmd_{cmd_name.lower().replace(' ', '_')}"

    @property
    def device_info(self) -> DeviceInfo:
        client = self._coordinator.data.get(self._client_id, {})
        return DeviceInfo(
            identifiers={(DOMAIN, self._client_id)},
            name=client.get("hostname", self._client_id),
            model=f"{client.get('os', '')} / {client.get('arch', '')}",
            manufacturer="RMM",
        )

    @property
    def available(self) -> bool:
        """Only available when the client is online."""
        client = self._coordinator.data.get(self._client_id, {})
        return client.get("online", False)

    async def async_press(self) -> None:
        """Send the command to the client when the button is pressed."""
        _LOGGER.info(
            "Sending command to %s: %s", self._client_id, self._command
        )
        await self._coordinator.async_send_task(self._client_id, self._command)
