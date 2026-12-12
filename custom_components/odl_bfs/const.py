"""Konstanten für die ODL-Integration (Bundesamt für Strahlenschutz)."""

from datetime import timedelta

DOMAIN = "odl_bfs"

API_URL = "https://www.imis.bfs.de/ogc/opendata/ows"
LAYER = "opendata:odlinfo_odl_1h_latest"

CONF_KENN = "kenn"
CONF_STATION_NAME = "station_name"
CONF_PLZ = "plz"

# Die Daten sind Stundenwerte – 15 Minuten reicht völlig.
UPDATE_INTERVAL = timedelta(minutes=15)

ATTRIBUTION = (
    "Datenquelle: Bundesamt für Strahlenschutz (BfS), "
    "Datenlizenz Deutschland – Namensnennung – Version 2.0 (dl-de/by-2-0)"
)
UNIT_DOSE_RATE = "μSv/h"  # griechisches mu, wie in HA üblich
