"""Sensors for RMM client data."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import UnitOfTime, MATCH_ALL
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import RMMCoordinator


@dataclass(frozen=True)
class RMMSensorDescription(SensorEntityDescription):
    """Describes an RMM sensor."""
    value_fn: Any = None
    # If True, the entity will not be recorded in the HA database
    exclude_from_recorder: bool = False


def _parse_timestamp(value: str | None) -> datetime | None:
    """Parse Go's RFC3339Nano timestamp into a timezone-aware datetime."""
    if not value:
        return None
    try:
        # Python < 3.11 does not support nanoseconds in fromisoformat,
        # so we truncate to microseconds (6 decimal places).
        # e.g. "2026-02-23T13:41:41.607618268+01:00" -> "2026-02-23T13:41:41.607618+01:00"
        if "." in value:
            base, rest = value.split(".", 1)
            tz_idx = max(rest.find("+"), rest.find("-"), rest.find("Z"))
            frac = rest[:tz_idx][:6]
            tz = rest[tz_idx:]
            value = f"{base}.{frac}{tz}"
        dt = datetime.fromisoformat(value)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except (ValueError, AttributeError):
        return None


def _format_uptime(seconds: float) -> str:
    """Format uptime seconds into a human-readable string."""
    total = int(seconds)
    days, remainder = divmod(total, 86400)
    hours, remainder = divmod(remainder, 3600)
    minutes, _ = divmod(remainder, 60)

    if days > 0:
        return f"{days}d {hours}h {minutes}m"
    if hours > 0:
        return f"{hours}h {minutes}m"
    return f"{minutes}m"


SENSOR_DESCRIPTIONS: tuple[RMMSensorDescription, ...] = (
    RMMSensorDescription(
        key="uptime",
        name="Uptime",
        value_fn=lambda c: _format_uptime(c.get("uptime_seconds", 0)),
        exclude_from_recorder=True,
        force_update=False,
    ),
    RMMSensorDescription(
        key="load5",
        name="Load (5 min)",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda c: c.get("load5", 0),

    ),
    RMMSensorDescription(
        key="os",
        name="OS",
        value_fn=lambda c: c.get("os", ""),
    ),
    RMMSensorDescription(
        key="arch",
        name="Architecture",
        value_fn=lambda c: c.get("arch", ""),
    ),
    RMMSensorDescription(
        key="last_contact",
        name="Last Contact",
        device_class=SensorDeviceClass.TIMESTAMP,
        value_fn=lambda c: _parse_timestamp(c.get("last_contact")),
        exclude_from_recorder=True,
        force_update=False,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: RMMCoordinator = hass.data[DOMAIN][entry.entry_id]
    entities = [
        RMMSensor(coordinator, client_id, description)
        for client_id in coordinator.data
        for description in SENSOR_DESCRIPTIONS
    ]
    async_add_entities(entities, update_before_add=True)


class RMMSensor(CoordinatorEntity, SensorEntity):
    """A sensor representing one field of an RMM client."""

    entity_description: RMMSensorDescription

    def __init__(
        self,
        coordinator: RMMCoordinator,
        client_id: str,
        description: RMMSensorDescription,
    ) -> None:
        super().__init__(coordinator)
        self._client_id = client_id
        self.entity_description = description
        self._attr_unique_id = f"rmm_{client_id}_{description.key}"
        self._attr_name = f"{client_id} {description.name}"

        if description.exclude_from_recorder:
            # Instruct the recorder to ignore this entity entirely.
            # This is the official HA API for opting out of recording.
            self._attr_state_class = None
            self._unrecorded_attributes = frozenset({MATCH_ALL})

    @property
    def should_poll(self) -> bool:
        return False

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
    def native_value(self) -> Any:
        client = self.coordinator.data.get(self._client_id)
        if client is None:
            return None
        return self.entity_description.value_fn(client)
