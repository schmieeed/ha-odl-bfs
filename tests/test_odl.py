"""Tests mit simulierten BfS-Antworten."""

import pytest
from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import entity_registry as er

import json
from pathlib import Path

from custom_components.odl_bfs.const import API_URL, DOMAIN

MANIFEST_VERSION = json.loads(
    (Path(__file__).parents[1] / "custom_components/odl_bfs/manifest.json").read_text()
)["version"]


def feat(kenn, name, plz, lon, lat, value=0.082):
    return {
        "type": "Feature",
        "geometry": {"type": "Point", "coordinates": [lon, lat]},
        "properties": {
            "id": f"DEZ{kenn}", "kenn": kenn, "plz": plz, "name": name,
            "site_status": 1, "site_status_text": "in Betrieb", "kid": 6, "height_above_sea": 300,
            "start_measure": "2026-12-11T10:00:00Z", "end_measure": "2026-12-11T11:00:00Z",
            "value": value, "value_cosmic": 0.04, "value_terrestrial": value - 0.04,
            "unit": "µSv/h", "validated": 1, "nuclide": "Gamma-ODL-Brutto", "duration": "1h",
        },
    }


ALL = {"type": "FeatureCollection", "features": [
    feat("011010001", "Flensburg", "24939", 9.43, 54.78),
    feat("020000016", "Urban Hamburg 4", "0    ", 10.0, 53.55),
    feat("066110001", "Kassel", "34117", 9.50, 51.31),
    feat("091620000", "München", "80331", 11.57, 48.14),
]}


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    yield


async def test_flow_and_sensors(hass: HomeAssistant, aioclient_mock) -> None:
    hass.config.latitude, hass.config.longitude = 51.30, 9.45  # nahe Kassel
    aioclient_mock.get(API_URL, json=ALL)

    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    sel = result["data_schema"].schema["kenn"].config
    labels = [o["label"] for o in sel["options"]]
    assert labels[0].startswith("Kassel (34117)")

    # Unbekannte Eingabe -> Fehler
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"kenn": "Atlantis"})
    assert result["errors"] == {"kenn": "unknown_station"}

    # Eingetippter Name wird aufgelöst
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"kenn": "kassel"})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "ODL Kassel"
    await hass.async_block_till_done()

    state = hass.states.get("sensor.odl_kassel_ortsdosisleistung") or hass.states.get(
        "sensor.odl_kassel_dose_rate"
    )
    assert state is not None and float(state.state) == pytest.approx(0.082)
    assert state.attributes["unit_of_measurement"] == "μSv/h"
    assert state.attributes["kenn"] == "066110001"

    ts = [s for s in hass.states.async_all() if s.entity_id.endswith(("last_measurement", "letzte_messung"))][0]
    assert ts.state == "2026-12-11T11:00:00+00:00"

    status = hass.states.get("sensor.odl_kassel_status")
    assert status.state == "in Betrieb"
    assert status.attributes["icon"] == "mdi:check-circle"
    assert er.async_get(hass).async_get("sensor.odl_kassel_status").entity_category is None

    # Statuswechsel -> Symbol wechselt
    coord = hass.config_entries.async_entries(DOMAIN)[0].runtime_data
    coord.async_set_updated_data({**coord.data, "site_status_text": "defekt"})
    await hass.async_block_till_done()
    assert hass.states.get("sensor.odl_kassel_status").attributes["icon"] == "mdi:alert-circle"
    coord.async_set_updated_data({**coord.data, "site_status_text": "Testbetrieb"})
    await hass.async_block_till_done()
    assert hass.states.get("sensor.odl_kassel_status").attributes["icon"] == "mdi:progress-wrench"

    from homeassistant.helpers import device_registry as dr
    dev = dr.async_get(hass).async_get_device(identifiers={(DOMAIN, "066110001")})
    assert dev.model == "34117 Kassel"
    assert dev.sw_version == MANIFEST_VERSION
    assert dev.serial_number == "066110001 · 300 m ü. NN"
    assert "Urban Hamburg 4 – " in " ".join(labels)  # PLZ-Platzhalter entfernt

    reg = er.async_get(hass)
    cosmic = [e for e in reg.entities.values() if e.unique_id == "066110001_dose_rate_cosmic"][0]
    assert cosmic.disabled_by is not None

    # Zweites Mal dieselbe Station -> abort
    r2 = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    r2 = await hass.config_entries.flow.async_configure(r2["flow_id"], {"kenn": "066110001"})
    assert r2["reason"] == "already_configured"


async def test_cannot_connect(hass: HomeAssistant, aioclient_mock) -> None:
    aioclient_mock.get(API_URL, status=500)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["reason"] == "cannot_connect"
