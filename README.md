# ODL Strahlung (BfS) für Home Assistant

[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz/docs/faq/custom_repositories)
[![Validate](https://github.com/schmieeed/ha-odl-bfs/actions/workflows/validate.yml/badge.svg)](https://github.com/schmieeed/ha-odl-bfs/actions/workflows/validate.yml)
[![Tests](https://github.com/schmieeed/ha-odl-bfs/actions/workflows/tests.yml/badge.svg)](https://github.com/schmieeed/ha-odl-bfs/actions/workflows/tests.yml)

Liest die **Ortsdosisleistung (ODL)** – die Gamma-Strahlung in der Umgebung – einer
Messstelle des ODL-Messnetzes des Bundesamts für Strahlenschutz aus. Das Messnetz umfasst
rund 1.700 Sonden in ganz Deutschland.

Die Messstelle wählst du bequem bei der Einrichtung aus einer Liste, die nach Entfernung
zu deinem Zuhause sortiert ist.

> **Hinweis:** Dies ist ein privates Projekt und **keine offizielle Integration des
> Bundesamts für Strahlenschutz**. Sie ist nicht als Warnsystem gedacht. Verbindliche
> Informationen und Warnungen gibt es bei [odlinfo.bfs.de](https://odlinfo.bfs.de/) und
> über die offiziellen Warn-Apps (z. B. NINA).

## Funktionen

- Auswahl der Messstelle per Dropdown, sortiert nach Entfernung, durchsuchbar nach Ort und PLZ
- Beliebig viele Messstellen, jede als eigenes Gerät
- Ortsdosisleistung in μSv/h mit Langzeitstatistik
- Betriebsstatus der Messstelle mit passendem Symbol
- Ort, PLZ, Höhe und Version in den Dienst-Informationen
- Kein API-Schlüssel nötig

<a href="https://www.buymeacoffee.com/schmieeed3" target="_blank"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me a Coffee" style="height: 60px !important;width: 217px !important;" ></a>

## Installation

### Über HACS (empfohlen)

[![In HACS öffnen](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=schmieeed&repository=ha-odl-bfs&category=integration)

Ein Klick auf den Button öffnet das Repository direkt in deinem HACS. Danach
„Herunterladen“ wählen und Home Assistant neu starten.

Oder von Hand:

1. HACS öffnen → Menü oben rechts → **Benutzerdefinierte Repositories**
2. URL `https://github.com/schmieeed/ha-odl-bfs` eintragen, Typ **Integration**
3. „ODL Strahlung (BfS)“ suchen und herunterladen
4. Home Assistant neu starten

### Manuell

Den Ordner `custom_components/odl_bfs` nach `/config/custom_components/odl_bfs` kopieren
und Home Assistant neu starten.

## Einrichtung

[![Integration hinzufügen](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=odl_bfs)

Oder: *Einstellungen → Geräte & Dienste → Integration hinzufügen → „ODL Strahlung (BfS)“*

Messstelle aus der Liste wählen oder Ort bzw. PLZ eintippen.

## Entitäten

| Entität | Beschreibung |
|---|---|
| Ortsdosisleistung | Gesamtwert in μSv/h (Stundenmittel), mit Langzeitstatistik |
| Ortsdosisleistung terrestrisch | Anteil aus dem Boden (standardmäßig deaktiviert) |
| Ortsdosisleistung kosmisch | Anteil aus der Höhenstrahlung (standardmäßig deaktiviert) |
| Status | Betriebsstatus der Messstelle, Symbol wechselt je nach Zustand |
| Letzte Messung | Ende des letzten Messintervalls (Diagnose) |

Die Daten werden alle 15 Minuten abgefragt; das BfS veröffentlicht Stundenmittelwerte.

## Beispiel-Dashboard-Karte

Entitäts-IDs ggf. an deine Messstelle anpassen.

```yaml
type: vertical-stack
cards:
  - type: heading
    heading: Strahlung Harburg
    icon: mdi:radioactive
  - type: grid
    columns: 2
    square: false
    cards:
      - type: tile
        entity: sensor.odl_harburg_ortsdosisleistung
        name: Ortsdosisleistung
        color: amber
      - type: conditional
        conditions:
          - condition: state
            entity: sensor.odl_harburg_status
            state: in Betrieb
        card:
          type: tile
          entity: sensor.odl_harburg_status
          name: Status
          color: green
      - type: conditional
        conditions:
          - condition: state
            entity: sensor.odl_harburg_status
            state_not: in Betrieb
        card:
          type: tile
          entity: sensor.odl_harburg_status
          name: Status
          color: red
  - type: statistics-graph
    title: Verlauf (7 Tage)
    entities:
      - sensor.odl_harburg_ortsdosisleistung
    days_to_show: 7
    period: hour
    stat_types: [mean, max]
    chart_type: line
```

## Logo

Das Logo (Strahlenwarnzeichen) wird ab **Home Assistant 2026.3** direkt aus dem Ordner
`brand/` der Integration angezeigt. Ältere Versionen zeigen einen Platzhalter.

## Datenquelle und Lizenz der Daten

Die Messdaten stammen vom **Bundesamt für Strahlenschutz (BfS)** und stehen unter der
**Datenlizenz Deutschland – Namensnennung – Version 2.0**
([dl-de/by-2-0](https://www.govdata.de/dl-de/by-2-0)).

- **Bereitsteller:** Bundesamt für Strahlenschutz (BfS), [odlinfo.bfs.de](https://odlinfo.bfs.de/)
- **Datensatz:** ODL-Stundenwerte, Layer `opendata:odlinfo_odl_1h_latest` des WFS-Dienstes
  `https://www.imis.bfs.de/ogc/opendata/ows`
- **Lizenz:** Datenlizenz Deutschland – Namensnennung – Version 2.0,
  <https://www.govdata.de/dl-de/by-2-0>

Die Integration übernimmt die Messwerte unverändert. Sie wählt lediglich die gewünschte
Messstelle aus und bereitet die Werte zur Anzeige in Home Assistant auf. Der Quellenvermerk
erscheint in Home Assistant als Attribution an jedem Sensor.

## Entwicklung

```bash
pip install -r requirements_test.txt
pytest
```

## Lizenz

Der Quellcode steht unter der [MIT-Lizenz](LICENSE). Die Messdaten des BfS stehen unter der
[Datenlizenz Deutschland – Namensnennung – Version 2.0](https://www.govdata.de/dl-de/by-2-0).
