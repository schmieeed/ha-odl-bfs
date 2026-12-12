"""Sensoren für eine ODL-Messstelle."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.loader import async_get_integration
from homeassistant.util import dt as dt_util

from . import OdlConfigEntry
from .api import clean_plz
from .const import ATTRIBUTION, CONF_PLZ, CONF_STATION_NAME, DOMAIN, UNIT_DOSE_RATE
from .coordinator import OdlCoordinator


def _timestamp(value: Any) -> datetime | None:
    return dt_util.parse_datetime(value) if isinstance(value, str) else None


def _status_icon(text: Any) -> str:
    """Symbol passend zum Betriebsstatus der Messstelle."""
    status = str(text or "").casefold()
    if "test" in status:
        return "mdi:progress-wrench"
    if "defekt" in status or "stör" in status or "ausfall" in status:
        return "mdi:alert-circle"
    if "betrieb" in status:
        return "mdi:check-circle"
    return "mdi:help-circle"


@dataclass(frozen=True, kw_only=True)
class OdlSensorDescription(SensorEntityDescription):
    """Beschreibung eines ODL-Sensors."""

    value_fn: Callable[[dict[str, Any]], Any]
    icon_fn: Callable[[dict[str, Any]], str] | None = None
    attrs: tuple[str, ...] = ()


SENSORS: tuple[OdlSensorDescription, ...] = (
    OdlSensorDescription(
        key="dose_rate",
        translation_key="dose_rate",
        icon="mdi:radioactive",
        native_unit_of_measurement=UNIT_DOSE_RATE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=3,
        value_fn=lambda p: p.get("value"),
        attrs=("validated", "start_measure", "end_measure", "kenn", "plz", "height_above_sea"),
    ),
    OdlSensorDescription(
        key="dose_rate_terrestrial",
        translation_key="dose_rate_terrestrial",
        icon="mdi:earth",
        native_unit_of_measurement=UNIT_DOSE_RATE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=3,
        entity_registry_enabled_default=False,
        value_fn=lambda p: p.get("value_terrestrial"),
    ),
    OdlSensorDescription(
        key="dose_rate_cosmic",
        translation_key="dose_rate_cosmic",
        icon="mdi:weather-night",
        native_unit_of_measurement=UNIT_DOSE_RATE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=3,
        entity_registry_enabled_default=False,
        value_fn=lambda p: p.get("value_cosmic"),
    ),
    OdlSensorDescription(
        key="status",
        translation_key="status",
        value_fn=lambda p: p.get("site_status_text"),
        icon_fn=lambda p: _status_icon(p.get("site_status_text")),
        attrs=("site_status",),
    ),
    OdlSensorDescription(
        key="last_measurement",
        translation_key="last_measurement",
        device_class=SensorDeviceClass.TIMESTAMP,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda p: _timestamp(p.get("end_measure")),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: OdlConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Sensoren anlegen."""
    coordinator = entry.runtime_data
    integration = await async_get_integration(hass, DOMAIN)
    version = str(integration.version) if integration.version else None
    async_add_entities(
        OdlSensor(coordinator, entry, desc, version) for desc in SENSORS
    )


class OdlSensor(CoordinatorEntity[OdlCoordinator], SensorEntity):
    """Ein Messwert einer ODL-Messstelle."""

    _attr_has_entity_name = True
    _attr_attribution = ATTRIBUTION
    entity_description: OdlSensorDescription

    def __init__(
        self,
        coordinator: OdlCoordinator,
        entry: OdlConfigEntry,
        description: OdlSensorDescription,
        version: str | None = None,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        kenn = coordinator.kenn
        data = coordinator.data or {}
        name = data.get("name") or entry.data.get(CONF_STATION_NAME, kenn)
        plz = clean_plz(data.get("plz")) or entry.data.get(CONF_PLZ, "")
        height = data.get("height_above_sea")
        serial = kenn if height is None else f"{kenn} · {height} m ü. NN"
        self._attr_unique_id = f"{kenn}_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, kenn)},
            name=f"ODL {name}",
            manufacturer="Bundesamt für Strahlenschutz",
            # erscheint oben links in den Dienst-Informationen
            model=f"{plz} {name}".strip(),
            serial_number=serial,
            sw_version=version,  # Version der Integration aus manifest.json
            entry_type=DeviceEntryType.SERVICE,
            configuration_url="https://odlinfo.bfs.de/",
        )

    @property
    def native_value(self) -> Any:
        return self.entity_description.value_fn(self.coordinator.data)

    @property
    def icon(self) -> str | None:
        if self.entity_description.icon_fn is not None:
            return self.entity_description.icon_fn(self.coordinator.data)
        return super().icon

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        if not self.entity_description.attrs:
            return None
        data = self.coordinator.data
        return {key: data.get(key) for key in self.entity_description.attrs}
