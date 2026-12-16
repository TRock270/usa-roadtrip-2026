"""Führt research/*.yaml zu data/places.yaml, data/plan.yaml und data/general.yaml zusammen
und berechnet Sonne/Mond je Tag (data/astro.yaml).

Aufruf: .venv/bin/python tools/merge.py
"""
from __future__ import annotations

import datetime as dt
import re
import sys
from pathlib import Path
from urllib.parse import quote_plus
from zoneinfo import ZoneInfo

import yaml

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "research"
DATA = ROOT / "data"

KINDS = {"camp", "activity", "viewpoint", "supply", "dump", "propane", "fuel", "rental",
         "hotel-area", "transport", "food", "tour", "info"}


def load(p: Path):
    with p.open(encoding="utf-8") as f:
        return yaml.safe_load(f)


def dump(obj, p: Path):
    with p.open("w", encoding="utf-8") as f:
        yaml.safe_dump(obj, f, allow_unicode=True, sort_keys=False, width=110)


def maps_url(name: str, town: str | None) -> str:
    q = name if not town else f"{name}, {town}"
    return "https://www.google.com/maps/search/?api=1&query=" + quote_plus(q)


def norm_date(d) -> str:
    if isinstance(d, (dt.date, dt.datetime)):
        return d.strftime("%Y-%m-%d")
    return str(d)


def main() -> int:
    frame = load(DATA / "frame.yaml")
    region_default = {}
    files = sorted(p for p in RES.glob("*.yaml"))
    places: dict[str, dict] = {}
    nights: dict[str, list] = {}
    ideas: dict[str, list] = {}
    jokers: dict[str, dict] = {}
    drives, warnings = [], []
    general = {}
    problems = []

    for p in files:
        try:
            d = load(p) or {}
        except yaml.YAMLError as e:
            problems.append(f"{p.name}: YAML-Fehler {e}")
            continue
        file_region = d.get("region") or p.stem
        for pl in d.get("places") or []:
            pid = pl.get("id")
            if not pid:
                problems.append(f"{p.name}: Ort ohne id: {pl.get('name')}")
                continue
            pl.setdefault("region", file_region if file_region in frame["regions"] else "general")
            pl["_file"] = p.name
            if pl.get("kind") not in KINDS:
                problems.append(f"{p.name}: {pid} unbekannte kind {pl.get('kind')}")
            if not pl.get("maps_url"):
                pl["maps_url"] = maps_url(pl.get("name", pid), pl.get("town"))
            if pid in places:
                # zusammenführen: vorhandene Felder behalten, fehlende ergänzen, inventory_ids vereinigen
                old = places[pid]
                for k, v in pl.items():
                    if k == "inventory_ids":
                        old[k] = sorted(set(old.get(k) or []) | set(v or []))
                    elif old.get(k) in (None, "", []) and v not in (None, "", []):
                        old[k] = v
            else:
                places[pid] = pl
        for n in d.get("nights") or []:
            date = norm_date(n.get("date"))
            nights.setdefault(date, []).append({
                "options": n.get("options") or [],
                "note": n.get("note") or "",
                "region": file_region,
            })
        for di in d.get("day_ideas") or []:
            date = norm_date(di.get("date"))
            di["date"] = date
            di["region"] = di.get("region") or file_region
            ideas.setdefault(date, []).append(di)
        for j in d.get("jokers") or []:
            jid = j.get("id") or f"joker-{len(jokers)}"
            j.setdefault("region", file_region)
            for s in j.get("steps") or []:
                s["date"] = norm_date(s.get("date"))
            if jid in jokers:
                jid = f"{jid}-{file_region}"
            jokers[jid] = j
        for dr in d.get("drives") or []:
            dr["region"] = file_region
            drives.append(dr)
        for w in d.get("warnings") or []:
            w["region"] = file_region
            warnings.append(w)
        for key in ("status", "rental", "checklist", "info_sections", "costco_hint"):
            if d.get(key):
                general[key] = d[key]

    # Dubletten zusammenführen (data/aliases.yaml)
    aliases = load(DATA / "aliases.yaml") if (DATA / "aliases.yaml").exists() else {}
    aliases = aliases or {}
    for dup, canon in aliases.items():
        if dup not in places:
            continue
        if canon not in places:
            places[canon] = places.pop(dup)
            places[canon]["id"] = canon
            continue
        a, b = places[canon], places.pop(dup)
        for k, v in b.items():
            if k in ("inventory_ids", "sources", "tags", "suggested_dates", "closed_dates"):
                a[k] = list(dict.fromkeys((a.get(k) or []) + (v or [])))
            elif a.get(k) in (None, "", []) and v not in (None, "", []):
                a[k] = v
            elif k == "details" and v and v not in (a.get(k) or ""):
                a[k] = (a.get(k) or "") + "\n\n" + v
    remap = lambda ids: list(dict.fromkeys(aliases.get(i, i) for i in ids or []))  # noqa: E731
    for blocks in nights.values():
        for b in blocks:
            b["options"] = remap(b["options"])
    for lst in ideas.values():
        for di in lst:
            for o in di.get("options") or []:
                o["place_ids"] = remap(o.get("place_ids"))
    for j in jokers.values():
        j["place_ids"] = remap(j.get("place_ids"))
    if general.get("rental"):
        general["rental"]["stations"] = remap(general["rental"].get("stations"))

    # Feldkorrekturen (data/overrides.yaml)
    ov = (load(DATA / "overrides.yaml") if (DATA / "overrides.yaml").exists() else {}) or {}
    for pid, fields in ov.items():
        if pid in places:
            places[pid].update(fields)
        else:
            problems.append(f"Override für unbekannten Ort {pid}")

    # Referenzen prüfen
    for date, blocks in nights.items():
        for b in blocks:
            for oid in b["options"]:
                if oid not in places:
                    problems.append(f"Nacht {date}: unbekannte Option {oid}")
    for date, lst in ideas.items():
        for di in lst:
            for o in di.get("options") or []:
                for pid in o.get("place_ids") or []:
                    if pid not in places:
                        problems.append(f"Idee {date} {di.get('title')}: unbekannter Ort {pid}")
    for jid, j in jokers.items():
        for pid in j.get("place_ids") or []:
            if pid not in places:
                problems.append(f"Joker {jid}: unbekannter Ort {pid}")

    plist = sorted(places.values(), key=lambda x: (x.get("region", ""), x.get("kind", ""), x.get("name", "")))
    for pl in plist:
        pl.pop("_file", None)
    dump({"places": plist}, DATA / "places.yaml")
    dump({"nights": dict(sorted(nights.items())), "day_ideas": dict(sorted(ideas.items())),
          "jokers": list(jokers.values()), "drives": drives, "warnings": warnings}, DATA / "plan.yaml")
    dump(general, DATA / "general.yaml")
    write_astro(frame)

    print(f"{len(files)} Dateien, {len(plist)} Orte, {len(nights)} Nächte, {len(ideas)} Tage mit Ideen, "
          f"{len(jokers)} Joker, {len(warnings)} Warnungen")
    if problems:
        print(f"{len(problems)} Hinweise:")
        for pr in problems:
            print("  -", pr)
    return 0


def write_astro(frame):
    from astral import LocationInfo, moon
    from astral.sun import sun

    out = []
    for day in frame["days"]:
        date = dt.date.fromisoformat(day["date"])
        tz = ZoneInfo(day["tz"])
        loc = LocationInfo(day["base"], "", day["tz"], day["lat"], day["lon"])
        s = sun(loc.observer, date=date, tzinfo=tz)
        rec = {"date": day["date"], "sunrise": s["sunrise"].strftime("%H:%M"),
               "sunset": s["sunset"].strftime("%H:%M"), "dawn": s["dawn"].strftime("%H:%M"),
               "dusk": s["dusk"].strftime("%H:%M"), "moon_phase": round(moon.phase(date), 1)}
        for key, fn in (("moonrise", moon.moonrise), ("moonset", moon.moonset)):
            try:
                t = fn(loc.observer, date, tzinfo=tz)
                rec[key] = t.strftime("%H:%M") if t else None
            except ValueError:
                rec[key] = None
        ph = rec["moon_phase"]
        rec["moon_text"] = ("Neumond" if ph < 1.5 or ph > 26.5 else "zunehmend" if ph < 6.5 else
                            "Halbmond zunehmend" if ph < 8.5 else "zunehmend, hell" if ph < 13 else
                            "Vollmond" if ph < 15.5 else "abnehmend, hell" if ph < 20 else
                            "Halbmond abnehmend" if ph < 22.5 else "abnehmend")
        out.append(rec)
    dump({"astro": out}, DATA / "astro.yaml")


if __name__ == "__main__":
    sys.exit(main())
