#!/usr/bin/env python3
"""
Renders a Satellite - ECV Sankey for a chosen set of satellite missions, from
the workbook "ESA CCI Essential Climate Variables - Satellite Mapping"
(ecv-mission-sankey_v1.0.xlsx).

The chosen missions are named on the left, grouped by agency; the ESA CCI ECV
projects they supply are named on the right, grouped by Earth-system domain.
Missions are picked by name or pattern on the command line, so one run gives,
for example, the Sentinel family, a single mission, or any hand-picked set.

Put the workbook in the repository's ``data/`` directory or pass ``--workbook``.

Functions:
- list_missions(flows): Prints every mission with its agency and ECV count.
- select_missions(flows, patterns): Resolves the command-line patterns to mission names.
- selection_word(patterns, selected): Words the chosen missions for running text, e.g. 'Sentinel'.
- default_title(patterns, selected): Words the title from the selection when --title is not given.
- slug(text): Turns a title or pattern into a file-name stem.
- build_payload(flows, selected, keep_historic): Keeps the chosen missions and notes each ECV's other suppliers.
- build_figure(flows, selected, title, name, outdir, source, ...): Writes the figure and its exports. Returns the HTML path.
- parse_args(argv): Defines and parses the command-line options.
- main(argv): Reads the workbook, resolves the selection, builds the figure, opens it.

Getting started:
- Put ecv-mission-sankey_v1.0.xlsx in the repository's data/, or pass --workbook PATH.
- See what can be chosen:  python src/ecv-mission-select.py --list
- Run:  python src/ecv-mission-select.py sentinel
        python src/ecv-mission-select.py Sentinel-3 Envisat ERS-2 --name atsr-line --title "ATSR/SLSTR Missions"
        python src/ecv-mission-select.py "aqua*" "terra" --no-open
        python src/ecv-mission-select.py sentinel --colour-by mission --name sentinel-by-mission
- --colour-by mission gives each chosen mission its own colour for its bar and flows,
  with a tinted box behind its name; --colour-by mission-text colours the name instead.
  The palette is MISSION_PALETTE in ecv-mission-template.html.
- A pattern matches a mission name exactly (case-insensitive) if it can, otherwise
  any name containing it; * and ? work as wildcards. So "aqua" is Aqua alone,
  "aqua*" is Aqua and Aquarius/SAC-D, "sentinel" is every Sentinel.
- The figure is written to sankeys/html/ as ecv-mission-<name>.html, plus a PNG, a PDF
  and an SVG in sankeys/png/, sankeys/pdf/ and sankeys/svg/ when Chrome or Chromium is installed.
  A PNG and an SVG for a dark page go to sankeys/png-dark/ and sankeys/svg-dark/. --name sets <name>; otherwise it
  is made from the patterns.
- The HTML is interactive: hover a mission, an ECV project or a link to see what it
  connects to, click to pin. Add ?embed to its URL to drop the page background for an <iframe>.
- Edit TITLE_TAIL and SUBTITLES to change what the figure says and LAYOUT to change
  its row spacing. Everything the three scripts share is in ecv_mission_common.py
  (reading, ordering, exporting) and ecv-mission-template.html (the drawing).
"""

import argparse
import fnmatch
import re
import sys

import ecv_mission_common as common

# ---------- FIGURE ----------
TITLE_TAIL = "Observing the ESA CCI Essential Climate Variables (ECVs)"   # after the mission words
SUBTITLES = (        # format strings over the counts from common.subtitle_counts()
    "{n_ecvs} of the {n_ecvs_all} ESA CCI ECV projects are supplied by the {n_satellites} {selection} "
    "satellite missions ({n_links} links).",
    "{link_types}",
    "The number in brackets after a name is its number of links in this figure.",
    "{historic_note}",
)
# Row pitch in px, as (minimum, maximum). A selection can be a handful of
# missions against many ECV projects or the reverse, so both columns may
# stretch: the shorter one towards the taller, up to its maximum.
LAYOUT = {
    "row_l": (14, 26),     # missions
    "row_r": (16, 26),     # ECV projects
    "min_link": 1.5,       # thinnest link and thinnest bar
}
# How the hover cards word what they count against: "Sentinel-6 supplies 6 of the 28 <ECV_SCOPE>."
# {selection} is the family name of the chosen missions, or "selected".
ECV_SCOPE = "ESA CCI ECV projects supported by the {selection} missions"
SAT_SCOPE = "{selection} missions"


def list_missions(flows):
    """Print every mission with its agency group and the number of ECVs it supplies."""
    counts = flows.groupby(["agency", "satellite"])["ecv"].nunique()
    for agency in common.agency_order(flows["agency"].unique()):
        if agency not in counts.index.get_level_values(0):
            continue
        print(agency)
        for sat, n in counts[agency].sort_index().items():
            print(f"  {sat:<40} {n:>3} ECVs")


def select_missions(flows, patterns):
    """Resolve the command-line patterns to mission names, in workbook order.

    Each pattern matches exactly (case-insensitive) if any name equals it,
    otherwise any name containing it; * and ? make it a wildcard pattern.
    """
    names = list(dict.fromkeys(flows["satellite"]))
    selected = []
    for pat in patterns:
        p = pat.strip().lower()
        if any(ch in p for ch in "*?["):
            hits = [n for n in names if fnmatch.fnmatchcase(n.lower(), p)]
        else:
            hits = [n for n in names if n.lower() == p] or [n for n in names if p in n.lower()]
        if not hits:
            raise SystemExit(f"error: no mission matches '{pat}'. Run with --list to see the names.")
        print(f"'{pat}' -> {', '.join(hits)}")
        selected.extend(h for h in hits if h not in selected)
    return selected


def selection_word(patterns, selected):
    """Word the chosen missions for running text: the family name when one plain
    pattern picked several missions ('sentinel' gives 'Sentinel'), else 'selected'."""
    if len(patterns) == 1 and len(selected) > 1 and not any(ch in patterns[0] for ch in "*?["):
        p = patterns[0].strip().lower()
        at = selected[0].lower().find(p)
        word = selected[0][at:at + len(p)].strip(" -/") if at >= 0 else ""   # the workbook's own capitals
        if word:
            return word
    return "selected"


def default_title(patterns, selected):
    """Word the title from the selection: the missions themselves when few, else the family name."""
    if len(selected) <= 3:
        words = ", ".join(selected[:-1]) + (" and " if len(selected) > 1 else "") + selected[-1]
        return f"{words} {TITLE_TAIL}"
    word = selection_word(patterns, selected)
    if word != "selected":
        return f"{word} Missions {TITLE_TAIL}"
    return f"Selected Satellite Missions {TITLE_TAIL}"


def slug(text):
    """Turn a title or pattern into a file-name stem: lower case, dashes, nothing else."""
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "selection"


def build_payload(flows, selected, keep_historic=False):
    """Keep the chosen missions' rows, and note how many missions supply each ECV in all."""
    n_ecvs_all = flows["ecv"].nunique()
    # Counted on all missions, so an ECV's other suppliers survive the selection.
    sats_of_ecv = common.drop_historic(flows, keep_historic)[0].groupby("ecv")["satellite"].nunique().to_dict()
    flows, n_hist = common.drop_historic(flows[flows["satellite"].isin(selected)], keep_historic)
    if flows.empty:
        raise SystemExit("error: the selected missions have no included links")

    payload = common.build_payload(flows)
    for node in payload["ecv_nodes"]:
        node["n_all"] = int(sats_of_ecv[node["name"]])       # missions supplying it, selected or not
    payload["n_ecvs_all"] = int(n_ecvs_all)
    payload["n_historic_dropped"] = n_hist
    return payload


def build_figure(flows, selected, title, name, outdir, source, png=True, vector=True,
                 color_by="agency", keep_historic=False, selection="selected"):
    """Draw the figure and write it to outdir, with its exports. Returns the HTML path."""
    payload = build_payload(flows, selected, keep_historic)
    common.attach_links(payload)

    counts = {
        **common.subtitle_counts(payload),
        "n_ecvs_all": payload["n_ecvs_all"],
        "selection": selection,                  # "Sentinel" or "selected"
    }
    figure = {
        "page_title": title,
        "title": title,
        "subtitles": [s.format(**counts) for s in SUBTITLES],
        **LAYOUT,
        "color_by": color_by,
        "ecv_scope": ECV_SCOPE.format(**counts),
        "sat_scope": SAT_SCOPE.format(**counts),
        "source": source,
    }

    print(f"{len(payload['sat_nodes'])} mission nodes, "
          f"{len(payload['ecv_nodes'])} of {payload['n_ecvs_all']} ECVs, {len(payload['links'])} links")
    common.print_groups(payload)
    return common.write_figure(payload, figure, outdir / f"ecv-mission-{name}.html", png=png, vector=vector)


# ---------- COMMAND LINE ----------
def parse_args(argv=None):
    """Define and parse the command-line options."""
    parser = argparse.ArgumentParser(
        description=__doc__.strip().split("\n\n")[0],
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "A MISSION matches a name exactly if it can, otherwise any name containing it;\n"
            "* and ? are wildcards. Examples: sentinel | Sentinel-3 Envisat | \"aqua*\""
        ),
    )
    parser.add_argument(
        "missions",
        nargs="*",
        metavar="MISSION",
        help="mission names or patterns to draw (see --list)",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="print the missions in the workbook and exit",
    )
    parser.add_argument(
        "--name",
        help="file-name stem: writes ecv-mission-NAME.html (default: made from the patterns)",
    )
    parser.add_argument(
        "--title",
        help="figure title (default: worded from the selection)",
    )
    parser.add_argument(
        "--colour-by", "--color-by",
        dest="color_by",
        choices=["agency", "mission", "mission-text"],
        default="agency",
        help="colour flows by agency group (default), or give each mission its own colour "
             "with a tinted box behind its name (mission) or a coloured name (mission-text)",
    )
    common.add_common_options(parser)
    args = parser.parse_args(argv)
    if not args.list and not args.missions:
        parser.error("name at least one MISSION, or use --list to see them")
    return args


def main(argv=None):
    """Read the workbook, resolve the selection, build the figure, open it."""
    args = parse_args(argv)
    workbook = common.resolve_workbook(args.workbook)
    print(f"reading {workbook}")
    flows = common.load_flows(workbook)

    if args.list:
        list_missions(flows)
        return 0
    common.check_mission_status(workbook, flows)

    selected = select_missions(flows, args.missions)
    title = args.title or default_title(args.missions, selected)
    name = slug(args.name or "-".join(args.missions))
    path = build_figure(flows, selected, title, name, args.outdir.expanduser().resolve(),
                        common.workbook_label(workbook), png=not args.no_png, vector=not args.no_vector,
                        color_by=args.color_by, keep_historic=args.keep_historic,
                        selection=selection_word(args.missions, selected))
    if not args.no_open:
        common.open_in_browser([path])
    return 0


if __name__ == "__main__":
    sys.exit(main())
