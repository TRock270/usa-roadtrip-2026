"""Folium-Karte mit Pins nach Art, eingefärbt nach Reiseabschnitt."""
from __future__ import annotations

import html

import folium

from .data import KIND_LABEL, Trip, is_costco
from .style import map_css, palette

esc = html.escape
SMALL = {"supply", "dump", "propane", "fuel", "transport", "info"}


def pin_class(p: dict) -> str:
    if is_costco(p):
        return "costco" + (" gas" if (p.get("costco") or {}).get("gas") else "")
    k = p.get("kind")
    if k == "camp":
        return "camp"
    if k in ("activity", "tour"):
        return "activity"
    if k == "viewpoint":
        return "viewpoint"
    if k in ("hotel-area", "rental", "food"):
        return "city"
    return "small"


def popup_html(trip: Trip, p: dict) -> str:
    meta = KIND_LABEL.get(p.get("kind"), "")
    if p.get("kind") == "camp":
        fit = {"ok": "C25 passt", "knapp": "C25 knapp", "nein": "zu lang", "unklar": "Länge unklar"}
        meta += " • " + fit.get(p.get("rv_fit") or "unklar", "")
        if p.get("price"):
            meta += " • " + str(p["price"])
    if is_costco(p):
        co = p.get("costco") or {}
        meta = "Costco • " + ("mit Tankstelle" if co.get("gas") else "ohne Tankstelle" if co.get("gas") is False
                              else "Tankstelle unklar")
        if co.get("hours"):
            meta += " • " + str(co["hours"])
    a = []
    if p.get("booking_url"):
        a.append(f'<a href="{esc(p["booking_url"])}" target="_blank">Buchen</a>')
    if p.get("url"):
        a.append(f'<a href="{esc(p["url"])}" target="_blank">Website</a>')
    if p.get("maps_url"):
        a.append(f'<a href="{esc(p["maps_url"])}" target="_blank">Google Maps</a>')
    return (f'<div class="pop"><h5>{esc(p.get("name", ""))}</h5><div class="m">{esc(meta)}</div>'
            f'<p>{esc(p.get("summary") or "")}</p>{"".join(a)}</div>')


def build_map(trip: Trip, places: list[dict], theme: str = "light", route_variant: str | None = None,
              hot: set[str] | None = None, height: int = 460, fit: bool = True) -> folium.Map:
    c = palette(theme)
    m = folium.Map(location=[35.6, -116.8], zoom_start=6, tiles="OpenStreetMap", control_scale=True,
                   prefer_canvas=False, zoom_control=True)
    m.get_root().header.add_child(folium.Element(map_css(theme)))
    # Kacheln etwas zurücknehmen (Atlas-Look), im Dunkelmodus invertieren
    filt = ("invert(1) hue-rotate(180deg) brightness(.85) contrast(.9) saturate(.5)" if theme == "dark"
            else "saturate(.55) contrast(.95) brightness(1.03)")
    m.get_root().header.add_child(folium.Element(f"<style>.leaflet-tile-pane{{filter:{filt}}}</style>"))
    colors = {0: c["joker"], 1: c["c1"], 2: c["c2"], 3: c["c3"], 4: c["c4"]}

    # Route der Variante
    if route_variant:
        segs = (trip.routes.get("routes") or {}).get(route_variant) or []
        for s in segs:
            coords = s.get("coords") or []
            if len(coords) > 1:
                folium.PolyLine([(la, lo) for lo, la in coords], color=colors.get(s.get("part", 0), c["ink"]),
                                weight=4, opacity=.85, tooltip=s.get("label")).add_to(m)

    hot = hot or set()
    lats, lons = [], []
    for p in places:
        if p.get("lat") is None or p.get("lon") is None:
            continue
        color = colors.get(trip.part_of(p), c["ink"])
        cls = pin_class(p) + (" hot" if p["id"] in hot else "")
        size = (16, 14) if cls.startswith("camp") else (16, 16) if cls.startswith("costco") else (14, 14)
        inner = "C" if cls.startswith("costco") else ""
        icon = folium.DivIcon(html=f'<div class="pin {cls}" style="--pc:{color}">{inner}</div>', icon_size=size,
                              icon_anchor=(size[0] // 2, size[1] // 2), class_name="pinwrap")
        folium.Marker([p["lat"], p["lon"]], icon=icon,
                      popup=folium.Popup(popup_html(trip, p), max_width=270)).add_to(m)
        lats.append(p["lat"])
        lons.append(p["lon"])
    if fit and lats:
        if len(lats) == 1:
            m.location = [lats[0], lons[0]]
            m.options["zoom"] = 11
        else:
            m.fit_bounds([[min(lats), min(lons)], [max(lats), max(lons)]], padding=(20, 20))
    return m


def nearest(places: list[dict], lat: float, lon: float) -> dict | None:
    best, bd = None, 1e9
    for p in places:
        if p.get("lat") is None:
            continue
        d = (p["lat"] - lat) ** 2 + (p["lon"] - lon) ** 2
        if d < bd:
            best, bd = p, d
    return best if bd < 1e-6 else None
