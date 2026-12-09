#!/usr/bin/env python3
"""
Renders the full Satellite - ECV Sankey from the workbook "ESA CCI Essential
Climate Variables - Satellite Mapping" (ecv-mission-sankey_v1.0.xlsx).

Every satellite mission is named on the left, grouped by agency; every ESA CCI
ECV project is named on the right, grouped by Earth-system domain.
ecv-mission-domain.py draws the same links one domain at a time.

Put the workbook in the repository's ``data/`` directory or pass ``--workbook``.

Functions:
- build_figure(flows, outdir, source, png, vector, keep_historic): Writes the figure and its exports. Returns the HTML path.
- parse_args(argv): Defines and parses the command-line options.
- main(argv): Reads the workbook, builds the figure, opens it.

Getting started:
- Put ecv-mission-sankey_v1.0.xlsx in the repository's data/, or pass --workbook PATH.
- Run: python src/ecv-mission.py [--outdir DIR] [--no-open] [--no-png] [--no-vector] [--keep-historic]
- The figure is written to sankeys/html/, plus a PNG, a PDF and an SVG in sankeys/png/,
  sankeys/pdf/ and sankeys/svg/ when Chrome or Chromium is installed.
  A PNG and an SVG for a dark page go to sankeys/png-dark/ and sankeys/svg-dark/.
- The HTML is interactive: hover a mission, an ECV project or a link to see what it
  connects to, click to pin. Add ?embed to its URL to drop the page background for an <iframe>.
- Edit TITLE and SUBTITLES to change what the figure says and LAYOUT to change its
  row spacing. Everything the three scripts share is in ecv_mission_common.py
  (reading, ordering, exporting) and ecv-mission-template.html (the drawing).
"""

import argparse
import sys

import ecv_mission_common as common

# ---------- FIGURE ----------
OUTPUT_NAME = "ecv-mission.html"
PAGE_TITLE = "Satellite Missions to ESA CCI ECVs"       # the browser tab
TITLE = "Observing the ESA CCI Essential Climate Variables (ECVs)"
SUBTITLES = (        # format strings over the counts from common.subtitle_counts()
    "{n_ecvs} ESA CCI ECV projects are supplied by {n_satellites} satellite missions ({n_links} links).",
    "{link_types}",
    "The number in brackets after a name is its number of links in this figure.",
    "{historic_note}",
)
# Row pitch in px, as (minimum, maximum). The missions are fixed, so they set
# the height; the ECV projects stretch to match and are centred if still shorter.
LAYOUT = {
    "row_l": (14, 14),     # missions; below about 10 the names get tight
    "row_r": (15, 26),     # ECV projects
    "min_link": 1.5,       # thinnest link and thinnest bar
}
# How the hover cards word what they count against: "Sentinel-6 supplies 6 of the 33 <ECV_SCOPE>."
ECV_SCOPE = "ESA CCI ECV projects"
SAT_SCOPE = "satellite missions"


def build_figure(flows, outdir, source, png=True, vector=True, keep_historic=False):
    """Draw the figure and write it to outdir, with its exports. Returns the HTML path."""
    flows, n_hist = common.drop_historic(flows, keep_historic)
    payload = common.build_payload(flows)
    payload["n_historic_dropped"] = n_hist
    common.attach_links(payload)

    counts = common.subtitle_counts(payload)
    figure = {
        "page_title": PAGE_TITLE,
        "title": TITLE,
        "subtitles": [s.format(**counts) for s in SUBTITLES],
        **LAYOUT,
        "ecv_scope": ECV_SCOPE,
        "sat_scope": SAT_SCOPE,
        "source": source,
    }

    print(f"{len(payload['sat_nodes'])} mission nodes, "
          f"{len(payload['ecv_nodes'])} ECV nodes, {len(payload['links'])} links")
    common.print_groups(payload, domains=True)
    return common.write_figure(payload, figure, outdir / OUTPUT_NAME, png=png, vector=vector)


# ---------- COMMAND LINE ----------
def parse_args(argv=None):
    """Define and parse the command-line options."""
    parser = argparse.ArgumentParser(
        description=__doc__.strip().split("\n\n")[0],
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    common.add_common_options(parser)
    return parser.parse_args(argv)


def main(argv=None):
    """Read the workbook, build the figure, open it."""
    args = parse_args(argv)
    workbook = common.resolve_workbook(args.workbook)
    print(f"reading {workbook}")
    flows = common.load_flows(workbook)
    common.check_mission_status(workbook, flows)

    path = build_figure(flows, args.outdir.expanduser().resolve(), common.workbook_label(workbook),
                        png=not args.no_png, vector=not args.no_vector, keep_historic=args.keep_historic)
    if not args.no_open:
        common.open_in_browser([path])
    return 0


if __name__ == "__main__":
    sys.exit(main())
