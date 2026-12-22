# USA-Roadtrip Winter 2026/27

Eine App zum Anschauen auf dem Handy: alle Optionen, Stellplätze, Joker und Ideen für die Tour von Las Vegas nach San Francisco (16.12.2026 bis 4.1.2027). Dazu gibt es eine Offline-Datei für die Gegenden ohne Netz.

## Was drin ist

- **Heute**: oben die offenen Buchungen, dann der Tag ab heute. Die Routenvariante (Silvester Big Sur oder Silvester Monterey) erscheint nur an Tagen, an denen sie sich unterscheidet. Ihr seht den Tagesvorschlag, Fahrzeit, Sonnenzeiten, Ideen und die Stellplätze für die Nacht.
- **Karte**: alle Orte als Pins, eingefärbt nach Abschnitt. Ein Tipp auf einen Pin zeigt eine Kurzinfo, darunter steht die ganze Beschreibung mit Website, Google Maps und Buchungslink.
- **Tage**: alle Tage zum Aufklappen.
- **Stellplätze**: Optionen je Nacht, mit Filter nach Art und danach, ob ein C25 passt. Bei Plätzen auf recreation.gov und ReserveCalifornia steht, wie viele Plätze beim letzten Abruf frei waren und wann das war.
- **Costco**: 82 Filialen entlang der Route als eigene Pins (Filter „Costco“ auf der Karte, Schalter „nur mit Tankstelle“), Öffnungszeiten, Feiertage, Tankstelle. Auf „Heute“ steht, welche Filialen an der Etappe liegen. Unter Infos steht, wie ihr die Mitgliedschaft günstig abschließt.
- **Ideen**: Joker (Tauschgeschäfte über mehrere Tage) und alle Aktivitäten nach Region.
- **Buchen**: was zuerst reserviert werden muss, und die Checkliste.
- **Infos**: aktuelle Lage (Shutdown, Wasser am Grand Canyon, Highway 1), Vermietung, Winter und Wohnmobil, Warnungen.

Ein (S) heißt: Das war bei der Recherche unklar oder ändert sich oft. Vorher auf der offiziellen Seite nachsehen.

## Offline-Datei

`dist/roadtrip-offline.html` ist eine einzelne Datei ohne JavaScript. Am iPhone in der Dateien-App speichern und öffnen, auf Android im Browser. Karte, Tage, Stellplätze und Infos gehen ohne Netz, die Links nach draußen nicht.

## Lokal starten

```bash
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/streamlit run streamlit_app.py
```

## Daten ändern

Die App liest nur `data/*.yaml`.

| Datei | Inhalt | wird erzeugt von |
|---|---|---|
| `data/frame.yaml` | feste Termine, Tage, Abschnitte, Regionen | von Hand |
| `data/variants.yaml` | Routenvarianten, Tagestexte, Joker, Buchungsliste | von Hand |
| `data/aliases.yaml`, `data/overrides.yaml` | doppelte Orte zusammenlegen, einzelne Felder korrigieren | von Hand |
| `research/*.yaml` | Recherche je Region (Orte, Nächte, Ideen) | von Hand |
| `research/costco.yaml` | Costco-Filialen entlang der Route (Daten von costco.com, Stand 16.12.2026) | per Skript aus dem costco.com-Filialverzeichnis, dann von Hand |
| `data/places.yaml`, `plan.yaml`, `general.yaml`, `astro.yaml` | zusammengeführt | `tools/merge.py` |
| `data/availability.yaml` | freie Plätze | `tools/availability.py` |
| `data/routes.yaml` | Fahrstrecken | `tools/routes.py` |
| `data/inventory.yaml` | alle Aktivitäten aus dem alten Plan, damit nichts verloren geht | von Hand |

Nach einer Änderung:

```bash
.venv/bin/python tools/merge.py          # research -> data
.venv/bin/python tools/validate.py       # muss mit 0 Fehlern enden
.venv/bin/python tools/routes.py         # nur wenn sich Routen geändert haben
.venv/bin/python tools/availability.py   # Verfügbarkeit neu abfragen (dauert ein paar Minuten)
.venv/bin/python tools/build_offline.py  # Offline-Datei neu bauen
```

Danach committen und pushen, Streamlit Cloud zieht die Änderung von selbst.

## Was angenommen ist (Stand 22.12.2026)

- Vermieter: Cruise America über bestCAMPER. Übernahme war Fr 18.12. in Henderson, Rückgabe Sa 2.1.2027 bei Cruise America San Francisco, das ist die Station in Newark, CA (samstags 9 bis 16 Uhr).
- Fahrzeiten kommen aus einem Routenrechner für Autos, für das Wohnmobil sind 20 % aufgeschlagen. Pausen, Tanken und Einkauf kommen dazu.
- Ein Teil der Koordinaten ist geschätzt und mit OpenStreetMap abgeglichen. Für die Navigation nehmt den Google-Maps-Link, der sucht nach Name und Ort.
- Verfügbarkeiten sind ein Schnappschuss. Gebucht sind nur Wohnmobil, Hotel in Las Vegas, Watchman (Zion) und Grand Canyon Camper Village (21.–25.12.). Was gebucht ist, trägt in der App das Abzeichen „gebucht“.

## Vergangene Tage und Status

- Die App zeigt nur Tage ab heute. Was an den vergangenen Tagen war, steht im eingeklappten „Rückblick“ auf der Seite Tage (Feld `recap` in `data/frame.yaml`). Zum Testen eines anderen Tages `?heute=2026-12-27` an die Adresse hängen, für die Offline-Datei `ROADTRIP_HEUTE=2026-12-27`.
- Orte können ein Feld `status` haben: `gebucht`, `vorbereitet` (gewählt, nicht gebucht), `gestrichen` oder `geschlossen`, dazu `status_note`. Gestrichene und geschlossene Orte tauchen in Tagesoptionen, Nächten und Karte nicht mehr auf.
- In `data/variants.yaml` hat jeder Eintrag der Buchungsliste `status: offen | erledigt | gestrichen` und einen Kurztext `short` für die Karte „Offen“ auf der Seite Heute. Joker mit `status: verworfen` oder lauter vergangenen Tagen stehen eingeklappt unter „Verworfen oder vorbei“.
- Keine Buchungsnummern, Platznummern oder Namen in die Daten schreiben: Die App kann öffentlich geschaltet sein.
