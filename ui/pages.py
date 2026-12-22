"""Die Seiten der Streamlit-App."""
from __future__ import annotations

import datetime as dt
from zoneinfo import ZoneInfo

import streamlit as st
from streamlit_folium import st_folium

from .cards import esc, md_block, md_inline, place_card, sun_line, warning_html
from .data import CAMP_TYPE_LABEL, GROUPS, KIND_LABEL, Trip, fmt_date, in_groups, is_costco, is_dropped
from .mapview import build_map, nearest


def theme() -> str:
    try:
        return st.context.theme.type or "light"
    except Exception:  # noqa: BLE001
        return "light"


def html(s: str):
    st.markdown(s, unsafe_allow_html=True)


def variant_picker(trip: Trip, key: str) -> str | None:
    vs = trip.variants.get("variants") or []
    if not vs:
        return None
    ids = [v["id"] for v in vs]
    names = {v["id"]: v["name"] for v in vs}
    cur = st.session_state.get("variant", ids[0])
    if cur not in ids:
        cur = ids[0]
    val = st.segmented_control("Routenvariante", ids, format_func=lambda i: names[i], default=cur, key=key)
    val = val or cur
    st.session_state["variant"] = val
    return val


def current_variant(trip: Trip) -> str | None:
    """Zuletzt gewählte Variante, sonst die erste."""
    ids = [v["id"] for v in trip.variants.get("variants") or []]
    cur = st.session_state.get("variant")
    return cur if cur in ids else (ids[0] if ids else None)


def trip_today(trip: Trip) -> str:
    """Heutiger Reisetag; zum Testen mit ?heute=YYYY-MM-DD in der Adresse."""
    try:
        ov = st.query_params.get("heute")
    except Exception:  # noqa: BLE001
        ov = None
    return trip.today(ov)


def open_points_html(trip: Trip, limit: int = 6) -> str:
    """Kurze Liste der offenen Buchungen und Risiken (aus booking_priority, status offen)."""
    items = trip.bookings(done=False)[:limit]
    if not items:
        return ""
    lis = "".join(f'<li><b>{esc(u.get("title", ""))}</b> {md_inline(u.get("short") or "")}</li>' for u in items)
    return (f'<div class="card todo"><p class="eyebrow">Offen</p><ul>{lis}</ul>'
            f'<p class="meta"><a href="buchen" target="_self">Alles unter Buchen</a></p></div>')


def recap_html(trip: Trip, today: str) -> str:
    out = []
    for d in trip.past_days(today):
        r = d.get("recap") or ""
        out.append(f'<div class="recap"><p class="eyebrow">{fmt_date(d["date"])} • {esc(d.get("title", ""))}</p>'
                   f'{md_block(r)}</div>')
    return "".join(out)


def costco_hint(trip: Trip) -> str:
    """Kurzer Hinweis zur Mitgliedschaft, Text aus general.costco_hint, Details unter Infos."""
    t = (trip.general.get("costco_hint") or "").strip()
    if not t:
        return ""
    return (f'<div class="warn">{md_inline(t)} <a href="infos" target="_self">Mehr unter Infos</a></div>')


# --------------------------------------------------------------------------- Heute
def page_today(trip: Trip):
    today = trip_today(trip)
    dates = [d["date"] for d in trip.upcoming_days(today)]
    html('<p class="eyebrow">USA-Roadtrip Winter 2026/27</p>')
    st.title("Heute")
    html(open_points_html(trip))
    if st.session_state.get("today_day") not in dates:
        st.session_state["today_day"] = trip_today(trip)

    def _shift(n):
        i = dates.index(st.session_state["today_day"]) + n
        st.session_state["today_day"] = dates[max(0, min(len(dates) - 1, i))]

    def _label(d):
        day = trip.day_by_date.get(d, {})
        return f"{fmt_date(d)}  {day.get('title', '')}"

    date = st.selectbox("Tag", dates, format_func=_label, key="today_day")
    with st.container(horizontal=True, gap="small"):
        st.button("Vortag", icon=":material/chevron_left:", on_click=_shift, args=(-1,),
                  disabled=date == dates[0], key="prev_day")
        st.button("Nächster Tag", icon=":material/chevron_right:", icon_position="right", on_click=_shift,
                  args=(1,), disabled=date == dates[-1], key="next_day")
    vid = variant_picker(trip, "v_today") if trip.variants_differ(date) else current_variant(trip)
    render_day(trip, date, vid, with_map=True)


def render_day(trip: Trip, date: str, vid: str | None, with_map: bool = False):
    day = trip.day_by_date.get(date, {})
    vday = trip.variant_day(vid, date) if vid else None
    title = (vday or {}).get("title") or day.get("title", "")
    part = day.get("part", 0)
    html(f'<div class="card p{part}"><p class="eyebrow">{fmt_date(date, True)} • '
         f'{esc(trip.region_name(day.get("base", "")))}</p><h4 style="font-size:1.25rem">{esc(title)}</h4>'
         f'{sun_line(trip, date)}</div>')
    for f in trip.frame.get("fixed") or []:
        if f["date"] == date:
            html(f'<div class="fixed">Fest: {esc(f["text"])}</div>')
    if vday:
        dt_ = trip.drive_text(vid, date)
        drive = f'<p class="meta">{esc(dt_)}</p>' if dt_ else ""
        night = f'<p class="meta">Nacht: {esc(vday["night"])}</p>' if vday.get("night") else ""
        drive += night
        html(f'<div class="card">{drive}{md_block(vday.get("text"))}</div>')

    # Programm-Optionen
    ideas = trip.ideas_for(date)
    vplaces = [trip.by_id[i] for i in (vday or {}).get("places", []) if i in trip.by_id
               and not is_dropped(trip.by_id[i])]
    if ideas or vplaces:
        st.subheader("Optionen für den Tag")
    for di in ideas:
        opts = []
        for o in di.get("options") or []:
            chips = "".join(
                f'<span class="chip">{esc(trip.by_id[pid]["name"])}</span>'
                for pid in (o.get("place_ids") or []) if pid in trip.by_id and not is_dropped(trip.by_id[pid]))
            opts.append(f'<div class="opt"><b class="l">{esc(o.get("label", ""))}</b> '
                        f'{md_inline(o.get("text"))}<div class="chips">{chips}</div></div>')
        html(f'<div class="card"><p class="eyebrow">{esc(trip.region_name(di.get("region", "")))}</p>'
             f'<h4>{esc(di.get("title", ""))}</h4>{"".join(opts)}</div>')
    ids_in_ideas = {pid for di in ideas for o in di.get("options") or [] for pid in o.get("place_ids") or []}
    detail_ids = list(dict.fromkeys([p["id"] for p in vplaces] + [i for i in ids_in_ideas if i in trip.by_id
                                                                   and not is_dropped(trip.by_id[i])]))
    if detail_ids:
        with st.expander(f"Alle Orte des Tages im Detail ({len(detail_ids)})"):
            for pid in detail_ids:
                html(place_card(trip, trip.by_id[pid], date=date))

    # Nacht
    if day.get("rv") or date == "2027-01-01" or date in (trip.plan.get("nights") or {}):
        nights = trip.nights_for(date, vid)
        st.subheader(f"Nacht {fmt_date(date)}")
        for n in trip.night_notes(date):
            html(f'<p class="lede">{md_inline(n)}</p>')
        if not nights:
            st.caption("Noch keine Stellplätze erfasst.")
        for o in nights:
            html(place_card(trip, o["place"], date=date, compact=True))

    cos = trip.costcos(date)
    if cos:
        with st.expander(f"Costco an der Strecke ({len(cos)})"):
            html(costco_hint(trip))
            for p in cos:
                html(place_card(trip, p, date=date, compact=True))

    ws = [w for w in trip.warnings_for(day.get("base")) if w]
    if ws:
        with st.expander(f"Hinweise für {trip.region_name(day.get('base', ''))} ({len(ws)})"):
            for w in ws:
                html(warning_html(w))

    if with_map:
        ids = trip.places_for_date(date)
        pl = [trip.by_id[i] for i in ids if not is_dropped(trip.by_id[i])]
        if pl:
            st.subheader("Karte des Tages")
            m = build_map(trip, pl, theme(), route_variant=None, height=360)
            st_folium(m, height=360, use_container_width=True, returned_objects=[], key=f"daymap-{date}")


# --------------------------------------------------------------------------- Karte
def page_map(trip: Trip):
    html('<p class="eyebrow">Alle Orte, Stellplätze und Ideen</p>')
    st.title("Karte")
    c1, c2 = st.columns([1, 1])
    with c1:
        groups = st.pills("Was", list(GROUPS), selection_mode="multi",
                          default=["Stellplätze", "Aktivitäten", "Aussicht"], key="m_groups")
    with c2:
        today = trip_today(trip)
        dates = ["ab-heute", "alle"] + [d["date"] for d in trip.upcoming_days(today)]
        labels = {"ab-heute": "ab heute", "alle": "alle Tage, auch vergangene"}
        date = st.selectbox("Tag", dates, format_func=lambda d: labels.get(d) or fmt_date(d), key="m_date")
    with st.expander("Weitere Filter"):
        regions = sorted({p.get("region") for p in trip.places if p.get("region")},
                         key=lambda r: (trip.regions.get(r, {}).get("part", 9), r))
        sel_regions = st.multiselect("Regionen", regions, format_func=trip.region_name, key="m_regions")
        only_fit = st.toggle("Nur Stellplätze, auf die ein C25 passt", value=False, key="m_fit")
        show_jokers = st.toggle("Joker und Extra-Ideen zeigen", value=True, key="m_jokers")
        only_gas = st.toggle("Costco: nur Filialen mit Tankstelle", value=False, key="m_costco_gas")
        vid = variant_picker(trip, "v_map")
        show_route = st.toggle("Route der Variante zeigen", value=True, key="m_route")
    pl = []
    if date == "alle":
        day_ids = None
    elif date == "ab-heute":
        up = [d["date"] for d in trip.upcoming_days(today)]
        regs = trip.upcoming_regions(today)
        day_ids = set().union(*(trip.places_for_date(d) for d in up)) if up else set()
        day_ids |= {p["id"] for d in up for p in trip.costcos(d)}
        day_ids |= {p["id"] for p in trip.places if p.get("region") in regs and not is_costco(p)}
    else:
        day_ids = trip.places_for_date(date) | {p["id"] for p in trip.costcos(date)}
    for p in trip.places:
        if not in_groups(p, groups):
            continue
        if day_ids is not None and p["id"] not in day_ids:
            continue
        if date != "alle" and is_dropped(p):
            continue
        if only_gas and is_costco(p) and not (p.get("costco") or {}).get("gas"):
            continue
        if sel_regions and p.get("region") not in sel_regions:
            continue
        if only_fit and p.get("kind") == "camp" and p.get("rv_fit") not in ("ok", "knapp"):
            continue
        if not show_jokers and trip.part_of(p) == 0:
            continue
        pl.append(p)
    html('<div class="legend"><span><i style="background:var(--c1)"></i>Vegas und Canyons</span>'
         '<span><i style="background:var(--c2)"></i>Grand Canyon und Wüste</span>'
         '<span><i style="background:var(--c3)"></i>Los Angeles</span>'
         '<span><i style="background:var(--c4)"></i>Küste und SF</span>'
         '<span><i style="background:var(--joker)"></i>Joker</span>'
         '<span>Dreieck = Stellplatz, Punkt = Aktivität, Ring = Aussicht</span>'
         '<span><i class="costco"></i>Costco</span><span><i class="costco gas"></i>Costco mit Tankstelle</span></div>')
    if "Costco" in (groups or []):
        html(costco_hint(trip))
    st.caption(f"{len(pl)} Orte auf der Karte. Tippt auf einen Pin für die Kurzinfo, darunter erscheinen alle Details.")
    m = build_map(trip, pl, theme(), route_variant=vid if show_route else None)
    out = st_folium(m, height=420, use_container_width=True, returned_objects=["last_object_clicked"],
                    key="mainmap")
    clicked = (out or {}).get("last_object_clicked")
    if clicked:
        p = nearest(pl, clicked.get("lat"), clicked.get("lng"))
        if p:
            st.session_state["map_sel"] = p["id"]
    sel = st.session_state.get("map_sel")
    if sel and sel in trip.by_id:
        html(place_card(trip, trip.by_id[sel]))
    with st.expander("Liste der angezeigten Orte"):
        for p in sorted(pl, key=lambda x: (trip.part_of(x) or 9, x.get("region", ""), x.get("name", ""))):
            html(place_card(trip, p, compact=True))


# --------------------------------------------------------------------------- Tage
def page_days(trip: Trip):
    today = trip_today(trip)
    upcoming = trip.upcoming_days(today)
    html(f'<p class="eyebrow">ab {fmt_date(today)} bis 4.1.2027</p>')
    st.title("Tage")
    if any(trip.variants_differ(d["date"]) for d in upcoming):
        vid = variant_picker(trip, "v_days")
        v = next((x for x in trip.variants.get("variants") or [] if x["id"] == vid), None)
        if v:
            html(f'<div class="card">{md_block(v.get("summary"))}</div>')
    else:
        vid = current_variant(trip)
    for d in upcoming:
        date = d["date"]
        vday = trip.variant_day(vid, date) if vid else None
        title = (vday or {}).get("title") or d.get("title")
        night = (vday or {}).get("night") or ""
        label = f"{fmt_date(date)}\u00a0•\u00a0{title}" + (f"\u00a0•\u00a0Nacht: {night}" if night else "")
        with st.expander(label, expanded=False):
            render_day(trip, date, vid, with_map=False)
    past = trip.past_days(today)
    if past:
        with st.expander(f"Rückblick ({len(past)} Tage)"):
            html(recap_html(trip, today))


# --------------------------------------------------------------------------- Stellplätze
def page_camps(trip: Trip):
    html('<p class="eyebrow">Mehrere Optionen je Nacht, mit Verfügbarkeit</p>')
    st.title("Stellplätze")
    st.caption("(S) heißt: unsicher oder ändert sich oft. Kurz vorher auf der offiziellen Seite oder beim Ranger nachsehen.")
    today = trip_today(trip)
    nights = [d["date"] for d in trip.days if d.get("rv")] + ["2027-01-01"]
    nights = [n for n in sorted(set(nights) - {"2027-01-02"}) if n >= today] or [today]
    date = st.selectbox("Nacht", nights, format_func=lambda d: f"Nacht {fmt_date(d)}",
                        index=nights.index(trip_today(trip)) if trip_today(trip) in nights else 0, key="c_date")
    types = sorted({p.get("camp_type") for p in trip.places if p.get("kind") == "camp" and p.get("camp_type")})
    sel = st.pills("Art", types, selection_mode="multi", format_func=lambda t: CAMP_TYPE_LABEL.get(t, t),
                   key="c_types")
    only_fit = st.toggle("Nur wo ein C25 passt oder knapp passt", value=True, key="c_fit")
    for n in trip.night_notes(date):
        html(f'<p class="lede">{md_inline(n)}</p>')
    opts = trip.nights_for(date, current_variant(trip))
    shown = 0
    for o in opts:
        p = o["place"]
        if p.get("kind") != "camp":
            continue
        if sel and p.get("camp_type") not in sel:
            continue
        if only_fit and p.get("rv_fit") == "nein":
            continue
        shown += 1
        html(place_card(trip, p, date=date))
    if not shown:
        st.info("Für diese Auswahl gibt es keine Stellplätze. Filter lockern.")
    with st.expander("Alle Stellplätze der restlichen Strecke als Liste"):
        regs = trip.upcoming_regions(today)
        camps = [p for p in trip.places if p.get("kind") == "camp" and p.get("region") in regs and not is_dropped(p)]
        for p in sorted(camps, key=lambda x: (trip.part_of(x) or 9, x.get("region", ""), x.get("name", ""))):
            html(place_card(trip, p, compact=True))


# --------------------------------------------------------------------------- Ideen & Joker
def joker_html(trip: Trip, j: dict, short: bool = False) -> str:
    if short:
        why = j.get("status_note") or "Die Tage sind vorbei."
        return f'<div class="card p0"><h4>{esc(j.get("title", ""))}</h4><p class="stnote st-gestrichen">{md_inline(why)}</p></div>'
    steps = "".join(f'<div class="opt"><b class="l">{fmt_date(s["date"]) if s.get("date") else ""}</b> '
                    f'{md_inline(s.get("text"))}</div>' for s in j.get("steps") or [])
    chips = "".join(f'<span class="chip">{esc(trip.by_id[p]["name"])}</span>'
                    for p in j.get("place_ids") or [] if p in trip.by_id)
    swap = f'<div class="swap"><b>Tausch:</b> {esc(j["swap"])}</div>' if j.get("swap") else ""
    return (f'<div class="card p0"><h4>{esc(j.get("title", ""))}</h4>{swap}{md_block(j.get("text"))}'
            f'{steps}<div class="chips">{chips}</div></div>')


def page_ideas(trip: Trip):
    html('<p class="eyebrow">Tauschgeschäfte und das ganze Menü</p>')
    st.title("Ideen und Joker")
    st.subheader("Joker")
    st.caption("Ein Joker bringt keine Zeit, er tauscht Inhalte über mehrere Tage.")
    today = trip_today(trip)
    active = [j for j in trip.jokers() if trip.joker_state(j, today) == "aktiv"]
    gone = [j for j in trip.jokers() if trip.joker_state(j, today) != "aktiv"]
    if not active:
        st.caption("Für die restliche Strecke gibt es gerade keinen Joker.")
    for j in active:
        html(joker_html(trip, j))
    if gone:
        with st.expander(f"Verworfen oder vorbei ({len(gone)})"):
            for j in gone:
                html(joker_html(trip, j, short=True))

    st.subheader("Alle Aktivitäten nach Region")
    tags = sorted({t for p in trip.places for t in (p.get("tags") or []) if t != "costco"})
    sel = st.pills("Stichwort", tags, selection_mode="multi", key="i_tags")
    regions = []
    for p in trip.places:
        if p.get("region") not in regions:
            regions.append(p.get("region"))
    regions.sort(key=lambda r: (trip.regions.get(r, {}).get("part", 0) or 9, r))
    regs_up = trip.upcoming_regions(today) | {"extra", "general"}

    def acts_of(r):
        return [p for p in trip.places if p.get("region") == r and p.get("kind") in ("activity", "tour", "viewpoint")
                and not is_dropped(p) and (not sel or set(sel) & set(p.get("tags") or []))]

    for r in [x for x in regions if x in regs_up]:
        acts = acts_of(r)
        if not acts:
            continue
        with st.expander(f"{trip.region_name(r)} ({len(acts)})"):
            for p in acts:
                html(place_card(trip, p))
    done_regs = [x for x in regions if x not in regs_up and acts_of(x)]
    if done_regs:
        st.caption("Schon besucht: " + ", ".join(trip.region_name(r) for r in done_regs) +
                   ". Die Orte stehen weiter auf der Karte unter „alle Tage“.")


# --------------------------------------------------------------------------- Buchen
def page_book(trip: Trip):
    html('<p class="eyebrow">Was jetzt zählt</p>')
    st.title("Buchen und erledigen")
    st.caption("(S) heißt: unsicher oder ändert sich oft. Kurz vorher auf der offiziellen Seite oder beim Ranger nachsehen.")
    urgent = trip.bookings(done=False)
    if urgent:
        st.subheader("Offen, nach Dringlichkeit")
        for i, u in enumerate(urgent, 1):
            p = trip.by_id.get(u.get("place_id")) if u.get("place_id") else None
            extra = f'<p class="sum"><b class="l">{i}. {esc(u.get("title", ""))}</b> {md_inline(u.get("text"))}</p>'
            if p:
                html(place_card(trip, p, compact=True, extra=extra))
            else:
                html(f'<div class="card">{extra}</div>')
    order = {"sofort": 0, "vor-abflug": 1, "unterwegs": 2}
    checks = sorted(trip.general.get("checklist") or [], key=lambda x: order.get(x.get("urgency"), 3))
    open_checks = [c for c in checks if not c.get("done")]
    if open_checks:
        st.subheader("Checkliste unterwegs")
    for c in open_checks:
        url = f'<div class="links"><a href="{esc(c["url"])}" target="_blank">Öffnen</a></div>' if c.get("url") else ""
        html(f'<div class="card"><p class="eyebrow">{esc(c.get("urgency", ""))}</p><h4>{esc(c.get("title", ""))}</h4>'
             f'{md_block(c.get("text"))}{url}</div>')
    done = trip.bookings(done=True)
    done_checks = [c for c in checks if c.get("done")]
    if done or done_checks:
        with st.expander(f"Erledigt oder gestrichen ({len(done) + len(done_checks)})"):
            for u in done:
                lab = "erledigt" if (u.get("status") or "") == "erledigt" else "gestrichen"
                html(f'<div class="card"><p class="eyebrow">{lab}</p><h4>{esc(u.get("title", ""))}</h4>'
                     f'{md_inline(u.get("short") or u.get("text"))}</div>')
            for c in done_checks:
                html(f'<div class="card"><p class="eyebrow">erledigt</p><h4>{esc(c.get("title", ""))}</h4></div>')
    st.caption("Abhaken geht in dieser App nicht, sie ist nur zum Ansehen.")


# --------------------------------------------------------------------------- Infos
def page_info(trip: Trip):
    html(f'<p class="eyebrow">Stand der Recherche {esc(trip.frame.get("stand", ""))}</p>')
    st.title("Infos")
    st.caption("(S) heißt: unsicher oder ändert sich oft. Kurz vorher auf der offiziellen Seite oder beim Ranger nachsehen.")
    st.subheader("Aktuelle Lage")
    for s in trip.general.get("status") or []:
        if not s.get("resolved"):
            html(warning_html(s))
    r = trip.general.get("rental") or {}
    if r:
        st.subheader("Wohnmobil")
        if r.get("vendor"):
            txt = [f"<p>{md_inline(str(r['vendor']))}</p>"]
        else:
            txt = [f"Vermutung: {esc(str(r.get('vendor_guess', '')))} (Sicherheit {esc(str(r.get('confidence', '')))})."]
        veh = r.get("vehicle") or {}
        if isinstance(veh, dict):
            txt.append("<dl class='facts'>" + "".join(f"<dt>{esc(str(k))}</dt><dd>{md_inline(str(v))}</dd>"
                                                       for k, v in veh.items()) + "</dl>")
        rules = r.get("rules") or []
        if rules:
            txt.append("<ul>" + "".join(f"<li>{md_inline(x if isinstance(x, str) else x.get('text', ''))}</li>"
                                        for x in rules) + "</ul>")
        html('<div class="card">' + "".join(txt) + "</div>")
        for sid in r.get("stations") or []:
            if sid in trip.by_id:
                html(place_card(trip, trip.by_id[sid]))
    for s in trip.general.get("info_sections") or []:
        with st.expander(s.get("title", "")):
            html(md_block(s.get("text")))
    regs = trip.upcoming_regions(trip_today(trip)) | {"general", "extra"}
    with st.expander("Alle Warnungen für die restliche Strecke"):
        for w in [w for w in trip.plan.get("warnings") or [] if w.get("region") in regs]:
            html(f'<p class="eyebrow">{esc(trip.region_name(w.get("region", "")))}</p>' + warning_html(w))
    with st.expander("Quellen"):
        srcs = sorted({s for p in trip.places for s in (p.get("sources") or [])})
        html("<ul>" + "".join(f'<li class="src"><a href="{esc(s)}" target="_blank">{esc(s)}</a></li>'
                              for s in srcs) + "</ul>")
    g = trip.frame.get("group") or {}
    st.caption("Ein (S) heißt: Status unklar oder ändert sich oft, vorher auf der offiziellen Seite oder beim "
               f"Ranger nachfragen. Preise gelten bis 27.12. für {g.get('persons_until_2712', 5)} Personen, "
               f"danach für {g.get('persons_from_2712', 3)}.")
