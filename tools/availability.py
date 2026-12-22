"""Fragt echte Verfügbarkeit für Campingplätze ab und schreibt data/availability.yaml.

- recreation.gov: öffentliche JSON-Endpunkte (Monatsverfügbarkeit + Platzliste mit Max-Länge)
- ReserveCalifornia: öffentliche RDR-API (search/place mit MinVehicleLength)
Nichts wird geschätzt: Fehler => status "nicht geprüft". Gebucht wird nichts.

Aufruf: .venv/bin/python tools/availability.py [--min-length 26]
"""
from __future__ import annotations

import datetime as dt
import re
import sys
import time
from pathlib import Path
from zoneinfo import ZoneInfo

import requests
import yaml

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
UA = {"User-Agent": "Mozilla/5.0 (roadtrip-planner availability check)"}
RG = "https://www.recreation.gov/api"
RC = "https://california-rdr.prod.cali.rd12.recreation-management.tylerapp.com/rdr"
TRIP_NIGHTS = [(dt.date(2026, 12, 18) + dt.timedelta(days=i)).isoformat() for i in range(15)]  # 18.12.–1.1.
SKIP_TYPES = re.compile(r"TENT ONLY|WALK TO|GROUP|EQUESTRIAN|CABIN|YURT|BOAT|HIKE", re.I)
SKIP_FAC = re.compile(r"group|hike|bike|tent|cabin|yurt|walk|equestrian|boat|day use|overflow", re.I)


def load(name):
    with (DATA / name).open(encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def nights_for(place_id, plan, variants=None):
    dates = {d for d, blocks in (plan.get("nights") or {}).items()
             if any(place_id in (b.get("options") or []) for b in blocks)}
    for v in (variants or {}).get("variants") or []:
        for day in v.get("days") or []:
            if place_id in (day.get("night_options") or []):
                dates.add(str(day["date"]))
    return sorted(dates) or TRIP_NIGHTS


def recgov(cid: int, dates: list[str], min_len: int):
    sites = requests.get(f"{RG}/search/campsites", params={"fq": f"asset_id:{cid}", "size": 1000},
                         headers=UA, timeout=30).json().get("campsites", [])
    fit, elec = set(), set()
    for s in sites:
        if SKIP_TYPES.search(s.get("type") or ""):
            continue
        lens = [e.get("max_length") or 0 for e in s.get("permitted_equipment") or []
                if e.get("equipment_name") in ("RV", "Caravan/Camper Van", "Trailer")]
        if lens and max(lens) >= min_len:
            fit.add(str(s["campsite_id"]))
            if "ELECTRIC" in (s.get("type") or "") and "NONELECTRIC" not in (s.get("type") or ""):
                elec.add(str(s["campsite_id"]))
    months = sorted({d[:7] for d in dates})
    avail = {}
    for m in months:
        r = requests.get(f"{RG}/camps/availability/campground/{cid}/month",
                         params={"start_date": f"{m}-01T00:00:00.000Z"}, headers=UA, timeout=30)
        r.raise_for_status()
        for sid, s in (r.json().get("campsites") or {}).items():
            for k, st in (s.get("availabilities") or {}).items():
                avail.setdefault(k[:10], {})[sid] = st
        time.sleep(0.5)
    out = {}
    for d in dates:
        day = avail.get(d, {})
        free = [sid for sid in fit if day.get(sid) == "Available"]
        fcfs = [sid for sid in fit if day.get(sid) in ("Not Reservable", "Open")]
        out[d] = {"frei": len(free), "frei_strom": len([s for s in free if s in elec]),
                  "fcfs": len(fcfs), "passend_gesamt": len(fit)}
    return out


def rc_lookup(name: str):
    q = re.sub(r"(State Park|State Beach|SP|SB|Campground).*$", "", name).strip().split(",")[0]
    q = q.split("(")[0].strip()
    r = requests.get(f"{RC}/fd/citypark/namecontains/{q}", headers=UA, timeout=20)
    hits = [h for h in r.json() if h.get("PlaceId")]
    return hits[0]["PlaceId"] if len(hits) == 1 else (hits[0]["PlaceId"] if hits else None), hits


def reservecal(place_id: int, dates: list[str], min_len: int):
    out = {}
    for d in dates:
        y, m, dd = d.split("-")
        body = {"PlaceId": str(place_id), "Latitude": 0, "Longitude": 0, "HighlightedPlaceId": 0,
                "StartDate": f"{m}-{dd}-{y}", "Nights": "1", "CountNearby": False, "NearbyLimit": 0,
                "NearbyOnlyAvailable": False, "NearbyCountLimit": 0, "Sort": "Distance", "CustomerId": "0",
                "RefreshFavourites": True, "IsADA": False, "UnitCategoryId": "0", "SleepingUnitId": "0",
                "MinVehicleLength": str(min_len), "UnitTypesGroupIds": []}
        for attempt in range(3):
            try:
                r = requests.post(f"{RC}/search/place", json=body, headers=UA, timeout=45)
                r.raise_for_status()
                break
            except requests.RequestException:
                if attempt == 2:
                    raise
                time.sleep(5)
        sp = r.json().get("SelectedPlace") or {}
        facs = [f for f in (sp.get("Facilities") or {}).values() if not SKIP_FAC.search(f.get("Name") or "")]
        free = [f["Name"] for f in facs if f.get("AvailableFiltered")]
        out[d] = {"frei_bereiche": free, "frei": len(free) > 0, "bereiche": [f["Name"] for f in facs]}
        time.sleep(0.4)
    return out


def main() -> int:
    min_len = 25
    if "--min-length" in sys.argv:
        min_len = int(sys.argv[sys.argv.index("--min-length") + 1])
    places = load("places.yaml").get("places", [])
    plan = load("plan.yaml")
    variants = load("variants.yaml")
    now = dt.datetime.now(ZoneInfo("America/Los_Angeles")).strftime("%Y-%m-%d %H:%M PT")
    result = {"checked_at": now, "min_length_ft": min_len, "places": {}}
    today = dt.datetime.now(ZoneInfo("America/Los_Angeles")).date().isoformat()
    for p in places:
        if p.get("kind") != "camp" or p.get("status") in ("gestrichen", "geschlossen"):
            continue
        dates = [d for d in nights_for(p["id"], plan, variants) if d >= today]  # nur kommende Nächte
        if not dates:
            continue
        entry = {"checked_at": now, "system": None}
        try:
            if p.get("recgov_id"):
                entry["system"] = "recreation.gov"
                entry["nights"] = recgov(int(p["recgov_id"]), dates, min_len)
            elif p.get("booking") == "reservecalifornia" or "reservecalifornia" in str(p.get("booking_url") or ""):
                entry["system"] = "reservecalifornia"
                pid = p.get("rc_place_id")
                if not pid:
                    pid, hits = rc_lookup(p["name"])
                    entry["rc_lookup"] = [h.get("Name") for h in hits][:5]
                if not pid:
                    raise RuntimeError("PlaceId nicht gefunden")
                entry["rc_place_id"] = pid
                entry["nights"] = reservecal(int(pid), dates, min_len)
            else:
                continue
            entry["status"] = "geprüft"
        except Exception as e:  # noqa: BLE001
            entry["status"] = "nicht geprüft"
            entry["error"] = f"{type(e).__name__}: {e}"[:200]
        result["places"][p["id"]] = entry
        print(p["id"], entry["status"], entry.get("error", ""))
    with (DATA / "availability.yaml").open("w", encoding="utf-8") as f:
        yaml.safe_dump(result, f, allow_unicode=True, sort_keys=False, width=110)
    return 0


if __name__ == "__main__":
    sys.exit(main())
