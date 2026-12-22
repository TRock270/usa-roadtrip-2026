"""Baut dist/roadtrip-offline.html: eine Datei, ohne JavaScript, mit eingebetteter Schrift und SVG-Karte.

Funktioniert in der Vorschau der iPhone-Dateien-App (JS aus), im Flugmodus und im Browser.
Aufruf: .venv/bin/python tools/build_offline.py
"""
from __future__ import annotations

import base64
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ui.cards import esc, md_block, md_inline, place_card, sun_line, warning_html  # noqa: E402
from ui.data import KIND_LABEL, fmt_date, is_costco, is_dropped, load_trip  # noqa: E402
from ui.style import DARK, LIGHT, css  # noqa: E402

BASE = json.loads((ROOT / "tools" / "basemap.json").read_text())
PR = BASE["proj"]


def P(lon, lat):
    return (lon - PR["LON0"]) * PR["KX"], (PR["LAT0"] - lat) * PR["KY"]


def path(pts, close=False):
    s = "".join(("L" if i else "M") + f"{P(*p)[0]:.1f} {P(*p)[1]:.1f}" for i, p in enumerate(pts))
    return s + ("Z" if close else "")


def font_face():
    out = []
    for fam, fn in (("Overpass", "Overpass.woff2"), ("Overpass Mono", "OverpassMono.woff2")):
        b64 = base64.b64encode((ROOT / "static" / "fonts" / fn).read_bytes()).decode()
        out.append(f"@font-face{{font-family:'{fam}';src:url(data:font/woff2;base64,{b64}) format('woff2');"
                   f"font-weight:100 900;font-display:swap}}")
    return "".join(out)


INSETS = [
    ("Vegas, Zion, Page, Grand Canyon", (-115.45, 35.75, -111.45, 37.65)),
    ("Mojave, Joshua Tree, Los Angeles", (-119.0, 33.55, -114.9, 35.5)),
    ("Küste von Santa Barbara bis Big Sur", (-122.05, 34.3, -119.35, 36.45)),
    ("Monterey bis San Francisco", (-122.75, 36.45, -121.55, 38.05)),
]


def svg_map(trip, places, box=None, label="Karte der Route"):
    W, H = PR["W"], PR["H"]
    if box:
        x0, y0 = P(box[0], box[3])
        x1, y1 = P(box[2], box[1])
    else:
        x0, y0, x1, y1 = 0, 0, W, H
    k = (x1 - x0) / 250 if box else 1.0
    g = [f'<svg viewBox="{x0:.1f} {y0:.1f} {x1 - x0:.1f} {y1 - y0:.1f}" class="map{'' if box else ' full'}" role="img" aria-label="{esc(label)}">',
         f'<rect x="-900" y="-700" width="3000" height="2000" class="ocean"/>',
         f'<path d="{path(BASE["COAST"], True)}" class="land"/>',
         f'<path d="{path(BASE["BAY"], True)}" class="bay"/>', f'<path d="{path(BASE["SALTON"], True)}" class="bay"/>']
    g += [f'<path d="{path(i, True)}" class="island"/>' for i in BASE["ISLANDS"]]
    g += [f'<path d="{path(r)}" class="river"/>' for r in BASE["RIVERS"]]
    g += [f'<path d="{path(r)}" class="lake"/>' for r in BASE["LAKES"]]
    g += [f'<path d="{path(b)}" class="state"/>' for b in BASE["BORDERS"]]
    for t, lon, lat in BASE["STATES"]:
        x, y = P(lon, lat)
        g.append(f'<text x="{x:.0f}" y="{y:.0f}" class="statelab" text-anchor="middle" '
                 f'style="font-size:{(8 * k if box else 12):.1f}px">{esc(t)}</text>')
    # Route der ersten Variante
    vs = trip.variants.get("variants") or []
    if vs:
        for s in (trip.routes.get("routes") or {}).get(vs[0]["id"], []):
            if len(s.get("coords") or []) > 1:
                g.append(f'<path d="{path(s["coords"])}" class="route p{s.get("part", 0)}"/>')
    order = {"camp": 2, "activity": 1, "tour": 1, "viewpoint": 1}
    for p in sorted(places, key=lambda x: order.get(x.get("kind"), 0)):
        if p.get("lat") is None:
            continue
        x, y = P(p["lon"], p["lat"])
        if not (x0 - 5 < x < x1 + 5 and y0 - 5 < y < y1 + 5):
            continue
        part = trip.part_of(p)
        kind = p.get("kind")
        title = f"<title>{esc(p.get('name', ''))} ({esc(KIND_LABEL.get(kind, ''))})</title>"
        if is_costco(p):
            gas = (p.get("costco") or {}).get("gas")
            title = f"<title>{esc(p.get('name', ''))} (Costco{', Tankstelle' if gas else ''})</title>"
            shape = (f'<rect x="{x - 2.6 * k:.1f}" y="{y - 2.6 * k:.1f}" width="{5.2 * k:.1f}" height="{5.2 * k:.1f}" '
                     f'rx="{.8 * k:.1f}" class="pin costco{' gas' if gas else ''}"/>')
        elif kind == "camp":
            shape = (f'<path d="M{x:.1f} {y - 5 * k:.1f}l{4.5 * k:.1f} {8 * k:.1f}h{-9 * k:.1f}z" '
                     f'class="pin f{part}"/>')
        elif kind in ("activity", "tour"):
            shape = f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{3.2 * k:.1f}" class="pin f{part}"/>'
        elif kind == "viewpoint":
            shape = f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{3 * k:.1f}" class="pin ring s{part}"/>'
        else:
            shape = (f'<rect x="{x - 2 * k:.1f}" y="{y - 2 * k:.1f}" width="{4 * k:.1f}" height="{4 * k:.1f}" '
                     f'class="pin small"/>')
        g.append(f'<a href="#p-{esc(p["id"])}">{title}{shape}</a>')
    g.append("</svg>")
    return "".join(g)


def page_css():
    def vars_(c):
        return ";".join(f"--{k}:{v}" for k, v in c.items())
    return f"""
{font_face()}
:root{{{vars_(LIGHT)};--oc:#CBDDE3;--la:#EEE9DD;--bo:#9AA29A;--wa:#8DB3C2;color-scheme:light dark}}
@media (prefers-color-scheme: dark){{:root{{{vars_(DARK)};--oc:#142A33;--la:#232A26;--bo:#5E6A63;--wa:#3E6F80}}}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--paper);color:var(--ink);font:15px/1.5 Overpass,"Helvetica Neue",Arial,sans-serif;
  padding:14px max(12px,env(safe-area-inset-left)) 60px}}
main{{max-width:900px;margin:0 auto}}
a{{color:var(--c4)}}
h1{{font-weight:800;font-size:30px;line-height:1.05;margin:4px 0 6px}}
h2{{font-weight:800;font-size:22px;margin:28px 0 8px;padding-top:6px;border-top:2px solid var(--ink)}}
h3{{font-weight:800;font-size:17px;margin:16px 0 6px}}
nav.toc{{display:flex;flex-wrap:wrap;gap:6px;margin:10px -4px 4px;padding:6px 4px;position:sticky;top:0;z-index:5;background:var(--paper)}}
h2{{scroll-margin-top:96px}} details{{scroll-margin-top:96px}} [id^=p-]{{scroll-margin-top:96px}}
nav.toc a{{text-decoration:none;color:var(--ink);border:1px solid var(--line);border-radius:999px;padding:6px 11px 5px;
  font-weight:600;font-size:13px;background:var(--panel)}}
details{{background:var(--panel);border:1px solid var(--line);border-radius:10px;margin:0 0 8px;padding:0 12px}}
details>summary{{cursor:pointer;padding:10px 0;font-weight:700;list-style-position:inside}}
details[open]>summary{{border-bottom:1px solid var(--line);margin-bottom:8px}}
.map{{width:100%;height:auto;display:block;border:1px solid var(--line);border-radius:10px;background:var(--oc)}}
.ocean{{fill:var(--oc)}} .land{{fill:var(--la);stroke:var(--bo);stroke-width:.8}} .island{{fill:var(--la);stroke:var(--bo);stroke-width:.6}}
.bay{{fill:var(--oc);stroke:var(--bo);stroke-width:.6}} .river{{fill:none;stroke:var(--wa);stroke-width:1.3}}
.lake{{fill:none;stroke:var(--wa);stroke-width:3;stroke-linecap:round}} .state{{fill:none;stroke:var(--bo);stroke-dasharray:5 4}}
.statelab{{font-weight:600;fill:var(--muted);font-size:12px;letter-spacing:.3em;opacity:.8}}
.land,.island,.bay,.river,.lake,.state,.route,.pin{{vector-effect:non-scaling-stroke}}
.route{{fill:none;stroke-width:2.6;stroke-linecap:round;stroke-linejoin:round;opacity:.85}}
.route.p1{{stroke:var(--c1)}} .route.p2{{stroke:var(--c2)}} .route.p3{{stroke:var(--c3)}} .route.p4{{stroke:var(--c4)}}
.pin{{stroke:var(--panel);stroke-width:1.2}} .map + .map{{margin-top:10px}} .maplab{{font-weight:700;margin:14px 0 4px}} .f0{{fill:var(--joker)}} .f1{{fill:var(--c1)}} .f2{{fill:var(--c2)}}
.f3{{fill:var(--c3)}} .f4{{fill:var(--c4)}} .ring{{fill:var(--panel);stroke-width:1.8}} .s0{{stroke:var(--joker)}}
.s1{{stroke:var(--c1)}} .s2{{stroke:var(--c2)}} .s3{{stroke:var(--c3)}} .s4{{stroke:var(--c4)}} .small{{fill:var(--muted)}}
.costco{{fill:var(--ink)}} .costco.gas{{stroke:var(--ok);stroke-width:1.6}}
.top{{font-size:12px}} .hint{{font-size:13px;color:var(--muted)}} .full .pin{{stroke-width:.5}} .full .costco.gas{{stroke-width:1.4}}
:target{{outline:3px solid var(--c4);outline-offset:2px}}
"""


def main():
    trip = load_trip()
    vs = trip.variants.get("variants") or []
    # Schlank: nur ab heute (Bauzeitpunkt). Zum Testen ROADTRIP_HEUTE=YYYY-MM-DD setzen.
    today = trip.today(os.environ.get("ROADTRIP_HEUTE"))
    upcoming = trip.upcoming_days(today)
    regs = trip.upcoming_regions(today) | {"extra", "general"}
    shown = [p for p in trip.places if p.get("region") in regs and not is_dropped(p) and not is_costco(p)]
    shown_ids = {p["id"] for p in shown}
    up_dates = {d["date"] for d in upcoming}
    cos_all = [p for p in trip.costcos()
               if {str(x) for x in ((p.get("costco") or {}).get("route_dates") or [])} & up_dates]
    linkable = shown_ids | {p["id"] for p in cos_all}

    def chip(i):
        if i not in trip.by_id or is_dropped(trip.by_id[i]):
            return ""
        name = esc(trip.by_id[i]["name"])
        return f"<a class='chip' href='#p-{esc(i)}'>{name}</a> " if i in linkable else f"<span class='chip'>{name}</span> "

    css_app = css("light").replace("<style>", "").replace("</style>", "")
    # css() enthält :root mit hellen Farben; dunkle Farben kommen aus page_css (später definiert, gewinnt)
    out = ["<!DOCTYPE html><html lang='de'><head><meta charset='utf-8'>",
           "<meta name='viewport' content='width=device-width,initial-scale=1,viewport-fit=cover'>",
           "<title>Roadtrip Winter 2026/27 (offline)</title><style>", css_app, page_css(), "</style></head><body><main>",
           f"<p class='eyebrow'>USA-Roadtrip Winter 2026/27 • offline • Stand {esc(trip.frame.get('stand', ''))} • ab {fmt_date(today)}</p>",
           "<h1>Las Vegas bis San Francisco</h1>",
           "<p class='lede'>Alle Optionen, Stellplätze und Ideen ohne Netz. Die Karte ist eine Übersicht: Tipp auf einen "
           "Pin springt zur Beschreibung. Links zu Websites und Google Maps brauchen Netz. Verfügbarkeiten sind ein "
           "Schnappschuss vom Zeitpunkt des Exports. (S) heißt: unsicher oder ändert sich oft, kurz vorher auf der offiziellen Seite nachsehen.</p>",
           "<nav class='toc'><a href='#karte'>Karte</a><a href='#tage'>Tage</a><a href='#naechte'>Stellplätze</a>"
           "<a href='#joker'>Joker</a><a href='#orte'>Alle Orte</a><a href='#costco'>Costco</a><a href='#buchen'>Buchen</a><a href='#infos'>Infos</a></nav>"]

    out.append("<h2 id='karte'>Karte</h2>")
    out.append(svg_map(trip, shown + cos_all))
    out.append("<div class='legend'><span><i style='background:var(--c1)'></i>Vegas und Canyons</span>"
               "<span><i style='background:var(--c2)'></i>Grand Canyon und Wüste</span>"
               "<span><i style='background:var(--c3)'></i>Los Angeles</span>"
               "<span><i style='background:var(--c4)'></i>Küste und SF</span>"
               "<span><i style='background:var(--joker)'></i>Joker</span>"
               "<span>Dreieck = Stellplatz, Punkt = Aktivität, Ring = Aussicht</span>"
               "<span><i class='costco'></i>Costco</span><span><i class='costco gas'></i>Costco mit Tankstelle</span></div>")
    out.append("<p class='hint'>Die Übersicht ist klein. Darunter vier Ausschnitte mit größeren Pins. Die Küstenlinie ist grob gezeichnet, Pins direkt an der Küste können im Meer liegen.</p>")
    for lab, box in INSETS:
        out.append(f"<p class='maplab'>{esc(lab)}</p>")
        out.append(svg_map(trip, shown + cos_all, box, lab))

    out.append("<h2 id='tage'>Tage</h2>")
    for v in vs:
        out.append(f"<details><summary>Variante {esc(v['name'])}</summary>{md_block(v.get('summary'))}</details>")
    for d in upcoming:
        date = d["date"]
        out.append(f"<details id='d-{date}'><summary>{fmt_date(date)} • {esc(d.get('title', ''))}</summary>")
        out.append(f"<p>{sun_line(trip, date)}</p>")
        for f in trip.frame.get("fixed") or []:
            if f["date"] == date:
                out.append(f"<div class='fixed'>Fest: {esc(f['text'])}</div>")
        for v in (vs if trip.variants_differ(date) else vs[:1]):
            vd = trip.variant_day(v["id"], date)
            if vd:
                dtx = trip.drive_text(v["id"], date)
                drive = f" • {esc(dtx)}" if dtx else ""
                night = f" • Nacht: {esc(vd['night'])}" if vd.get("night") else ""
                vname = esc(v['name']) if trip.variants_differ(date) else "Plan"
                out.append(f"<div class='card'><p class='eyebrow'>{vname}{drive}{night}</p>"
                           f"<h4>{esc(vd.get('title', ''))}</h4>{md_block(vd.get('text'))}"
                           + "".join(chip(i) for i in vd.get("places") or []) + "</div>")
        for di in trip.ideas_for(date):
            opts = "".join(
                f"<div class='opt'><b class='l'>{esc(o.get('label', ''))}</b> {md_inline(o.get('text'))} "
                + "".join(chip(i) for i in o.get("place_ids") or []) + "</div>"
                for o in di.get("options") or [])
            out.append(f"<div class='card'><h4>{esc(di.get('title', ''))}</h4>{opts}</div>")
        nights = trip.nights_for(date)
        if nights:
            out.append("<h3>Nacht</h3>")
            for n in trip.night_notes(date):
                out.append(f"<p class='lede'>{md_inline(n)}</p>")
            out.append("<div class='chips'>" + "".join(chip(o["place"]["id"]) for o in nights) + "</div>")
        out.append("</details>")
    past = trip.past_days(today)
    if past:
        out.append(f"<details><summary>Rückblick ({len(past)} Tage)</summary>")
        for d in past:
            out.append(f"<p class='eyebrow'>{fmt_date(d['date'])} • {esc(d.get('title', ''))}</p>{md_block(d.get('recap'))}")
        out.append("</details>")

    out.append("<h2 id='naechte'>Stellplätze je Nacht</h2>")
    nights_dates = sorted({d for d in (trip.plan.get("nights") or {})} |
                          {d["date"] for v in vs for d in v.get("days", []) if d.get("night_options")})
    for date in [n for n in nights_dates if n >= today]:
        opts = trip.nights_for(date)
        if not opts:
            continue
        out.append(f"<details><summary>Nacht {fmt_date(date)} ({len(opts)} Optionen)</summary>")
        for o in opts:
            out.append(place_card(trip, o["place"], date=date, compact=True))
        out.append("</details>")

    out.append("<h2 id='joker'>Joker</h2>")
    gone = [j for j in trip.jokers() if trip.joker_state(j, today) != "aktiv"]
    if gone:
        out.append("<p class='hint'>Verworfen oder vorbei: " + ", ".join(
            esc(j.get("title", "")) + (f" ({esc(j['status_note'])})" if j.get("status_note") else "") for j in gone) + "</p>")
    for j in [j for j in trip.jokers() if trip.joker_state(j, today) == "aktiv"]:
        steps = "".join(f"<div class='opt'><b class='l'>{fmt_date(s['date']) if s.get('date') else ''}</b> "
                        f"{md_inline(s.get('text'))}</div>" for s in j.get("steps") or [])
        out.append(f"<details><summary>{esc(j.get('title', ''))}</summary>"
                   f"{('<p class=meta>Tausch: ' + esc(j['swap']) + '</p>') if j.get('swap') else ''}"
                   f"{md_block(j.get('text'))}{steps}</details>")

    out.append("<h2 id='orte'>Alle Orte</h2><p class='lede'>Nach Region. Zurück zur <a href='#karte'>Karte</a>.</p>")
    regions = []
    for p in shown:
        if p.get("region") not in regions:
            regions.append(p.get("region"))
    regions.sort(key=lambda r: (trip.regions.get(r, {}).get("part", 0) or 9, r))
    for r in regions:
        out.append(f"<h3 id='r-{esc(r)}'>{esc(trip.region_name(r))}</h3>")
        for p in [x for x in shown if x.get("region") == r]:
            out.append(place_card(trip, p, anchor=True))
            out.append("<p class='top'><a href='#karte'>zur Karte</a> • <a href='#tage'>zu den Tagen</a></p>")

    cos = cos_all
    if cos:
        out.append("<h2 id='costco'>Costco an der Strecke</h2>")
        hint = (trip.general.get("costco_hint") or "").strip()
        if hint:
            out.append(f"<div class='warn'>{md_inline(hint)} Alles zur Mitgliedschaft unter <a href='#infos'>Infos</a>.</div>")
        first = lambda p: (str(((p.get("costco") or {}).get("route_dates") or ["9999"])[0]), p.get("name", ""))  # noqa: E731
        groups = {}
        for p in sorted(cos, key=first):
            groups.setdefault(trip.region_name(p.get("region", "")), []).append(p)
        for name, lst in groups.items():
            n_gas = sum(1 for p in lst if (p.get("costco") or {}).get("gas"))
            out.append(f"<h3>{esc(name)} ({len(lst)}, davon {n_gas} mit Tankstelle)</h3>")
            for p in lst:
                out.append(place_card(trip, p, anchor=True))
            out.append("<p class='top'><a href='#karte'>zur Karte</a> • <a href='#costco'>zum Anfang Costco</a></p>")

    out.append("<h2 id='buchen'>Buchen und erledigen</h2>")
    for i, u in enumerate(trip.bookings(done=False), 1):
        link = f" <a href='#p-{esc(u['place_id'])}'>Details</a>" if u.get("place_id") in linkable else ""
        out.append(f"<div class='card'><h4>{i}. {esc(u.get('title', ''))}</h4>{md_block(u.get('text'))}{link}</div>")
    for c in [c for c in trip.general.get("checklist") or [] if not c.get("done")]:
        out.append(f"<details><summary>{esc(c.get('title', ''))}</summary>{md_block(c.get('text'))}</details>")
    done = trip.bookings(done=True)
    if done:
        out.append("<details><summary>Erledigt oder gestrichen</summary>" + "".join(
            f"<p><b>{esc(u.get('title', ''))}</b> {md_inline(u.get('short') or '')}</p>" for u in done) + "</details>")

    out.append("<h2 id='infos'>Infos</h2>")
    for s in [s for s in trip.general.get("status") or [] if not s.get("resolved")]:
        out.append(warning_html(s))
    for s in trip.general.get("info_sections") or []:
        out.append(f"<details><summary>{esc(s.get('title', ''))}</summary>{md_block(s.get('text'))}</details>")
    out.append("<details><summary>Warnungen nach Region</summary>" + "".join(
        f"<p class='eyebrow'>{esc(trip.region_name(w.get('region', '')))}</p>{warning_html(w)}"
        for w in trip.plan.get("warnings") or [] if w.get("region") in regs) + "</details>")
    out.append("</main></body></html>")
    dist = ROOT / "dist"
    dist.mkdir(exist_ok=True)
    f = dist / "roadtrip-offline.html"
    f.write_text("".join(out), encoding="utf-8")
    print(f"{f} ({f.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
