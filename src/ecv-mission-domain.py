#!/usr/bin/env python3
"""
Renders the per-domain Satellite - ECV Sankeys from the workbook "ESA CCI
Essential Climate Variables - Satellite Mapping" (ecv-mission-sankey_v1.0.xlsx).

One figure per Earth-system domain in the workbook: on the left the satellite
missions that supply this domain's ECV projects, grouped by agency; on the right
the domain's ESA CCI ECV projects. ecv-mission.py draws all domains in one figure.

Put the workbook in the repository's ``data/`` directory or pass ``--workbook``.

Functions:
- build_payload(flows, domain, keep_historic): Keeps one domain and notes each mission's reach into the others.
- build_figure(key, flows, outdir, source, png, vector, keep_historic): Writes one domain's figure and its exports. Returns the HTML path.
- parse_args(argv): Defines and parses the command-line options.
- main(argv): Reads the workbook once, builds the requested figures, opens them.

Getting started:
- Put ecv-mission-sankey_v1.0.xlsx in the repository's data/, or pass --workbook PATH.
- Run: python src/ecv-mission-domain.py [atmosphere|ocean|land|cryosphere|all] [--outdir DIR] [--no-open] [--no-png] [--no-vector] [--keep-historic]
- The figures are written to sankeys/html/, plus a PNG, a PDF and an SVG each in
  sankeys/png/, sankeys/pdf/ and sankeys/svg/ when Chrome or Chromium is installed.
  A PNG and an SVG for a dark page go to sankeys/png-dark/ and sankeys/svg-dark/.
- The HTML is interactive: hover a mission, an ECV project or a link to see what it
  connects to, click to pin. Add ?embed to its URL to drop the page background for an <iframe>.
- Edit TITLE and SUBTITLES to change what the figures say and LAYOUT to change their
  row spacing. Everything the three scripts share is in ecv_mission_common.py
  (reading, ordering, exporting) and ecv-mission-template.html (the drawing).
"""

import argparse
import sys

import ecv_mission_common as common

# ---------- FIGURES ----------
# One figure per domain, keyed by the command-line word; each is written to
# ecv-mission-<key>.html. {domain} and {domain_lc} are the domain's name as in
# the workbook and in lower case.
FIGURES = {d.lower(): d for d in common.DOMAINS}
PAGE_TITLE = "Satellite Missions to ESA CCI {domain} ECVs"       # the browser tab
TITLE = "Observing the ESA CCI {domain} Essential Climate Variables (ECVs)"
SUBTITLES = (        # format strings over the counts from common.subtitle_counts(), shared by all domains
    "{n_ecvs} ESA CCI {domain_lc} ECV projects are supplied by {n_satellites} satellite missions "
    "({n_links} links). {n_cross} of these missions also supply ECV projects in other domains.",
    "{link_types}",
    "The number in brackets after a name is its number of links in this figure.",
    "{historic_note}",
)
DOMAIN_PREFIX = "Domain: "     # before the domain's name in the header over its ECV projects
# Row pitch in px, as (minimum, maximum). The missions are fixed, so they set
# the height; the ECV projects stretch to match and are centred if still shorter.
LAYOUT = {
    "row_l": (15, 15),     # missions; below about 10 the names get tight
    "row_r": (15, 26),     # ECV projects
    "min_link": 1.8,       # thinnest link and thinnest bar
}
# How the hover cards word what they count against: "CryoSat-2 supplies 4 of the 7 <ECV_SCOPE>."
ECV_SCOPE = "ESA CCI {domain_lc} ECV projects"
SAT_SCOPE = "satellite missions in this figure"


def build_payload(flows, domain, keep_historic=False):
    """Keep one domain's rows, and note each mission's reach into the other domains."""
    # Historic links go first, on all rows, so the cross-domain reach ignores them too;
    # the number reported is the domain's own.
    n_hist = common.drop_historic(flows[flows["ecv_domain"] == domain], keep_historic)[1]
    flows = common.drop_historic(flows, keep_historic)[0]
    # Counted on all rows, so a mission's reach into other domains survives the filter.
    domains_of_sat = flows.groupby("satellite")["ecv_domain"].nunique().to_dict()
    ecvs_of_sat = flows.groupby("satellite")["ecv"].nunique().to_dict()

    flows = flows[flows["ecv_domain"] == domain]
    if flows.empty:
        raise SystemExit(f"error: no rows found for domain '{domain}'")

    payload = common.build_payload(flows)
    for node in payload["sat_nodes"]:
        node["cross_domain"] = domains_of_sat[node["name"]] > 1
        node["n_all"] = int(ecvs_of_sat[node["name"]])       # ECV projects it supplies across all domains
    payload["n_historic_dropped"] = n_hist
    return payload


def build_figure(key, flows, outdir, source, png=True, vector=True, keep_historic=False):
    """Draw one domain's figure and write it to outdir, with its exports. Returns the HTML path."""
    domain = FIGURES[key]
    payload = build_payload(flows, domain, keep_historic)
    common.attach_links(payload)

    names = {"domain": domain, "domain_lc": domain.lower()}
    counts = {
        **common.subtitle_counts(payload),
        **names,
        "n_cross": sum(1 for n in payload["sat_nodes"] if n["cross_domain"]),
    }
    figure = {
        "page_title": PAGE_TITLE.format(**names),
        "title": TITLE.format(**names),
        "subtitles": [s.format(**counts) for s in SUBTITLES],
        **LAYOUT,
        "domain_prefix": DOMAIN_PREFIX,
        "ecv_scope": ECV_SCOPE.format(**names),
        "sat_scope": SAT_SCOPE.format(**names),
        "source": source,
    }

    print(f"{key}: {len(payload['sat_nodes'])} mission nodes, "
          f"{len(payload['ecv_nodes'])} ECV nodes, {len(payload['links'])} links")
    common.print_groups(payload)
    return common.write_figure(payload, figure, outdir / f"ecv-mission-{key}.html",
                               png=png, vector=vector, label=f"{key}: ")


# ---------- COMMAND LINE ----------
def parse_args(argv=None):
    """Define and parse the command-line options."""
    parser = argparse.ArgumentParser(
        description=__doc__.strip().split("\n\n")[0],
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "domain",
        nargs="?",
        default="all",
        choices=[*FIGURES, "all"],
        help="which domain to draw (default: all of them)",
    )
    common.add_common_options(parser)
    return parser.parse_args(argv)


def main(argv=None):
    """Read the workbook once, build the requested figures, open them."""
    args = parse_args(argv)
    workbook = common.resolve_workbook(args.workbook)
    print(f"reading {workbook}")
    flows = common.load_flows(workbook)
    common.check_mission_status(workbook, flows)

    keys = list(FIGURES) if args.domain == "all" else [args.domain]
    outdir = args.outdir.expanduser().resolve()
    written = [build_figure(key, flows, outdir, common.workbook_label(workbook), png=not args.no_png,
                            vector=not args.no_vector, keep_historic=args.keep_historic)
               for key in keys]
    if not args.no_open:
        common.open_in_browser(written)
    return 0


if __name__ == "__main__":
    sys.exit(main())
