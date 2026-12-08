"""Prüft Koordinaten gegen Nominatim (OSM), langsam und mit Cache. Sendet nur Ortsnamen.

- Für jeden Ort: Suche nach "name, town". Abstand zur gespeicherten Koordinate in km.
- --fix: Bei coord_source estimate/unklar und Treffer < 40 km Abstand wird die Koordinate in research/*.yaml ersetzt
  (coord_source: nominatim). Bei großen Abweichungen nur Bericht.
Aufruf: .venv/bin/python tools/geocheck.py [--fix]
"""
from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path

import requests
import yaml

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "tools" / ".geocache.json"
UA = {"User-Agent": "roadtrip-planner/1.0 (personal trip planning script)"}


def km(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(h))


def query(q, cache):
    if q in cache:
        return cache[q]
    for attempt in range(3):
        r = requests.get("https://nominatim.openstreetmap.org/search",
                         params={"q": q, "format": "json", "limit": 1, "countrycodes": "us"},
                         headers=UA, timeout=20)
        time.sleep(1.2)
        if r.status_code == 200:
            js = r.json()
            cache[q] = [float(js[0]["lat"]), float(js[0]["lon"]), js[0].get("display_name", "")] if js else None
            return cache[q]
        time.sleep(10 * (attempt + 1))
    return "error"


def main():
    fix = "--fix" in sys.argv
    cache = json.loads(CACHE.read_text()) if CACHE.exists() else {}
    report = []
    for f in sorted((ROOT / "research").glob("*.yaml")):
        d = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
        changed = False
        for p in d.get("places") or []:
            if p.get("lat") is None or p.get("kind") == "info":
                continue
            src = p.get("coord_source") or ""
            name = p.get("name", "").split("(")[0].strip()
            town = (p.get("town") or "").strip()
            res = query(f"{name}, {town}" if town else name, cache)
            if res in (None, "error") and town:
                res = query(name, cache)
            CACHE.write_text(json.dumps(cache, ensure_ascii=False, indent=0))
            if res in (None, "error"):
                report.append((f.name, p["id"], src, None, "kein Treffer" if res is None else "Fehler"))
                continue
            dist = km((p["lat"], p["lon"]), (res[0], res[1]))
            report.append((f.name, p["id"], src, round(dist, 1), res[2][:70]))
            if fix and src in ("estimate", "", "unklar") and dist < 40 and dist > 0.3:
                p["lat"], p["lon"] = round(res[0], 5), round(res[1], 5)
                p["coord_source"] = "nominatim"
                changed = True
        if changed:
            f.write_text(yaml.safe_dump(d, allow_unicode=True, sort_keys=False, width=110), encoding="utf-8")
    for r in report:
        flag = "!!" if r[3] is not None and r[3] > 5 else "  "
        print(flag, *r)
    big = [r for r in report if r[3] is not None and r[3] > 5]
    print(f"\n{len(report)} geprüft, {len(big)} mit > 5 km Abstand, "
          f"{len([r for r in report if r[3] is None])} ohne Treffer")


if __name__ == "__main__":
    main()
