"""Coordinator: holt die Werte einer Messstelle periodisch ab."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import OdlApi, OdlError
from .const import CONF_KENN, DOMAIN, UPDATE_INTERVAL

_LOGGER = logging.getLogger(__name__)


class OdlCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Aktualisiert die Daten einer ODL-Messstelle."""

    config_entry: ConfigEntry

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, api: OdlApi) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN}_{entry.data[CONF_KENN]}",
            update_interval=UPDATE_INTERVAL,
        )
        self.api = api
        self.kenn: str = entry.data[CONF_KENN]

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            return await self.api.async_get_station(self.kenn)
        except OdlError as err:
            raise UpdateFailed(str(err)) from err
