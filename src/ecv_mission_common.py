"""
Shared code for the three Satellite - ECV Sankey scripts: ecv-mission.py,
ecv-mission-domain.py and ecv-mission-select.py.

What the three figures have in common lives here: reading the workbook
"ESA CCI Essential Climate Variables - Satellite Mapping", ordering the missions
and ECVs, filling the figure template and exporting the PNG, PDF and SVG. Each
script keeps only what is its own: which rows it draws, its wording and its row
spacing. This file is not run on its own.

The drawing is in ecv-mission-template.html and the hover layer in
ecv-mission-interactive.html, both next to this file.

Functions:
- resolve_workbook(explicit): Locates the workbook, or explains how to supply it.
- workbook_label(workbook): Names the workbook and its version, to stamp into the figures.
- load_flows(workbook): Reads the Sankey sheet and returns its included links.
- mission_years(workbook): Reads each mission's years from the Mission Status sheet, e.g. '2020–present'.
- check_mission_status(workbook, flows): Warns where the Mission Status sheet and the links disagree.
- agency_order(found): Orders the agency groups, known ones first.
- drop_historic(flows, keep): Leaves out the historic links, and counts them.
- build_payload(flows): Groups and orders the missions and ECVs, lists nodes and links.
- link_type_sentence(links): Words the 'Links by type' sentence of the subtitle.
- link_type_notes(types): Maps each link type that occurs to its definition, for the hover cards.
- attach_links(payload): Gives each node the web page listed for it, for the pinned cards.
- subtitle_counts(payload): Counts what the figure draws, for the subtitle.
- d3_script(): Inlines the vendored plotting library.
- interactive_layer(): Inlines the shared hover and click-to-pin layer.
- figure_template(): Reads the shared figure template.
- render_html(payload, figure): Fills the template with the data, the library and the figure's settings.
- find_chrome(): Returns a Chrome or Chromium executable, or None.
- export_path(html_path, fmt, theme): Where a figure's file in a given format goes: outdir/<fmt>/<name>.<fmt>,
  or outdir/<fmt>-dark/<name>-dark.<fmt> for the dark theme.
- export_static(html_path, png, vector): Renders a written figure to PNG, PDF and SVG with headless Chrome,
  plus a PNG and an SVG for a dark page.
- write_figure(payload, figure, output_path, png, vector, label): Writes one figure and its exports,
  each format in its own subfolder of output_path's folder (html/, png/, pdf/, svg/, png-dark/, svg-dark/).
- print_groups(payload, domains): Prints how many missions and ECVs each group holds.
- add_common_options(parser): Adds the command-line options every script takes.
- open_in_browser(paths): Opens the written figures.

Getting started:
- Group names and their order: AGENCY_LABELS and DOMAINS below.
- What the link types are called and how they are defined: LINK_TYPE_NOTES below.
- Colours, sizes, spacing and the note under the figures: the constants at the top
  of the <script> in ecv-mission-template.html.
- Titles, subtitles and row pitches are per figure: TITLE, SUBTITLES and LAYOUT in each script.
"""

import functools
import json
import re
import shutil
import subprocess
import time
import webbrowser
import xml.etree.ElementTree as ET
from pathlib import Path

import pandas as pd

__version__ = "2.3.0"

HERE = Path(__file__).resolve().parent

# ---------- INPUTS ----------
WORKBOOK_NAME = "ecv-mission-sankey_v1.0.xlsx"
SHEET_NAME = "Sankey"
HEADER_ROW = 4           # 0-based: the column names sit on the sheet's fifth row
STATUS_SHEET = "Mission Status"      # read only for the consistency check
STATUS_HEADER_ROW = 4
D3_VENDOR_PATH = HERE.parent / "vendor" / "d3-selection-3.0.0.min.js"
TEMPLATE_PATH = HERE / "ecv-mission-template.html"         # the drawing, shared by the three scripts
INTERACTIVE_PATH = HERE / "ecv-mission-interactive.html"   # hover and click-to-pin, shared by the three scripts
LINKS_PATH = HERE.parent / "data" / "ecv-mission-links.csv"   # web page per ECV project or mission (kind, name, url); optional

# ---------- OUTPUTS ----------
OUTDIR = HERE.parent / "sankeys"       # the figures land here unless --outdir says otherwise
PNG_SCALE = 2                          # device pixels per CSS pixel in the PNG
THEMES = ("", "dark")                  # "" is the figure as drawn for white; "dark" adds png-dark/ and svg-dark/
CHROME_CANDIDATES = [                  # first one found renders the PNG, PDF and SVG
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "google-chrome", "chromium", "chromium-browser", "chrome",
]

# ---------- GROUPS ----------
# Left column: satellite missions grouped by agency, in this order. On the left
# of each line is the group's name in the workbook (agency_group), on the right
# the name the figures show for it. Any group found in the workbook but missing
# here is appended after these, under its workbook name and in grey. The colours
# in the template follow this order, so renaming a group here is enough.
AGENCY_LABELS = {
    "ESA / EUMETSAT / Copernicus": "ESA / EUMETSAT / Copernicus",
    "NASA / NOAA / US":            "NASA / NOAA (US)",
    "JAXA / Japan":                "JAXA (Japan)",
    "Other agencies":              "Other agencies",
}
AGENCIES = list(AGENCY_LABELS.values())
# Right column: ECVs grouped by domain, in this order, as written in the
# workbook. Rows with any other domain are skipped with a warning.
DOMAINS = ["Atmosphere", "Ocean", "Land", "Cryosphere"]

# ---------- LINK TYPES ----------
# Each link type that occurs is counted in the subtitle, with its definition in
# parentheses: (workbook link_type prefix, word used, definition).
LINK_TYPE_NOTES = (
    ("direct",   "direct",   "the mission's own observations feed the CCI ECV product"),
    ("derived",  "derived",  "the mission contributes through another CCI product"),
    ("historic", "historic", "a mission no longer operating, whose archive extends the record back in time"),
)

# Historic links (missions no longer operating) are left out unless --keep-historic
# is passed; the subtitle then says how many were left out.
HISTORIC = "Historic"
HISTORIC_NOTE = "{n} historic links, from missions no longer operating, are not shown."
RETIRED = "Retired"      # the Mission Status value for a mission that should only have historic links

# ---------- SHORT LABELS ----------
# Anything shortened here SHOULD be expanded in the figure caption.
ABBREV = {
    "LOLIPOP (Other long-lived GHGs)": "Other long-lived GHGs (LOLIPOP)",
}


# ---------- WORKBOOK ----------
def resolve_workbook(explicit):
    """Locate the workbook, or explain how to supply it."""
    path = (explicit or HERE.parent / "data" / WORKBOOK_NAME).expanduser().resolve()
    if path.is_file():
        return path
    raise SystemExit(
        f"error: no workbook at {path}.\n"
        f"Place {WORKBOOK_NAME} in the repository's 'data' directory, or pass --workbook PATH."
    )


def workbook_label(workbook):
    """Name the workbook and its version, 'ecv-mission-sankey v1.0', from its file name."""
    return re.sub(r"_v(?=\d)", " v", Path(workbook).stem)


def load_flows(workbook):
    """Read the Sankey sheet and return its included links, one row per link."""
    columns = ["satellite_mission", "ecv", "value", "agency_group", "ecv_domain",
               "link_type", "include"]
    try:
        flows = pd.read_excel(workbook, sheet_name=SHEET_NAME, header=HEADER_ROW, usecols=columns)
    except ValueError as err:  # pandas: missing sheet or missing column
        raise SystemExit(
            f"error: {err}\nExpected sheet '{SHEET_NAME}' with the columns {', '.join(columns)}."
        ) from None
    flows = flows.rename(columns={"satellite_mission": "satellite", "agency_group": "agency"})
    for c in ["satellite", "ecv", "agency", "ecv_domain", "link_type", "include"]:
        flows[c] = flows[c].fillna("").astype(str).str.strip()
    flows["value"] = pd.to_numeric(flows["value"], errors="coerce").fillna(0)
    flows["agency"] = flows["agency"].map(lambda a: AGENCY_LABELS.get(a, a))   # the name the figures show
    flows["years"] = flows["satellite"].map(mission_years(workbook)).fillna("")  # shown in the hover cards

    excluded = flows["include"].str.upper() != "Y"
    if excluded.any():
        print(f"{int(excluded.sum())} rows not included (include != Y)")
    unknown = ~flows["ecv_domain"].isin(DOMAINS)
    if (unknown & ~excluded).any():
        print(f"warning: {int((unknown & ~excluded).sum())} rows skipped, ecv_domain not in "
              f"{DOMAINS}: {sorted(flows.loc[unknown & ~excluded, 'ecv_domain'].unique())}")
    return flows[~excluded & ~unknown & (flows["value"] > 0)]


@functools.lru_cache(maxsize=None)
def read_mission_status(workbook):
    """Read the Mission Status sheet, one row per mission, or None if it is not there."""
    try:
        status = pd.read_excel(workbook, sheet_name=STATUS_SHEET, header=STATUS_HEADER_ROW)
    except ValueError:  # pandas: missing sheet
        return None
    if not {"satellite_mission", "status"} <= set(status.columns):
        return None
    status = status.dropna(subset=["satellite_mission"]).copy()
    status["satellite_mission"] = status["satellite_mission"].astype(str).str.strip()
    status["status"] = status["status"].fillna("").astype(str).str.strip()
    return status


def mission_years(workbook):
    """Each mission's years from the Mission Status sheet: '2020–present' while it is
    active, '1995–2011' once it has ended. A series row (Landsat, Jason-1/2/3) gives
    the first launch of the series."""
    status = read_mission_status(workbook)
    if status is None or "launch_year" not in status.columns:
        return {}
    year = lambda v: str(int(v)) if pd.notna(pd.to_numeric(v, errors="coerce")) else ""
    years = {}
    for r in status.itertuples():
        start, end = year(r.launch_year), year(getattr(r, "end_year", None))
        if start:
            years[r.satellite_mission] = f"{start}\u2013{end or 'present'}"
    return years


def check_mission_status(workbook, flows):
    """Warn where the Mission Status sheet and the links disagree.

    The two sheets are kept in step by hand. A mission marked Retired should
    only have Historic links, so any other included link of its is reported,
    as is an included mission that the sheet does not list.
    """
    status = read_mission_status(workbook)
    if status is None:
        print(f"note: no '{STATUS_SHEET}' sheet with the columns satellite_mission and status, "
              f"so the links were not checked against it")
        return
    status_of = dict(zip(status["satellite_mission"], status["status"]))

    live = flows[flows["link_type"] != HISTORIC].groupby("satellite").size()
    retired = [f"{sat} ({n})" for sat, n in live.items() if status_of.get(sat, "").lower() == RETIRED.lower()]
    unlisted = sorted(set(flows["satellite"]) - set(status_of))
    if retired:
        print(f"warning: marked {RETIRED} on '{STATUS_SHEET}' but drawn with links that are not "
              f"{HISTORIC} (number of such links in brackets): {', '.join(retired)}")
    if unlisted:
        print(f"warning: drawn but not listed on '{STATUS_SHEET}': {', '.join(unlisted)}")


# ---------- NODES AND LINKS ----------
def agency_order(found):
    """Order the agency groups: the known ones first, then any others alphabetically."""
    extra = sorted(set(found) - set(AGENCIES))
    if extra:
        print(f"warning: agency groups not in AGENCY_LABELS, drawn last and uncoloured: {extra}")
    return [*AGENCIES, *extra]


def drop_historic(flows, keep):
    """Return (flows without historic links, how many were dropped), or (flows, 0) when kept."""
    if keep:
        return flows, 0
    is_hist = flows["link_type"] == HISTORIC
    return flows[~is_hist], int(is_hist.sum())


def build_payload(flows):
    """Group and order the missions and ECVs of these rows, list nodes and links."""
    agencies = agency_order(flows["agency"].unique())
    agency_rank = {k: i for i, k in enumerate(agencies)}
    domain_rank = {k: i for i, k in enumerate(DOMAINS)}

    sat_pairs = (
        flows[["satellite", "agency"]].drop_duplicates()
        .assign(_o=lambda d: d["agency"].map(agency_rank))
        .sort_values(["_o", "satellite"])
    )
    years_of = (dict(zip(flows["satellite"], flows["years"])) if "years" in flows.columns else {})
    sat_nodes = [
        {"name": r.satellite, "label": ABBREV.get(r.satellite, r.satellite), "agency": r.agency,
         "years": years_of.get(r.satellite, "")}
        for r in sat_pairs.itertuples()
    ]

    ecv_pairs = (
        flows[["ecv", "ecv_domain"]].drop_duplicates()
        .assign(_o=lambda d: d["ecv_domain"].map(domain_rank))
        .sort_values(["_o", "ecv"])
    )
    ecv_nodes = [
        {"name": r.ecv, "label": ABBREV.get(r.ecv, r.ecv), "domain": r.ecv_domain}
        for r in ecv_pairs.itertuples()
    ]

    # One link per (mission, ECV). The workbook has one row per pair; should a
    # pair ever appear twice, the values add and the descriptors are joined.
    joined = lambda s: " / ".join(dict.fromkeys(x for x in s if x))
    agg = flows.groupby(["satellite", "ecv", "agency", "ecv_domain"], as_index=False).agg(
        value=("value", "sum"), link_type=("link_type", joined)
    )

    return {
        "links": [
            {
                "source": r.satellite,
                "target": r.ecv,
                "agency": r.agency,
                "domain": r.ecv_domain,
                "link_type": r.link_type,
                "value": float(r.value),
            }
            for r in agg.itertuples()
        ],
        "sat_nodes": sat_nodes,
        "ecv_nodes": ecv_nodes,
        "agencies": agencies,                    # in column order; the template colours them by position
        "link_type_notes": link_type_notes(agg["link_type"]),
        "n_historic_dropped": 0,                 # set by the script when it leaves historic links out
    }


def link_type_sentence(links):
    """Word the 'Links by type' sentence: each type that occurs, its count and its definition."""
    prefixes = tuple(p for p, _, _ in LINK_TYPE_NOTES)
    count = lambda test: int(sum(l["value"] for l in links if test(l["link_type"].lower())))
    parts = [f"{n} {word} ({note})" for prefix, word, note in LINK_TYPE_NOTES
             if (n := count(lambda t: t.startswith(prefix)))]
    other = count(lambda t: not t.startswith(prefixes))
    if other:
        parts.append(f"{other} other")
    return "Links by type: " + ", ".join(parts) + "." if parts else ""


def link_type_notes(types):
    """Map each link type that occurs to its definition, for the hover cards."""
    return {
        t: note
        for t in dict.fromkeys(types)
        for prefix, _, note in LINK_TYPE_NOTES
        if t.lower().startswith(prefix)
    }


def attach_links(payload):
    """Give each node the web page listed for it in the links table, for the pinned cards."""
    if not LINKS_PATH.is_file():
        return
    try:
        table = pd.read_csv(LINKS_PATH, dtype=str, usecols=["kind", "name", "url"]).fillna("")
    except ValueError as err:  # pandas: missing column
        raise SystemExit(f"error: {err}\nExpected {LINKS_PATH.name} with the columns kind, name, url.") from None
    urls = {(k.strip(), n.strip()): u.strip() for k, n, u in zip(table["kind"], table["name"], table["url"])}
    for kind, nodes in (("mission", payload["sat_nodes"]), ("ecv", payload["ecv_nodes"])):
        for node in nodes:
            if urls.get((kind, node["name"])):
                node["url"] = urls[(kind, node["name"])]
    unlinked = [n["name"] for n in payload["ecv_nodes"] if "url" not in n]
    if unlinked:
        print(f"note: no web page in {LINKS_PATH.name} for: {', '.join(unlinked)}")


def subtitle_counts(payload):
    """Count what the figure draws, for the subtitle. Each script adds the counts only it uses."""
    links = payload["links"]
    n_hist = payload["n_historic_dropped"]
    return {
        "n_ecvs": len(payload["ecv_nodes"]),
        "n_satellites": len(payload["sat_nodes"]),
        "n_links": int(sum(l["value"] for l in links)),
        "historic_note": HISTORIC_NOTE.format(n=n_hist) if n_hist else "",
        "link_types": link_type_sentence(links),
    }


# ---------- HTML ----------
def d3_script():
    """Inline the vendored plotting library, so the figure renders offline."""
    if not D3_VENDOR_PATH.is_file():
        raise SystemExit(
            f"error: no plotting library at {D3_VENDOR_PATH}. Restore the "
            f"repository's 'vendor' directory next to 'src'."
        )
    return f"<script>\n{D3_VENDOR_PATH.read_text(encoding='utf-8').strip()}\n</script>"


def interactive_layer():
    """Inline the shared hover and click-to-pin layer, its <style> and its <script>."""
    if not INTERACTIVE_PATH.is_file():
        raise SystemExit(
            f"error: no interactive layer at {INTERACTIVE_PATH}. Restore "
            f"{INTERACTIVE_PATH.name} next to this script."
        )
    return INTERACTIVE_PATH.read_text(encoding="utf-8").strip()


def figure_template():
    """Read the shared figure template, without the comment that explains it."""
    if not TEMPLATE_PATH.is_file():
        raise SystemExit(
            f"error: no figure template at {TEMPLATE_PATH}. Restore "
            f"{TEMPLATE_PATH.name} next to this script."
        )
    return re.sub(r"\A\s*<!--.*?-->\s*", "", TEMPLATE_PATH.read_text(encoding="utf-8"), flags=re.S)


def render_html(payload, figure):
    """Fill the template with the figure's data, its plotting library and its settings.

    `figure` is what differs between the scripts: page_title, title, subtitles,
    row_l, row_r and min_link (the script's LAYOUT), ecv_scope and sat_scope (how
    the cards word what they count against), source, and optionally
    domain_prefix and color_by.
    """
    version = re.search(r"\bv\d+(\.\d+)*\b", figure.get("source", ""))
    figure = {"domain_prefix": "", "color_by": "agency",
              "version": version.group(0) if version else "", **figure}
    # "</" is escaped so no label in the data can close the <script> early.
    as_script = lambda obj: json.dumps(obj).replace("</", "<\\/")
    as_text = lambda s: s.replace("&", "&amp;").replace("<", "&lt;").replace('"', "&quot;")
    parts = {
        "PAGE_TITLE": as_text(figure["page_title"]),
        "SOURCE": as_text(figure["source"]),
        "D3_SCRIPT": d3_script(),
        "INTERACTIVE": interactive_layer(),
        "DATA_JSON": as_script(payload),
        "FIGURE_JSON": as_script(figure),
    }
    # One pass, so nothing that is filled in is itself searched for placeholders.
    return re.sub("__(" + "|".join(parts) + ")__", lambda m: parts[m.group(1)], figure_template())


# ---------- EXPORT ----------
def find_chrome():
    """Return a Chrome or Chromium executable, or None."""
    for candidate in CHROME_CANDIDATES:
        if Path(candidate).is_file():
            return candidate
        found = shutil.which(candidate)
        if found:
            return found
    return None


def export_path(html_path, fmt, theme=""):
    """The path of a figure's file in format fmt: outdir/<fmt>/<name>.<fmt>, with html_path in outdir/html/.

    A theme other than the default goes to its own folder and is named for it:
    outdir/<fmt>-dark/<name>-dark.<fmt>.
    """
    folder, stem = (f"{fmt}-{theme}", f"{html_path.stem}-{theme}") if theme else (fmt, html_path.stem)
    path = html_path.parent.parent / folder / f"{stem}.{fmt}"
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def export_static(html_path, png=True, vector=True):
    """Render the written figure with headless Chrome. Returns the paths written.

    The PNG is a screenshot. The PDF and the SVG are vector: they stay sharp at
    any size, the PDF for print and reports, the SVG for slides and editing.
    Each THEMES entry other than the default adds a PNG and an SVG drawn for a
    dark page, with a transparent background; it has no PDF, as paper is white.
    """
    if not (png or vector):
        return []
    chrome = find_chrome()
    if not chrome:
        print("warning: no Chrome or Chromium found, so no PNG, PDF or SVG was written "
              "(add it to CHROME_CANDIDATES)")
        return []
    written = []
    for theme in THEMES:
        written += _export_theme(chrome, html_path, theme, png, vector)
    return written


def _export_theme(chrome, html_path, theme, png, vector):
    """Write one theme's PNG, PDF (default theme only) and SVG. Returns the paths written."""
    url = html_path.as_uri() + "?export" + (f"&{theme}" if theme else "")
    base = [chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run"]
    if theme:
        base.append("--default-background-color=00000000")   # a see-through PNG, not a white one
    run = lambda *args: subprocess.run([*base, *args, url], capture_output=True, text=True)
    name = f"{theme} " if theme else ""

    # The page sets its own height from the row count, so read the drawn figure back first.
    dom = run("--dump-dom").stdout
    drawn = re.search(r'<div id="chart">\s*(<svg\b.*?</svg>)', dom, re.S)
    size = drawn and re.search(r'<svg[^>]*\bwidth="([\d.]+)"[^>]*\bheight="([\d.]+)"', drawn.group(1))
    if not size:
        print(f"warning: could not measure the {name}figure, so no {name}PNG, PDF or SVG was written")
        return []
    w, h = (int(float(v)) for v in size.groups())

    written = []
    if png:
        png_path = export_path(html_path, "png", theme)
        png_path.unlink(missing_ok=True)
        run(f"--window-size={w},{h}", f"--force-device-scale-factor={PNG_SCALE}", f"--screenshot={png_path}")
        if png_path.is_file():
            written.append(png_path)
        else:
            print(f"warning: Chrome wrote no {name}PNG")
    if vector and not theme:
        pdf_path = export_path(html_path, "pdf")
        pdf_path.unlink(missing_ok=True)          # so a stale file is never taken for a new one
        run("--no-pdf-header-footer", f"--print-to-pdf={pdf_path}")
        if pdf_path.is_file():
            written.append(pdf_path)
        else:
            print("warning: Chrome wrote no PDF")
    if vector:
        # The drawn svg, saved as it is; the browser's text form of it is XML but for &nbsp;.
        svg_text = drawn.group(1).replace("&nbsp;", "&#160;")
        try:
            ET.fromstring(svg_text)
        except ET.ParseError as err:
            print(f"warning: the drawn {name}figure is not valid SVG ({err}), so no {name}SVG was written")
        else:
            svg_path = export_path(html_path, "svg", theme)
            svg_path.write_text('<?xml version="1.0" encoding="UTF-8"?>\n' + svg_text + "\n", encoding="utf-8")
            written.append(svg_path)
    return written


def write_figure(payload, figure, output_path, png=True, vector=True, label=""):
    """Write one figure's HTML, then its PNG, PDF and SVG. Returns the HTML path.

    output_path is outdir/<name>.html; the files go to outdir/html/, outdir/png/,
    outdir/pdf/ and outdir/svg/, and the dark ones to outdir/png-dark/ and outdir/svg-dark/.
    """
    output_path = output_path.parent / "html" / output_path.name
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(render_html(payload, figure), encoding="utf-8")
    print(f"{label}wrote {output_path}")
    for path in export_static(output_path, png=png, vector=vector):
        print(f"{label}wrote {path}")
    return output_path


def print_groups(payload, domains=False):
    """Print how many missions each agency group holds and, if asked, how many ECVs each domain."""
    for grp in dict.fromkeys(x["agency"] for x in payload["sat_nodes"]):
        n = sum(1 for x in payload["sat_nodes"] if x["agency"] == grp)
        print(f"  {grp:<32} {n}")
    if domains:
        for dom in dict.fromkeys(x["domain"] for x in payload["ecv_nodes"]):
            n = sum(1 for x in payload["ecv_nodes"] if x["domain"] == dom)
            print(f"  {dom + ' ECVs':<32} {n}")


# ---------- COMMAND LINE ----------
def add_common_options(parser):
    """Add the options every script takes: what to read, where to write, what to skip."""
    parser.add_argument(
        "--workbook",
        type=Path,
        help=f"path to {WORKBOOK_NAME} (default: the repository's data directory)",
    )
    parser.add_argument(
        "--outdir",
        type=Path,
        default=OUTDIR,
        help="directory to write the figures into (default: the repository's sankeys directory)",
    )
    parser.add_argument(
        "--keep-historic",
        action="store_true",
        help="also draw the historic links (missions no longer operating); off by default",
    )
    parser.add_argument(
        "--no-png",
        action="store_true",
        help="skip the PNG export (needs Chrome or Chromium)",
    )
    parser.add_argument(
        "--no-vector",
        action="store_true",
        help="skip the PDF and SVG exports (need Chrome or Chromium)",
    )
    parser.add_argument(
        "--no-open",
        action="store_true",
        help="write the files without opening them in a browser",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")


def open_in_browser(paths):
    """Open the written figures, each in a new browser tab."""
    for path in paths:
        try:
            # The query string defeats browser caching of the previous run's file.
            webbrowser.open_new_tab(f"{path.as_uri()}?v={int(time.time())}")
        except webbrowser.Error:
            pass  # headless -- the files are written either way
