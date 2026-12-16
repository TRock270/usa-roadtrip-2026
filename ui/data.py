"""Lädt alle YAML-Daten und baut Indizes. Wird von App und Offline-Build genutzt."""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"

WD = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"]
KIND_LABEL = {
    "camp": "Stellplatz", "activity": "Aktivität", "viewpoint": "Aussicht", "tour": "Tour",
    "supply": "Einkauf", "dump": "Entsorgung", "propane": "Propan", "fuel": "Tanken",
    "rental": "Vermietung", "hotel-area": "Hotelviertel", "transport": "Verkehr", "food": "Essen",
    "info": "Info",
}
CAMP_TYPE_LABEL = {
    "nps": "Nationalpark", "state": "State Park", "county": "County", "city": "Stadt",
    "blm": "BLM (frei/günstig)", "usfs": "Forest Service", "private": "privat", "casino": "Casino",
    "walmart": "Walmart", "dispersed": "frei stehen",
}
FIT_LABEL = {"ok": "passt", "knapp": "knapp", "nein": "zu lang", "unklar": "Länge unklar"}
JOKER_REGIONS = {"bryce", "monumentvalley", "deathvalley", "extra"}
GROUPS = {
    "Stellplätze": {"camp"},
    "Aktivitäten": {"activity", "tour"},
    "Aussicht": {"viewpoint"},
    "Versorgung": {"supply", "dump", "propane", "fuel"},
    "Stadt & Verkehr": {"hotel-area", "transport", "rental", "food", "info"},
    "Costco": set(),  # über das Tag „costco“, nicht über kind
}


def is_costco(p: dict) -> bool:
    return "costco" in (p.get("tags") or [])


def in_groups(p: dict, groups: list[str] | None) -> bool:
    """Gehört ein Ort zu einer der gewählten Gruppen? Costco-Filialen nur über die Gruppe „Costco“."""
    groups = groups or []
    if is_costco(p):
        return "Costco" in groups
    return any(p.get("kind") in GROUPS[g] for g in groups if g in GROUPS)


def _load(name):
    p = DATA / name
    if not p.exists():
        return {}
    with p.open(encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def fmt_date(iso: str, long: bool = False) -> str:
    d = dt.date.fromisoformat(str(iso))
    s = f"{WD[d.weekday()]} {d.day}.{d.month}."
    return s + (f"{d.year}" if long else "")


@dataclass
class Trip:
    frame: dict
    places: list
    plan: dict
    variants: dict
    general: dict
    astro: dict
    avail: dict
    inventory: list
    routes: dict
    by_id: dict = field(default_factory=dict)

    def __post_init__(self):
        self.by_id = {p["id"]: p for p in self.places}
        self.days = self.frame.get("days", [])
        self.day_by_date = {d["date"]: d for d in self.days}
        self.astro_by_date = {a["date"]: a for a in self.astro.get("astro", [])}
        self.regions = self.frame.get("regions", {})

    # --- Hilfen ---------------------------------------------------------
    def part_of(self, p: dict) -> int:
        if p.get("region") in JOKER_REGIONS or "joker" in (p.get("tags") or []):
            return 0
        return self.regions.get(p.get("region"), {}).get("part", 0)

    def region_name(self, r: str) -> str:
        return self.regions.get(r, {}).get("name", r)

    def nights_for(self, date: str) -> list[dict]:
        """Stellplatz-Optionen einer Nacht, in Reihenfolge, ohne Duplikate, mit Notizen."""
        out, seen = [], set()
        for v in self.variants.get("variants", []):
            for d in v.get("days", []):
                if d.get("date") == date:
                    for oid in d.get("night_options") or []:
                        if oid not in seen and oid in self.by_id:
                            seen.add(oid)
                            out.append({"place": self.by_id[oid], "variant": v["name"]})
        for b in (self.plan.get("nights") or {}).get(date, []):
            for oid in b.get("options") or []:
                if oid not in seen and oid in self.by_id:
                    seen.add(oid)
                    out.append({"place": self.by_id[oid], "variant": None})
        return out

    def night_notes(self, date: str) -> list[str]:
        return [b["note"] for b in (self.plan.get("nights") or {}).get(date, []) if b.get("note")]

    def ideas_for(self, date: str) -> list[dict]:
        return (self.plan.get("day_ideas") or {}).get(date, [])

    def variant_day(self, vid: str, date: str) -> dict | None:
        for v in self.variants.get("variants", []):
            if v["id"] == vid:
                for d in v.get("days", []):
                    if d.get("date") == date:
                        return d
        return None

    def route_for(self, vid: str | None, date: str) -> dict | None:
        for seg in (self.routes.get("routes") or {}).get(vid or "", []):
            if seg.get("date") == date:
                return seg
        return None

    def drive_text(self, vid: str | None, date: str) -> str:
        seg = self.route_for(vid, date)
        if not seg:
            return ""
        h = seg["hours_rv"]
        hh, mm = int(h), int(round((h - int(h)) * 60 / 15) * 15)
        if mm == 60:
            hh, mm = hh + 1, 0
        t = f"{hh}:{mm:02d} h" if hh else f"{mm} min"
        return f"Fahrt mit allen Tageszielen ca. {seg['km']} km, mit Wohnmobil ca. {t} reine Fahrzeit (Routenrechner +20 %, ohne Pausen)"

    def places_for_date(self, date: str) -> set[str]:
        ids = {o["place"]["id"] for o in self.nights_for(date)}
        for di in self.ideas_for(date):
            for o in di.get("options") or []:
                ids |= set(o.get("place_ids") or [])
        for v in self.variants.get("variants", []):
            for d in v.get("days", []):
                if d.get("date") == date:
                    ids |= set(d.get("places") or [])
        for p in self.places:
            if date in [str(x) for x in (p.get("suggested_dates") or [])]:
                ids.add(p["id"])
        return {i for i in ids if i in self.by_id}

    def jokers(self) -> list[dict]:
        seen, out = set(), []
        for j in (self.variants.get("jokers") or []) + (self.plan.get("jokers") or []):
            key = j.get("id")
            if key in seen:
                continue
            seen.add(key)
            out.append(j)
        return out

    def warnings_for(self, region: str | None = None) -> list[dict]:
        ws = self.plan.get("warnings") or []
        return [w for w in ws if region is None or w.get("region") == region]

    def costcos(self, date: str | None = None) -> list[dict]:
        """Costco-Filialen, optional nur die an der Strecke eines Tages, sortiert nach Abstand zur Route."""
        out = [p for p in self.places if is_costco(p)]
        if date:
            out = [p for p in out if date in [str(x) for x in ((p.get("costco") or {}).get("route_dates") or [])]]
        def km(p):
            v = (p.get("costco") or {}).get("route_km")
            return 99.0 if v is None else v
        return sorted(out, key=lambda p: (km(p), p.get("name", "")))

    def availability(self, pid: str) -> dict | None:
        return (self.avail.get("places") or {}).get(pid)

    def is_closed(self, p: dict, date: str) -> str | None:
        d = dt.date.fromisoformat(date)
        wd = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"][d.weekday()]
        if wd in (p.get("closed_weekdays") or []):
            return f"{WD[d.weekday()]} geschlossen"
        if date in [str(x) for x in (p.get("closed_dates") or [])]:
            return "an diesem Tag geschlossen"
        return None


def load_trip() -> Trip:
    return Trip(
        frame=_load("frame.yaml"),
        places=_load("places.yaml").get("places", []),
        plan=_load("plan.yaml"),
        variants=_load("variants.yaml"),
        general=_load("general.yaml"),
        astro=_load("astro.yaml"),
        avail=_load("availability.yaml"),
        inventory=_load("inventory.yaml").get("items", []),
        routes=_load("routes.yaml"),
    )
