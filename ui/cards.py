"""HTML-Bausteine (für Streamlit und für die Offline-Datei gleichermaßen)."""
from __future__ import annotations

import html
import re

from .data import CAMP_TYPE_LABEL, FIT_LABEL, KIND_LABEL, STATUS_LABEL, Trip, fmt_date, is_costco

esc = html.escape


def md_inline(text: str | None) -> str:
    """Sehr kleines Markdown: **fett** wird normal, Links [x](y), Zeilenumbrüche."""
    if not text:
        return ""
    t = esc(str(text))
    t = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2" target="_blank" rel="noopener">\1</a>', t)
    t = re.sub(r"\*\*([^*]+)\*\*", r"\1", t)
    return t.replace("\n", "<br>")


def md_block(text: str | None) -> str:
    """Absätze und einfache Listen (- / *)."""
    if not text:
        return ""
    out, items = [], []
    for line in str(text).splitlines():
        s = line.strip()
        if re.match(r"^[-*•] ", s):
            items.append(f"<li>{md_inline(s[2:])}</li>")
            continue
        if items:
            out.append("<ul>" + "".join(items) + "</ul>")
            items = []
        if s.startswith("#"):
            out.append(f"<p><b>{md_inline(s.lstrip('# '))}</b></p>")
        elif s:
            out.append(f"<p>{md_inline(s)}</p>")
    if items:
        out.append("<ul>" + "".join(items) + "</ul>")
    return "".join(out)


def badges(p: dict, date: str | None = None, trip: Trip | None = None) -> str:
    b = []
    st = p.get("status")
    if st in STATUS_LABEL:
        b.append(f'<span class="b st-{esc(st)}">{esc(STATUS_LABEL[st])}</span>')
    b.append(f'<span class="b kind">{esc(KIND_LABEL.get(p.get("kind"), p.get("kind") or ""))}</span>')
    if p.get("kind") == "camp":
        if p.get("camp_type"):
            b.append(f'<span class="b">{esc(CAMP_TYPE_LABEL.get(p["camp_type"], p["camp_type"]))}</span>')
        fit = p.get("rv_fit") or "unklar"
        mx = f" (max {p['rv_max_ft']} ft)" if p.get("rv_max_ft") else ""
        b.append(f'<span class="b {esc(fit)}">C25 {esc(FIT_LABEL.get(fit, fit))}{esc(mx)}</span>')
        if has_power(p):
            b.append('<span class="b">Strom</span>')
        if p.get("showers"):
            b.append('<span class="b">Duschen</span>')
        if p.get("booking") == "fcfs":
            b.append('<span class="b">ohne Reservierung</span>')
    if is_costco(p):
        co = p.get("costco") or {}
        b.append('<span class="b costco">Costco</span>')
        if co.get("gas"):
            b.append('<span class="b ok">Tankstelle</span>')
        elif co.get("gas") is False:
            b.append('<span class="b">ohne Tankstelle</span>')
        prop = str(co.get("propane") or "").lower()
        if prop and "nicht" not in prop and prop not in ("keins", "nein", "keine"):
            b.append('<span class="b">Propan</span>')
    if p.get("booking_needed") and p.get("kind") != "camp":
        b.append('<span class="b">vorher buchen</span>')
    if p.get("uncertain"):
        b.append('<span class="b s">(S) prüfen</span>')
    if date and trip:
        why = trip.is_closed(p, date)
        if why:
            b.append(f'<span class="b closed">{esc(why)}</span>')
    return '<div class="badges">' + "".join(b) + "</div>"


def has_power(p: dict) -> bool:
    h = str(p.get("hookups") or "").lower()
    return bool(h) and h not in ("keine", "nein", "none") and not h.startswith("keine")


def camp_line(p: dict) -> str:
    """Eine Zeile mit dem, was bei einer Nacht zählt: Preis, Strom, Duschen."""
    if p.get("kind") != "camp":
        return ""
    yn = {True: "ja", False: "nein"}
    parts = []
    if p.get("price"):
        parts.append(f"Preis {md_inline(str(p['price']))}")
    parts.append("Strom " + ("ja" if has_power(p) else "nein" if p.get("hookups") else "unklar"))
    parts.append("Duschen " + yn.get(p.get("showers"), "unklar"))
    return f'<p class="meta campline">{" • ".join(parts)}</p>'


def status_note(p: dict) -> str:
    if not p.get("status_note"):
        return ""
    return f'<p class="stnote st-{esc(p.get("status") or "")}">{md_inline(p["status_note"])}</p>'


def links(p: dict) -> str:
    a = []
    if p.get("booking_url"):
        a.append(f'<a class="primary" href="{esc(p["booking_url"])}" target="_blank" rel="noopener">Buchen</a>')
    if p.get("url"):
        a.append(f'<a href="{esc(p["url"])}" target="_blank" rel="noopener">Website</a>')
    if p.get("maps_url"):
        a.append(f'<a href="{esc(p["maps_url"])}" target="_blank" rel="noopener">Google Maps</a>')
    if p.get("phone"):
        tel = re.sub(r"[^\d+]", "", str(p["phone"]))
        a.append(f'<a href="tel:{esc(tel)}">Anrufen</a>')
    return '<div class="links">' + "".join(a) + "</div>" if a else ""


FACT_KEYS = [
    ("town", "Ort"), ("price", "Preis"), ("cost", "Kosten"), ("hookups", "Anschlüsse"), ("season", "Saison"),
    ("duration", "Dauer"), ("distance_km", "Strecke"), ("elevation_m", "Höhenmeter"), ("best_time", "Beste Zeit"),
    ("phone", "Telefon"),
]


def facts(p: dict) -> str:
    rows = []
    for k, label in FACT_KEYS:
        v = p.get(k)
        if v in (None, "", []):
            continue
        if k == "distance_km":
            v = f"{v} km"
        if k == "elevation_m":
            v = f"{v} Hm"
        rows.append(f"<dt>{label}</dt><dd>{md_inline(v)}</dd>")
    if p.get("kind") == "camp":
        yn = {True: "ja", False: "nein", None: "unklar"}
        rows.append(f"<dt>Wasser</dt><dd>{yn.get(p.get('water'), 'unklar')}</dd>")
        rows.append(f"<dt>Entsorgung</dt><dd>{yn.get(p.get('dump'), 'unklar')}</dd>")
        if p.get("showers") is not None:
            rows.append(f"<dt>Duschen</dt><dd>{yn.get(p.get('showers'), 'unklar')}</dd>")
    rows += costco_rows(p)
    return '<dl class="facts">' + "".join(rows) + "</dl>" if rows else ""


def costco_rows(p: dict) -> list[str]:
    co = p.get("costco") or {}
    if not is_costco(p) or not co:
        return []
    rows = []
    gas = {True: "ja", False: "nein", None: "unklar"}.get(co.get("gas"), "unklar")
    if co.get("gas") and co.get("gas_hours"):
        gas += f", {co['gas_hours']}"
    km = co.get("route_km")
    dates = ", ".join(fmt_date(str(d)) for d in co.get("route_dates") or [])
    route = (f"{str(km).replace('.', ',')} km Luftlinie" if km is not None else "") + (f", Etappe {dates}" if dates else "")
    for label, v in (("Adresse", co.get("address")), ("Laden", co.get("hours")), ("Tankstelle", gas),
                     ("Propan", co.get("propane") or "unklar"), ("Zur Route", route),
                     ("Filiale Nr.", co.get("number"))):
        if v not in (None, "", []):
            rows.append(f"<dt>{label}</dt><dd>{md_inline(str(v))}</dd>")
    return rows


def avail_html(trip: Trip, p: dict, only_date: str | None = None) -> str:
    a = trip.availability(p["id"])
    if not a:
        if p.get("kind") == "camp" and p.get("booking") in ("recreation.gov", "reservecalifornia"):
            return '<div class="avail">Verfügbarkeit: nicht geprüft</div>'
        return ""
    if a.get("status") != "geprüft":
        return f'<div class="avail">Verfügbarkeit: nicht geprüft ({esc(a.get("checked_at", ""))})</div>'
    parts = []
    for d, n in sorted((a.get("nights") or {}).items()):
        if only_date and d != only_date:
            continue
        if a["system"] == "recreation.gov":
            if n.get("frei"):
                s = f'<span class="free">{n["frei"]} frei</span>'
                if n.get("frei_strom"):
                    s += f' ({n["frei_strom"]} mit Strom)'
            elif n.get("fcfs"):
                s = f'<span class="free">{n["fcfs"]} ohne Reservierung</span>'
            else:
                s = '<span class="full">voll</span>'
        else:
            s = ('<span class="free">frei</span>' if n.get("frei") else '<span class="full">voll</span>')
        parts.append(f"{fmt_date(d)} {s}")
    if not parts:
        return ""
    return (f'<div class="avail">Plätze für ≥{trip.avail.get("min_length_ft", 26)} ft: ' + " • ".join(parts)
            + f'<br><span class="meta">geprüft {esc(a.get("checked_at", ""))}, ändert sich laufend</span></div>')


def place_card(trip: Trip, p: dict, date: str | None = None, compact: bool = False,
               extra: str = "", anchor: bool = False) -> str:
    part = trip.part_of(p)
    head = f'<p class="eyebrow">{esc(trip.region_name(p.get("region", "")))}</p>'
    aid = f' id="p-{esc(p["id"])}"' if anchor else ""
    drop = " dropped" if p.get("status") in ("gestrichen", "geschlossen") else ""
    body = [f'<div class="card p{part}{drop}"{aid}>', head, f'<h4>{esc(p.get("name", p["id"]))}</h4>',
            badges(p, date, trip)]
    body.append(status_note(p))
    body.append(camp_line(p))
    if p.get("summary"):
        body.append(f'<p class="sum">{md_inline(p["summary"])}</p>')
    if extra:
        body.append(extra)
    if not compact:
        if p.get("details"):
            body.append(f'<div class="det">{md_block(p["details"])}</div>')
        body.append(facts(p))
    elif is_costco(p):
        # Auch kompakt (Heute, Tage, Listen): Zeiten, Feiertage und Adresse, die braucht man unterwegs
        rows = costco_rows(p)
        if p.get("season"):
            rows.append(f"<dt>Feiertage</dt><dd>{md_inline(p['season'])}</dd>")
        body.append('<dl class="facts">' + "".join(rows) + "</dl>" if rows else "")
    body.append(avail_html(trip, p, only_date=date if compact else None))
    if p.get("uncertain") and p.get("uncertain_note"):
        body.append(f'<p class="note">(S) {md_inline(p["uncertain_note"])}</p>')
    body.append(links(p))
    if not compact and p.get("sources"):
        srcs = " • ".join(f'<a href="{esc(s)}" target="_blank" rel="noopener">{esc(_short(s))}</a>'
                          for s in p["sources"][:4])
        body.append(f'<p class="src">Quellen: {srcs}</p>')
    body.append("</div>")
    return "".join(body)


def _short(url: str) -> str:
    u = re.sub(r"^https?://(www\.)?", "", url)
    return u if len(u) < 48 else u[:45] + "…"


def sun_line(trip: Trip, date: str) -> str:
    a = trip.astro_by_date.get(date)
    if not a:
        return ""
    moon = a.get("moon_text", "")
    mr = f", Mond auf {a['moonrise']}" if a.get("moonrise") else ""
    ms = f", unter {a['moonset']}" if a.get("moonset") else ""
    return (f'<span class="sun">Hell {a["dawn"]} • Sonne {a["sunrise"]}–{a["sunset"]} • dunkel {a["dusk"]}'
            f' • {esc(moon)}{mr}{ms}</span>')


def warning_html(w: dict) -> str:
    sev = w.get("severity", "")
    src = f' <a href="{esc(w["source"])}" target="_blank" rel="noopener">Quelle</a>' if w.get("source") else ""
    title = f"{esc(w['topic'])}: " if w.get("topic") else ""
    return f'<div class="warn {esc(sev)}">{title}{md_inline(w.get("text"))}{src}</div>'
