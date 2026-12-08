"""Berechnet Straßenrouten je Variante über den öffentlichen OSRM-Server und schreibt data/routes.yaml.

Jede Variante hat days[].route: Liste von Ortsreferenzen (place-id oder [lon, lat]) in Fahrreihenfolge.
Für das Wohnmobil wird die Fahrzeit um 20 % erhöht. Nur Koordinaten werden gesendet.
Aufruf: .venv/bin/python tools/routes.py
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import requests
import yaml

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OSRM = "https://router.project-osrm.org/route/v1/driving/"
UA = {"User-Agent": "roadtrip-planner/1.0"}


def load(n):
    with (DATA / n).open(encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def simplify(coords, step=0.02):
    out, last = [], None
    for lo, la in coords:
        if last is None or abs(lo - last[0]) + abs(la - last[1]) > step:
            out.append([round(lo, 4), round(la, 4)])
            last = (lo, la)
    if coords and out[-1] != [round(coords[-1][0], 4), round(coords[-1][1], 4)]:
        out.append([round(coords[-1][0], 4), round(coords[-1][1], 4)])
    return out


def main() -> int:
    places = {p["id"]: p for p in load("places.yaml").get("places", [])}
    frame = load("frame.yaml")
    part_by_date = {d["date"]: d.get("part", 0) for d in frame.get("days", [])}
    variants = load("variants.yaml").get("variants", [])
    out = {"routes": {}, "legs": {}}
    for v in variants:
        segs = []
        for d in v.get("days", []):
            pts = []
            for ref in d.get("route") or []:
                if isinstance(ref, list):
                    pts.append(ref)
                elif ref in places and places[ref].get("lat") is not None:
                    pts.append([places[ref]["lon"], places[ref]["lat"]])
                else:
                    print(f"{v['id']} {d['date']}: unbekannter Routenpunkt {ref}")
            if len(pts) < 2:
                continue
            q = ";".join(f"{lo},{la}" for lo, la in pts)
            try:
                r = requests.get(OSRM + q, params={"overview": "full", "geometries": "geojson"},
                                 headers=UA, timeout=40)
                r.raise_for_status()
                route = r.json()["routes"][0]
                km = route["distance"] / 1000
                h_car = route["duration"] / 3600
                segs.append({"date": d["date"], "part": part_by_date.get(d["date"], 0),
                             "label": f"{d.get('title', d['date'])}: {km:.0f} km",
                             "km": round(km), "hours_car": round(h_car, 1), "hours_rv": round(h_car * 1.2, 1),
                             "coords": simplify(route["geometry"]["coordinates"])})
                print(f"{v['id']} {d['date']}: {km:.0f} km, {h_car:.1f} h Auto, {h_car*1.2:.1f} h RV")
            except Exception as e:  # noqa: BLE001
                print(f"{v['id']} {d['date']}: OSRM-Fehler {e}")
            time.sleep(1.1)
        out["routes"][v["id"]] = segs
    with (DATA / "routes.yaml").open("w", encoding="utf-8") as f:
        yaml.safe_dump(out, f, allow_unicode=True, sort_keys=False, width=200)
    return 0


if __name__ == "__main__":
    sys.exit(main())
