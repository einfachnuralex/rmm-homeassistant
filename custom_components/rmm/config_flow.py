"""Config flow for RMM integration."""
from __future__ import annotations

import logging
from typing import Any

import aiohttp
import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, OptionsFlow
from homeassistant.core import callback
from homeassistant.data_entry_flow import FlowResult

from .const import (
    CONF_API_KEY,
    CONF_COMMAND_CMD,
    CONF_COMMAND_NAME,
    CONF_COMMANDS,
    CONF_POLL_INTERVAL,
    CONF_SERVER_URL,
    DEFAULT_POLL_INTERVAL,
    DOMAIN,
)

_LOGGER = logging.getLogger(__name__)


async def _validate_connection(server_url: str, api_key: str) -> str | None:
    """Try connecting to the RMM server. Returns an error key or None."""
    url = server_url.rstrip("/") + "/clients"
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(
                url,
                headers={"X-API-Key": api_key},
                timeout=aiohttp.ClientTimeout(total=10),
            ) as resp:
                if resp.status == 401:
                    return "invalid_api_key"
                if resp.status != 200:
                    return "cannot_connect"
    except aiohttp.ClientError:
        return "cannot_connect"
    return None


class RMMConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle the initial setup of the RMM integration."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        errors: dict[str, str] = {}

        if user_input is not None:
            error = await _validate_connection(
                user_input[CONF_SERVER_URL], user_input[CONF_API_KEY]
            )
            if error:
                errors["base"] = error
            else:
                return self.async_create_entry(
                    title=user_input[CONF_SERVER_URL],
                    data={
                        CONF_SERVER_URL: user_input[CONF_SERVER_URL],
                        CONF_API_KEY: user_input[CONF_API_KEY],
                        CONF_POLL_INTERVAL: user_input[CONF_POLL_INTERVAL],
                        CONF_COMMANDS: [],
                    },
                )

        schema = vol.Schema(
            {
                vol.Required(CONF_SERVER_URL, default="http://192.168.1.10:8080"): str,
                vol.Required(CONF_API_KEY): str,
                vol.Optional(CONF_POLL_INTERVAL, default=DEFAULT_POLL_INTERVAL): vol.All(
                    int, vol.Range(min=5, max=3600)
                ),
            }
        )

        return self.async_show_form(
            step_id="user", data_schema=schema, errors=errors
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> RMMOptionsFlow:
        return RMMOptionsFlow(config_entry)


class RMMOptionsFlow(OptionsFlow):
    """Handle options: manage custom commands and poll interval."""

    def __init__(self, config_entry: ConfigEntry) -> None:
        self._entry = config_entry
        self._commands: list[dict] = list(
            config_entry.data.get(CONF_COMMANDS, [])
        )
        self._pending_command: dict | None = None

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Main options menu."""
        if user_input is not None:
            action = user_input.get("action")
            if action == "add":
                return await self.async_step_add_command()
            if action and action.startswith("delete_"):
                idx = int(action.split("_")[1])
                self._commands.pop(idx)
                return await self._save()

        command_list = {
            f"delete_{i}": f"Delete: {c[CONF_COMMAND_NAME]}"
            for i, c in enumerate(self._commands)
        }

        schema = vol.Schema(
            {
                vol.Required("action", default="add"): vol.In(
                    {"add": "Add new command", **command_list}
                ),
                vol.Optional(
                    CONF_POLL_INTERVAL,
                    default=self._entry.data.get(CONF_POLL_INTERVAL, DEFAULT_POLL_INTERVAL),
                ): vol.All(int, vol.Range(min=5, max=3600)),
            }
        )

        return self.async_show_form(step_id="init", data_schema=schema)

    async def async_step_add_command(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Form to add a new custom command."""
        errors: dict[str, str] = {}

        if user_input is not None:
            name = user_input[CONF_COMMAND_NAME].strip()
            cmd = user_input[CONF_COMMAND_CMD].strip()
            if not name:
                errors[CONF_COMMAND_NAME] = "name_required"
            elif not cmd:
                errors[CONF_COMMAND_CMD] = "command_required"
            else:
                self._commands.append(
                    {CONF_COMMAND_NAME: name, CONF_COMMAND_CMD: cmd}
                )
                return await self._save()

        schema = vol.Schema(
            {
                vol.Required(CONF_COMMAND_NAME): str,
                vol.Required(CONF_COMMAND_CMD): str,
            }
        )

        return self.async_show_form(
            step_id="add_command", data_schema=schema, errors=errors
        )

    async def _save(self) -> FlowResult:
        """Persist updated data back to the config entry."""
        new_data = {
            **self._entry.data,
            CONF_COMMANDS: self._commands,
        }
        self.hass.config_entries.async_update_entry(self._entry, data=new_data)
        return self.async_create_entry(title="", data={})
