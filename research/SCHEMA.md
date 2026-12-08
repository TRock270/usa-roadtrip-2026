# Research-Ausgabeformat (für alle Regionen-Agents)

Jeder Agent schreibt genau EINE Datei `research/<region>.yaml` (UTF-8, gültiges YAML, mit `python3 -c "import yaml;yaml.safe_load(open(...))"` prüfen).
Heute ist der 7.12.2026. Reisedaten: siehe `research/TRIP.md`.

```yaml
region: zion                      # Regionen-Schlüssel (siehe TRIP.md)
checked_at: "2026-12-07"
places:
  - id: zion-watchman-cg          # kebab-case, beginnt mit Regionskürzel, eindeutig
    name: "Watchman Campground"
    kind: camp                    # camp | activity | viewpoint | supply | dump | propane | fuel | rental | hotel-area | transport | food | tour | info
    camp_type: nps                # nur bei camp: nps | state | county | city | blm | usfs | private | casino | walmart | dispersed
    town: "Springdale, UT"
    lat: 37.1987                  # Dezimalgrad, 4–5 Nachkommastellen, NICHT aus dem Gedächtnis: aus offizieller Seite, OSM/Nominatim oder Wikipedia übernehmen
    lon: -112.9868
    coord_source: "nominatim"     # nominatim | official | wikipedia | osm | estimate
    summary: "Ein bis zwei Sätze, was das ist und warum es sich lohnt."
    details: "Mehr Text: Tipps, Ablauf, Parken mit dem Wohnmobil, Zeiten. 2–6 Sätze."
    url: "https://www.nps.gov/..."      # offizielle Seite
    booking_url: "https://www.recreation.gov/camping/campgrounds/232445"
    booking: recreation.gov       # recreation.gov | reservecalifornia | reservenevada | utahstateparks | website | phone | fcfs | tour | none
    recgov_id: 232445             # nur recreation.gov-Campingplätze (Zahl aus der URL)
    rc_place_id: null             # ReserveCalifornia PlaceId, falls bekannt
    rv_max_ft: 40                 # maximale Fahrzeuglänge in ft, wenn bekannt, sonst null
    rv_fit: ok                    # Unser Fahrzeug: Class C, ca. 25–26 ft. ok | knapp (Grenze 25–27 ft) | nein | unklar
    hookups: "Strom (30/50 A) in Loop A/B"   # oder "keine"
    water: true                   # Trinkwasser verfügbar (true/false/null)
    dump: true                    # Entsorgungsstation (true/false/null)
    showers: false
    price: "ca. 30–40 USD/Nacht"
    phone: "+1 435-772-3256"
    season: "ganzjährig"           # Öffnung im Dezember/Januar
    closed_weekdays: []            # z. B. ["Mon"] (Mon Tue Wed Thu Fri Sat Sun)
    closed_dates: ["2026-12-25"]   # ISO-Daten
    duration: "5–6 h"              # bei Aktivitäten
    distance_km: 8.7
    elevation_m: 450
    cost: "79 USD p. P."           # bei Touren/Eintritt; ausdrücklich p. P. oder pro Fahrzeug
    booking_needed: true
    best_time: "früher Morgen"
    suggested_dates: ["2026-12-19"]
    tags: [wanderung, slot]        # frei aus: wanderung, slot, aussicht, sonnenaufgang, sonnenuntergang, tiere, sterne, regen, pausentag, joker, stadt, essen, kultur, strand, redwoods, tour, rv-tipp, versorgung, kostenlos
    uncertain: false               # true = (S): Status unklar/ändert sich, vor Ort prüfen
    uncertain_note: ""
    sources: ["https://...", "https://..."]
    inventory_ids: [zion-watchman]  # IDs aus data/inventory.yaml, die dieser Ort abdeckt
nights:                            # Stellplatz-Optionen je Nacht in deiner Region (mehrere!)
  - date: "2026-12-18"
    options: [zion-watchman-cg, zion-south-cg, zion-springdale-private, zion-blm-dispersed]
    note: "Watchman zuerst versuchen, ..."
day_ideas:                         # Programm-Optionen je Datum (Menü, kein fester Plan)
  - date: "2026-12-19"
    title: "Zion: The Narrows"
    options:
      - label: "A: Narrows bis Wall Street"
        text: "..."
        place_ids: [zion-narrows]
      - label: "B: Bei Sperrung"
        text: "..."
        place_ids: [zion-scout-lookout, zion-emerald-pools]
jokers:                            # Tauschgeschäfte über mehrere Tage
  - id: joker-bryce
    title: "Joker Bryce Canyon"
    swap: "Zweiter Zion-Tag + Peek-a-boo-Tour gegen Bryce"
    text: "..."
    steps: [{date: "2026-12-20", text: "..."}, {date: "2026-12-21", text: "..."}]
    place_ids: [bryce-north-cg, bryce-sunset-point]
    inventory_ids: [joker-bryce]
drives:                            # Strecken der Region
  - from: "Springdale"
    to: "Kanab"
    route: "SR-9, SR-59, AZ-389"
    hours_rv: "1,5–2 h"
    km: 135
    note: ""
warnings:                          # aktuelle Sperrungen/Änderungen Stand Dez. 2026 mit Quelle
  - text: "..."
    source: "https://..."
    date_checked: "2026-12-07"
```

Pflicht:
- Jede Inventar-ID deiner Region (siehe `data/inventory.yaml`, Feld region) MUSS in mindestens einem `inventory_ids` vorkommen (bei places oder jokers). Nichts weglassen, auch wenn es nicht mehr in den Zeitplan passt: dann als Option/Joker.
- Pro Nacht mindestens 3 Stellplatz-Optionen, gemischt: offizieller Campingplatz, privater RV-Park, und wo legal eine günstige/kostenlose Option (BLM, Forest Service, Casino). Walmart nur, wenn die Filiale/Gemeinde Übernachten erlaubt, sonst weglassen.
- Bei Campingplätzen: Länge, Anschlüsse, Wasser, Dump, Preis, Wintersaison, Buchungsweg. Für recreation.gov-Plätze IMMER die recgov_id.
- Koordinaten aus einer echten Quelle. Nominatim darfst du nutzen: `https://nominatim.openstreetmap.org/search?q=<name>&format=json&limit=1` mit User-Agent "roadtrip-planner/1.0", höchstens 1 Anfrage pro Sekunde, nur Ortsnamen schicken.
- Nur echte URLs, die du gesehen hast. Keine Tracking-Parameter. Keine erfundenen Preise, Telefonnummern oder IDs: wenn unbekannt, null.
- Status Dezember 2026 aktiv prüfen (Websuche, offizielle Seiten): Sperrungen, Wintersaison, Brände, Bauarbeiten.
- Texte auf Deutsch, siehe `research/WRITING.md`.
- Gib als Antwort an mich nur eine kurze Zusammenfassung (max. 20 Zeilen): Dateipfad, Anzahl Orte, wichtigste neue Erkenntnisse/Warnungen, offene Punkte. Nicht den Dateiinhalt.
