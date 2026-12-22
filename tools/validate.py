"""Prüft data/*.yaml. Exit-Code 1 bei Fehlern.

Prüfungen:
  - jede Inventar-ID kommt in places/jokers/variants vor ("nichts weglassen")
  - Koordinaten liegen in der Bounding-Box der Region
  - jede Wohnmobil-Nacht hat mindestens 2 Stellplatz-Optionen (Varianten + Recherche), außer sie ist gebucht
  - Datumsregeln: vorgeschlagene Daten kollidieren nicht mit closed_weekdays/closed_dates
  - Referenzen in variants.yaml existieren
  - Stilregeln: keine Gedankenstriche als Satzzeichen, keine Werbewörter (Warnung)
Optional: --urls prüft alle URLs per HTTP (langsam).
"""
from __future__ import annotations

import datetime as dt
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"

# grobe Boxen (lat_min, lat_max, lon_min, lon_max)
BOX = {
    "lasvegas": (35.5, 36.6, -115.6, -114.6),
    "valleyoffire": (36.2, 36.9, -115.1, -114.0),
    "zion": (36.9, 37.8, -113.8, -112.5),
    "bryce": (37.3, 38.0, -112.7, -111.9),
    "kanab": (36.8, 37.9, -112.9, -110.7),
    "page": (36.5, 37.2, -112.0, -111.0),
    "monumentvalley": (36.6, 37.3, -110.6, -109.6),
    "grandcanyon": (35.1, 36.5, -112.6, -111.0),
    "mojave": (34.3, 35.6, -116.3, -112.6),
    "joshuatree": (33.6, 34.5, -117.2, -115.3),
    "deathvalley": (35.5, 37.0, -118.4, -115.2),
    "losangeles": (33.6, 34.5, -119.5, -117.6),
    "centralcoast": (34.2, 35.9, -121.4, -119.0),
    "bigsur": (35.7, 36.6, -122.0, -121.2),
    "monterey": (36.4, 37.0, -122.1, -121.5),
    "santacruz": (36.9, 37.6, -122.6, -121.8),
    "sanfrancisco": (37.3, 38.2, -122.8, -121.9),
}
WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
DASH = re.compile(r"\s[—–]\s|—")
HYPE = re.compile(r"\b(atemberaubend\w*|spektakulär\w*|beeindruckend\w*|einzigartig\w*|eingebettet|"
                  r"im Herzen von|ein Muss|Paradies|Juwel|magisch\w*|unvergesslich\w*|traumhaft\w*)\b", re.I)


def load(name):
    p = DATA / name
    if not p.exists():
        return {}
    with p.open(encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def texts(obj):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for k, v in obj.items():
            if k in ("url", "booking_url", "maps_url", "sources", "source", "id"):
                continue
            yield from texts(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from texts(v)


def main() -> int:
    check_urls = "--urls" in sys.argv
    errors, warns = [], []
    inv = load("inventory.yaml").get("items", [])
    places = load("places.yaml").get("places", [])
    plan = load("plan.yaml")
    variants = load("variants.yaml")
    frame = load("frame.yaml")
    general = load("general.yaml")
    pid = {p["id"]: p for p in places}

    # 1. Inventar
    covered = set()
    for p in places:
        covered |= set(p.get("inventory_ids") or [])
    for j in plan.get("jokers") or []:
        covered |= set(j.get("inventory_ids") or [])
    for c in general.get("checklist") or []:
        covered |= set(c.get("inventory_ids") or [])
    for s in general.get("info_sections") or []:
        covered |= set(s.get("inventory_ids") or [])
    for v in variants.get("variants") or []:
        covered |= set(v.get("inventory_ids") or [])
    for j in variants.get("jokers") or []:
        covered |= set(j.get("inventory_ids") or [])
    missing = [i for i in inv if i["id"] not in covered]
    for m in missing:
        errors.append(f"Inventar fehlt: {m['id']} ({m['title']})")
    unknown = covered - {i["id"] for i in inv}
    for u in sorted(unknown):
        warns.append(f"inventory_id ohne Inventar-Eintrag: {u}")

    # 2. Koordinaten
    for p in places:
        lat, lon = p.get("lat"), p.get("lon")
        if lat is None or lon is None:
            if p.get("kind") not in ("info",):
                errors.append(f"Koordinaten fehlen: {p['id']}")
            continue
        box = BOX.get(p.get("region"))
        if box and not (box[0] <= lat <= box[1] and box[2] <= lon <= box[3]):
            warns.append(f"Koordinate außerhalb Box {p['region']}: {p['id']} ({lat}, {lon})")
        if not (31 <= lat <= 39 and -124 <= lon <= -109):
            errors.append(f"Koordinate außerhalb Reisegebiet: {p['id']} ({lat}, {lon})")

    # 3. Nächte
    rv_nights = [d["date"] for d in frame.get("days", []) if d.get("rv")]
    if rv_nights and rv_nights[-1] == "2027-01-02":
        rv_nights = rv_nights[:-1]
    rv_nights = [d for d in rv_nights] + ["2027-01-01"]
    nights = plan.get("nights") or {}
    for date in sorted(set(rv_nights)):
        opts = set()
        for b in nights.get(date, []):
            opts |= set(b.get("options") or [])
        for v in variants.get("variants") or []:
            for day in v.get("days") or []:
                if day.get("date") == date:
                    opts |= set(day.get("night_options") or [])
        camps = [o for o in opts if pid.get(o, {}).get("kind") == "camp"]
        booked = any(pid.get(o, {}).get("status") == "gebucht" for o in camps)
        if len(camps) < 2 and not booked:
            errors.append(f"Nacht {date}: nur {len(camps)} Stellplatz-Optionen")

    # 4. Datumsregeln
    def closed_on(p, date):
        d = dt.date.fromisoformat(date)
        if WEEKDAYS[d.weekday()] in (p.get("closed_weekdays") or []):
            return f"{WEEKDAYS[d.weekday()]} zu"
        if date in [str(x) for x in (p.get("closed_dates") or [])]:
            return "an dem Datum zu"
        return None

    for p in places:
        for date in p.get("suggested_dates") or []:
            why = closed_on(p, str(date))
            if why:
                errors.append(f"Datumsregel: {p['id']} vorgeschlagen für {date}, aber {why}")
    for v in variants.get("variants") or []:
        for day in v.get("days") or []:
            for ref in (day.get("places") or []):
                if ref not in pid:
                    errors.append(f"Variante {v['id']} {day.get('date')}: unbekannter Ort {ref}")
                    continue
                why = closed_on(pid[ref], day["date"])
                if why:
                    errors.append(f"Variante {v['id']} {day['date']}: {ref} ist {why}")
            for ref in day.get("night_options") or []:
                if ref not in pid:
                    errors.append(f"Variante {v['id']} {day.get('date')}: unbekannter Stellplatz {ref}")
    for j in variants.get("jokers") or []:
        for ref in j.get("place_ids") or []:
            if ref not in pid:
                errors.append(f"Joker {j['id']}: unbekannter Ort {ref}")

    # 5. Stil
    for p in places:
        for t in texts({k: p.get(k) for k in ("summary", "details", "uncertain_note")}):
            if DASH.search(t):
                warns.append(f"Gedankenstrich in {p['id']}: …{DASH.search(t).group(0)}…")
            if HYPE.search(t):
                warns.append(f"Werbewort in {p['id']}: {HYPE.search(t).group(0)}")

    # 6. URLs
    if check_urls:
        import concurrent.futures as cf
        import requests
        urls = {}
        for p in places:
            for k in ("url", "booking_url"):
                if p.get(k):
                    urls.setdefault(p[k], p["id"])

        def head(u):
            try:
                r = requests.get(u, timeout=15, allow_redirects=True, stream=True,
                                 headers={"User-Agent": "Mozilla/5.0 (roadtrip-planner link check)"})
                return u, r.status_code
            except Exception as e:  # noqa: BLE001
                return u, str(type(e).__name__)
        with cf.ThreadPoolExecutor(12) as ex:
            for u, st in ex.map(head, urls):
                if st != 200 and st not in (401, 403, 405, 429):
                    warns.append(f"URL {st}: {u} ({urls[u]})")

    for w in warns:
        print("WARN ", w)
    for e in errors:
        print("FEHLER", e)
    print(f"\n{len(places)} Orte, {len(inv)} Inventar-IDs, {len(inv) - len(missing)} abgedeckt, "
          f"{len(errors)} Fehler, {len(warns)} Warnungen")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
