"""ODL-Strahlungswerte des Bundesamts für Strahlenschutz."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import OdlApi
from .coordinator import OdlCoordinator

PLATFORMS = [Platform.SENSOR]

type OdlConfigEntry = ConfigEntry[OdlCoordinator]


async def async_setup_entry(hass: HomeAssistant, entry: OdlConfigEntry) -> bool:
    """Messstelle einrichten."""
    coordinator = OdlCoordinator(hass, entry, OdlApi(async_get_clientsession(hass)))
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: OdlConfigEntry) -> bool:
    """Messstelle entfernen."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
