#!/usr/bin/env python3
"""
Rebuilds every Satellite - ECV Sankey in one go: the full figure, the four
domain figures and the Sentinel figure, coloured by mission.

Each figure is still made by its own script (ecv-mission.py,
ecv-mission-domain.py, ecv-mission-select.py); this runs them in turn with
the same options and stops at the first one that fails. The figures are not
opened in a browser.

Functions:
- parse_args(argv): Defines and parses the command-line options.
- main(argv): Runs each script in RUNS and reports what failed.

Getting started:
- Run: python src/build_all.py [--workbook PATH] [--outdir DIR] [--no-png] [--no-vector] [--keep-historic]
- To add a figure to the set, add a line to RUNS: the script and its own arguments.
"""

import argparse
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

# ---------- FIGURES ----------
# One line per run: the script, then the arguments that pick its figure.
RUNS = [
    ("ecv-mission.py", []),
    ("ecv-mission-domain.py", ["all"]),
    ("ecv-mission-select.py", ["sentinel", "--colour-by", "mission", "--name", "sentinel-by-mission"]),
]


def parse_args(argv=None):
    """Define and parse the command-line options: the ones every script takes, passed on to each."""
    parser = argparse.ArgumentParser(
        description=__doc__.strip().split("\n\n")[0],
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--workbook", type=Path, help="path to the workbook (default: the repository's data directory)")
    parser.add_argument("--outdir", type=Path, help="directory to write the figures into (default: the repository's sankeys directory)")
    parser.add_argument("--keep-historic", action="store_true", help="also draw the historic links")
    parser.add_argument("--no-png", action="store_true", help="skip the PNG exports")
    parser.add_argument("--no-vector", action="store_true", help="skip the PDF and SVG exports")
    return parser.parse_args(argv)


def main(argv=None):
    """Run each script in RUNS with the shared options; stop at the first that fails."""
    args = parse_args(argv)
    shared = ["--no-open"]
    if args.workbook:
        shared += ["--workbook", str(args.workbook)]
    if args.outdir:
        shared += ["--outdir", str(args.outdir)]
    shared += [flag for flag, on in (("--keep-historic", args.keep_historic), ("--no-png", args.no_png),
                                      ("--no-vector", args.no_vector)) if on]

    for script, own in RUNS:
        print(f"\n=== {script} {' '.join(own)}".rstrip(), flush=True)   # before the script's own output
        result = subprocess.run([sys.executable, str(HERE / script), *own, *shared])
        if result.returncode != 0:
            print(f"\nerror: {script} {' '.join(own)} failed (exit code {result.returncode}); later figures not built")
            return result.returncode
    print(f"\nbuilt all {len(RUNS)} runs")
    return 0


if __name__ == "__main__":
    sys.exit(main())
