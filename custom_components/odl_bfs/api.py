"""Kleiner Client für den WFS-Dienst des BfS."""

from __future__ import annotations

import asyncio
import logging
from typing import Any

import aiohttp

from .const import API_URL, LAYER

_LOGGER = logging.getLogger(__name__)

_BASE_PARAMS = {
    "service": "WFS",
    "version": "1.1.0",
    "request": "GetFeature",
    "typeName": LAYER,
    "outputFormat": "application/json",
}


def clean_plz(value: Any) -> str:
    """PLZ ohne Leerzeichen; Platzhalter wie '0    ' werden zu ''."""
    plz = str(value or "").strip()
    return "" if plz in ("", "0") else plz


class OdlError(Exception):
    """Allgemeiner Fehler beim Abruf."""


class OdlStationNotFound(OdlError):
    """Die Messstelle ist im Datensatz nicht (mehr) enthalten."""


class OdlApi:
    """Zugriff auf die ODL-Daten."""

    def __init__(self, session: aiohttp.ClientSession) -> None:
        self._session = session

    async def _features(self, extra: dict[str, str] | None = None) -> list[dict[str, Any]]:
        params = {**_BASE_PARAMS, **(extra or {})}
        try:
            async with asyncio.timeout(30):
                resp = await self._session.get(API_URL, params=params)
                resp.raise_for_status()
                data = await resp.json(content_type=None)
        except (aiohttp.ClientError, TimeoutError) as err:
            raise OdlError(f"Abruf fehlgeschlagen: {err}") from err
        except ValueError as err:  # kein JSON, z.B. WFS-Fehlermeldung als XML
            raise OdlError(f"Ungültige Antwort: {err}") from err

        if not isinstance(data, dict) or not isinstance(data.get("features"), list):
            raise OdlError("Antwort enthält keine 'features'")
        return data["features"]

    async def async_get_stations(self) -> list[dict[str, Any]]:
        """Alle Messstellen mit Name, PLZ und Koordinaten."""
        stations = []
        for feature in await self._features():
            props = feature.get("properties") or {}
            kenn = props.get("kenn")
            if not kenn:
                continue
            coords = (feature.get("geometry") or {}).get("coordinates") or [None, None]
            stations.append(
                {
                    "kenn": str(kenn),
                    "name": props.get("name") or str(kenn),
                    "plz": clean_plz(props.get("plz")),
                    "lon": coords[0],
                    "lat": coords[1],
                }
            )
        return stations

    async def async_get_station(self, kenn: str) -> dict[str, Any]:
        """Aktuelle Werte einer Messstelle."""
        safe = kenn.replace("'", "''")
        try:
            features = await self._features({"cql_filter": f"kenn='{safe}'"})
        except OdlError:
            # Falls der Server den Filter einmal nicht akzeptiert: alles laden.
            _LOGGER.debug("cql_filter fehlgeschlagen, lade kompletten Datensatz")
            features = await self._features()

        for feature in features:
            props = feature.get("properties") or {}
            if str(props.get("kenn")) == kenn:
                return {**props, "plz": clean_plz(props.get("plz"))}
        raise OdlStationNotFound(f"Messstelle {kenn} nicht gefunden")
