"""Data update coordinator for RMM."""
from __future__ import annotations

import logging
from datetime import timedelta

import aiohttp

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)


class RMMCoordinator(DataUpdateCoordinator):
    """Fetches client data from the RMM server."""

    def __init__(
        self,
        hass: HomeAssistant,
        server_url: str,
        api_key: str,
        poll_interval: int,
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(seconds=poll_interval),
        )
        self.server_url = server_url.rstrip("/")
        self.api_key = api_key
        self._session = aiohttp.ClientSession()

    async def _async_update_data(self) -> dict:
        """Fetch clients from GET /clients and index by client_id."""
        url = f"{self.server_url}/clients"
        try:
            async with self._session.get(
                url,
                headers={"X-API-Key": self.api_key},
                timeout=aiohttp.ClientTimeout(total=10),
            ) as resp:
                if resp.status != 200:
                    raise UpdateFailed(f"Server returned {resp.status}")
                clients = await resp.json()
                return {c["client_id"]: c for c in clients}
        except aiohttp.ClientError as err:
            raise UpdateFailed(f"Connection error: {err}") from err

    async def async_send_task(self, client_id: str, command: str) -> None:
        """Send an exec task to a specific client."""
        url = f"{self.server_url}/clients/{client_id}/task"
        payload = {
            "type": "exec",
            "payload": {"command": command},
        }
        try:
            async with self._session.post(
                url,
                headers={"X-API-Key": self.api_key},
                json=payload,
                timeout=aiohttp.ClientTimeout(total=10),
            ) as resp:
                if resp.status not in (200, 202):
                    _LOGGER.error(
                        "Failed to send task to %s: server returned %s",
                        client_id,
                        resp.status,
                    )
        except aiohttp.ClientError as err:
            _LOGGER.error("Failed to send task to %s: %s", client_id, err)

    async def async_close(self) -> None:
        """Close the aiohttp session."""
        await self._session.close()
