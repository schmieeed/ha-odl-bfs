"""Einrichtungsdialog mit Stationsauswahl."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
)
from homeassistant.util.location import distance

from .api import OdlApi, OdlError
from .const import CONF_KENN, CONF_PLZ, CONF_STATION_NAME, DOMAIN


class OdlConfigFlow(ConfigFlow, domain=DOMAIN):
    """Config Flow für ODL-Messstellen."""

    VERSION = 1

    def __init__(self) -> None:
        self._stations: list[dict[str, Any]] | None = None

    def _distance_km(self, station: dict[str, Any]) -> float | None:
        if station["lat"] is None or station["lon"] is None:
            return None
        meters = distance(
            self.hass.config.latitude,
            self.hass.config.longitude,
            station["lat"],
            station["lon"],
        )
        return None if meters is None else meters / 1000

    def _find(self, value: str) -> dict[str, Any] | None:
        """Kennung oder (frei eingetippten) Namen auflösen."""
        assert self._stations is not None
        value = value.strip()
        for station in self._stations:
            if station["kenn"] == value:
                return station
        lowered = value.casefold()
        for station in self._stations:
            if station["name"].casefold() == lowered or station["plz"] == value:
                return station
        return None

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}

        if self._stations is None:
            try:
                api = OdlApi(async_get_clientsession(self.hass))
                self._stations = await api.async_get_stations()
            except OdlError:
                return self.async_abort(reason="cannot_connect")
            if not self._stations:
                return self.async_abort(reason="no_stations")

            # Nächstgelegene Messstellen zuerst
            for station in self._stations:
                station["km"] = self._distance_km(station)
            self._stations.sort(
                key=lambda s: (s["km"] is None, s["km"] or 0, s["name"])
            )

        if user_input is not None:
            station = self._find(user_input[CONF_KENN])
            if station is None:
                errors[CONF_KENN] = "unknown_station"
            else:
                await self.async_set_unique_id(station["kenn"])
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=f"ODL {station['name']}",
                    data={
                        CONF_KENN: station["kenn"],
                        CONF_STATION_NAME: station["name"],
                        CONF_PLZ: station["plz"],
                    },
                )

        options = []
        for station in self._stations:
            label = f"{station['name']}"
            if station["plz"]:
                label += f" ({station['plz']})"
            if station["km"] is not None:
                label += f" – {station['km']:.0f} km"
            options.append(SelectOptionDict(value=station["kenn"], label=label))

        schema = vol.Schema(
            {
                vol.Required(CONF_KENN, default=self._stations[0]["kenn"]): SelectSelector(
                    SelectSelectorConfig(
                        options=options,
                        mode=SelectSelectorMode.DROPDOWN,
                        custom_value=True,  # macht die Liste durchsuchbar
                        sort=False,
                    )
                )
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)
