"""CSS im Stil der alten Roadtrip-Karte (Straßenatlas, Overpass, Etappenfarben)."""

LIGHT = {
    "paper": "#F3F5F3", "panel": "#FFFFFF", "ink": "#1C2629", "muted": "#5B686B", "line": "#D6DDDC",
    "ocean": "#CBDDE3", "land": "#EEE9DD", "c1": "#B4482A", "c2": "#A97A12", "c3": "#87407A",
    "c4": "#1B7681", "joker": "#4E5B61", "ok": "#2F7D4F", "warn": "#A97A12", "bad": "#B4482A",
    "soft": "#EEF1EF",
}
DARK = {
    "paper": "#111719", "panel": "#182124", "ink": "#E3EAEA", "muted": "#9AA9AC", "line": "#2C383C",
    "ocean": "#142A33", "land": "#232A26", "c1": "#E2714F", "c2": "#DDB043", "c3": "#C97DB8",
    "c4": "#46B5BF", "joker": "#A8B6BB", "ok": "#6CC48F", "warn": "#DDB043", "bad": "#E2714F",
    "soft": "#1E292C",
}


def palette(theme: str) -> dict:
    return DARK if theme == "dark" else LIGHT


def css(theme: str) -> str:
    c = palette(theme)
    vars_ = ";".join(f"--{k}:{v}" for k, v in c.items())
    return f"""
<style>
:root {{ {vars_}; --mono: "Overpass Mono", ui-monospace, Menlo, monospace; }}
@media (min-width: 1000px) {{ .st-key-pagenav {{ display: none !important; }} }}
.st-key-pagenav {{ flex-wrap: wrap; gap: 6px !important; margin: -4px 0 6px; }}
.st-key-pagenav [data-testid="stPageLink"] a {{ border: 1px solid var(--line); border-radius: 999px; padding: 2px 10px 1px;
  background: var(--panel); min-height: 0; }}
.st-key-pagenav [data-testid="stPageLink"] p {{ font-size: 13px; font-weight: 600; }}
.block-container {{ padding-top: 1.2rem; padding-bottom: 4rem; max-width: 1100px; }}
h1, h2, h3 {{ letter-spacing: -.01em; }}
.eyebrow {{ font-family: var(--mono); font-size: 11.5px !important; line-height: 1.5 !important; letter-spacing: .07em; text-transform: uppercase;
  color: var(--muted); font-variant-numeric: tabular-nums; margin: 0 0 2px; }}
.lede {{ color: var(--muted); margin: 0 0 .6rem; }}
.card {{ background: var(--panel); border: 1px solid var(--line); border-radius: 10px; padding: 12px 14px 10px;
  margin: 0 0 10px; }}
.card.p1 {{ border-left: 4px solid var(--c1); }} .card.p2 {{ border-left: 4px solid var(--c2); }}
.card.p3 {{ border-left: 4px solid var(--c3); }} .card.p4 {{ border-left: 4px solid var(--c4); }}
.card.p0 {{ border-left: 4px dashed var(--joker); }}
.card h4 {{ margin: 0 0 2px; font-size: 1.02rem; font-weight: 800; line-height: 1.25; }}
.card .sum {{ margin: 4px 0 6px; }}
.card .det {{ color: var(--ink); opacity: .92; font-size: .93rem; margin: 0 0 6px; }}
.meta {{ font-family: var(--mono); font-size: 11.5px !important; color: var(--muted); letter-spacing: .03em; }}
.badges {{ display: flex; flex-wrap: wrap; gap: 5px; margin: 4px 0 6px; }}
.b {{ font: 600 11.5px/1 var(--mono); padding: 4px 7px 3px; border-radius: 999px; border: 1px solid var(--line);
  color: var(--muted); white-space: nowrap; }}
.b.ok {{ color: var(--ok); border-color: var(--ok); }} .b.knapp {{ color: var(--warn); border-color: var(--warn); }}
.b.nein {{ color: var(--bad); border-color: var(--bad); }} .b.s {{ color: var(--warn); border-color: var(--warn); }}
.b.kind {{ color: var(--ink); background: var(--soft); border-color: var(--soft); }}
.b.closed {{ color: var(--bad); border-color: var(--bad); }}
.b.st-gebucht {{ color: var(--paper); background: var(--ok); border-color: var(--ok); }}
.b.st-vorbereitet {{ color: var(--paper); background: var(--warn); border-color: var(--warn); }}
.b.st-gestrichen, .b.st-geschlossen {{ color: var(--paper); background: var(--bad); border-color: var(--bad); }}
.card.dropped h4 {{ text-decoration: line-through; opacity: .7; }}
.stnote {{ font-size: .9rem; font-weight: 600; margin: 2px 0 4px; }}
.stnote.st-gebucht {{ color: var(--ok); }} .stnote.st-vorbereitet {{ color: var(--warn); }}
.stnote.st-gestrichen, .stnote.st-geschlossen {{ color: var(--bad); }}
.campline {{ margin: 2px 0 4px !important; }}
.todo {{ border-left: 4px solid var(--warn); }}
.todo li {{ margin: 2px 0; }}
.recap p {{ margin: 0 0 4px; }}
.b.costco {{ color: var(--paper); background: var(--ink); border-color: var(--ink); }}
.legend i.costco {{ border-radius: 2px; background: var(--ink); }}
.legend i.costco.gas {{ box-shadow: 0 0 0 2px var(--ok); }}
.links {{ display: flex; flex-wrap: wrap; gap: 6px; margin: 6px 0 2px; }}
.links a {{ font: 600 13px/1 inherit; text-decoration: none !important; color: var(--ink) !important;
  border: 1px solid var(--line); border-radius: 999px; padding: 8px 12px 7px; background: var(--paper); }}
.links a.primary {{ background: var(--ink); color: var(--paper) !important; border-color: var(--ink); }}
.facts {{ display: grid; grid-template-columns: max-content 1fr; gap: 2px 10px; font-size: .9rem; margin: 4px 0 6px; }}
.facts dt {{ color: var(--muted); }} .facts dd {{ margin: 0; }}
.avail {{ font-size: .88rem; margin: 4px 0; padding: 6px 8px; background: var(--soft); border-radius: 8px; }}
.avail .free {{ color: var(--ok); font-weight: 700; }} .avail .full {{ color: var(--bad); font-weight: 700; }}
.note {{ font-size: .88rem; color: var(--warn); margin: 4px 0; }}
.src {{ font-size: .78rem; color: var(--muted); word-break: break-all; }}
.src a {{ color: var(--muted) !important; }}
.dayhead {{ display: flex; flex-wrap: wrap; align-items: baseline; gap: 4px 12px; }}
.swap {{ font-size: .9rem; color: var(--muted); margin: 2px 0 6px; }}
.sun {{ font-family: var(--mono); font-size: 12px; color: var(--muted); }}
.opt {{ border-top: 1px solid var(--line); padding: 8px 0 4px; }}
.opt:first-child {{ border-top: 0; }}
.opt b.l {{ font-weight: 800; }}
.chips {{ display: flex; flex-wrap: wrap; gap: 5px; margin: 4px 0; }}
.chip {{ font-size: 12.5px; border: 1px solid var(--line); border-radius: 999px; padding: 3px 9px 2px; }}
.fixed {{ background: var(--ink); color: var(--paper); border-radius: 8px; padding: 6px 10px; font-weight: 600;
  margin: 4px 0 8px; font-size: .92rem; }}
.warn {{ border-left: 3px solid var(--warn); padding: 4px 10px; margin: 6px 0; font-size: .92rem; }}
.warn.hoch {{ border-color: var(--bad); }}
.legend {{ display: flex; flex-wrap: wrap; gap: 6px 14px; font-size: 12.5px; color: var(--muted); margin: 6px 0; }}
.legend i {{ display: inline-block; width: 11px; height: 11px; border-radius: 50%; margin-right: 5px;
  vertical-align: -1px; }}
@media (max-width: 640px) {{
  .block-container {{ padding-left: .8rem; padding-right: .8rem; padding-top: 3.6rem; }}
  .card {{ padding: 10px 11px 8px; }}
  h1 {{ font-size: 1.7rem !important; }}
}}
</style>
"""


def map_css(theme: str) -> str:
    c = palette(theme)
    return f"""
<style>
@font-face {{ font-family: Overpass; src: url("/app/static/fonts/Overpass.woff2") format("woff2"); font-weight: 100 900; }}
@font-face {{ font-family: 'Overpass Mono'; src: url("/app/static/fonts/OverpassMono.woff2") format("woff2"); font-weight: 100 900; }}
.pin {{ width: 14px; height: 14px; border-radius: 50%; border: 2px solid {c['panel']}; box-shadow: 0 0 0 1px rgba(0,0,0,.35); }}
.pin.camp {{ width: 0; height: 0; border-radius: 0; border: 0; box-shadow: none;
  border-left: 8px solid transparent; border-right: 8px solid transparent; border-bottom: 14px solid var(--pc);
  filter: drop-shadow(0 0 1px rgba(0,0,0,.6)); }}
.pin.activity, .pin.tour {{ background: var(--pc); }}
.pin.viewpoint {{ background: {c['panel']}; border: 3px solid var(--pc); }}
.pin.small {{ width: 9px; height: 9px; border-radius: 2px; background: {c['muted']}; }}
.pin.city {{ width: 11px; height: 11px; border-radius: 2px; background: var(--pc); }}
.pin.costco {{ box-sizing: border-box; width: 16px; height: 16px; border-radius: 3px; background: {c['ink']}; border: 2px solid var(--pc);
  box-shadow: 0 0 0 1px {c['panel']}; color: {c['panel']}; font: 800 10px/12px Overpass, Helvetica, Arial, sans-serif;
  text-align: center; }}
.pin.costco.gas {{ box-shadow: 0 0 0 1px {c['panel']}, 0 0 0 3px {c['ok']}; }}
.pin.hot {{ transform: scale(1.35); }}
.pop h5 {{ font: 800 14px/1.2 Overpass, Helvetica, Arial, sans-serif; margin: 0 0 4px; }}
.pop p {{ font: 13px/1.35 Overpass, Helvetica, Arial, sans-serif; margin: 0 0 6px; }}
.pop .m {{ font: 600 11px/1.3 'Overpass Mono', Menlo, monospace; color: #5B686B; margin-bottom: 4px; }}
.pop a {{ display: inline-block; margin: 2px 4px 0 0; font: 600 12px/1 Overpass, Helvetica, sans-serif;
  padding: 6px 9px 5px; border: 1px solid #9AA29A; border-radius: 999px; color: #1C2629; text-decoration: none; }}
.leaflet-container {{ font-family: Overpass, Helvetica, Arial, sans-serif; }}
</style>
"""
