# Satellite missions and the ESA CCI Essential Climate Variables

Sankey figures showing which satellite missions supply which ESA Climate Change
Initiative (CCI) Essential Climate Variables (ECVs). The figures are drawn from
the link table in `data/ecv-mission-sankey_v1.0.xlsx` and written to
`sankeys/` as interactive HTML, each with a static PNG, PDF and SVG, one folder
per format. Each also comes drawn for a dark page: the HTML with `?dark`, plus a
PNG and an SVG with a transparent background.

<a href="https://gunnarssonk.github.io/ecv-mission-sankey/sankeys/html/ecv-mission.html">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="sankeys/png-dark/ecv-mission-dark.png">
    <img src="sankeys/png/ecv-mission.png" width="794"
         alt="Sankey figure linking 33 satellite missions, grouped by agency, to the 33 ESA CCI Essential Climate Variable projects they supply">
  </picture>
</a>

**[Open the interactive figure](https://gunnarssonk.github.io/ecv-mission-sankey/sankeys/html/ecv-mission.html)**: hover a mission or an ECV to see its links, click to pin. Embed codes for every figure are in [EMBED.md](EMBED.md).

## Making the figures

You need Python 3 with `pandas` and `openpyxl`. With conda, `environment.yml`
sets this up:

```
conda env create -f environment.yml
conda activate ecv-mission-sankey
```

The PNG, PDF and SVG also need Chrome or Chromium; without it the HTML is still
written.

To rebuild every figure at once:

```
python src/build_all.py
```

Or make one figure at a time:

| Command | Draws |
|---|---|
| `python src/ecv-mission.py` | every mission and every ECV in one figure |
| `python src/ecv-mission-domain.py [atmosphere\|ocean\|land\|cryosphere\|all]` | one figure per ECV domain |
| `python src/ecv-mission-select.py sentinel` | only the missions you name |

`ecv-mission-select.py --list` prints the mission names you can choose from.
Every script takes `--help`, `--outdir DIR`, `--no-open`, `--no-png` and
`--no-vector`.

Each figure is written in these forms, each in its own folder of `sankeys/`:

| Folder | Use it for |
|---|---|
| `html/` | the interactive figure, on screen or embedded in a web page; add `?dark` to its address for a dark page |
| `png/` | a picture at twice screen resolution |
| `pdf/` | print and reports; sharp at any size, fonts included |
| `svg/` | slides and further editing; sharp at any size |
| `png-dark/` | the PNG for a dark page: light text, transparent background |
| `svg-dark/` | the SVG for a dark page: light text, transparent background |

Each run also checks the links against the workbook's `Mission Status` sheet,
which is kept in step by hand. It warns when a mission marked Retired still has
links that are not Historic, and when a drawn mission is missing from the sheet.

## Reading the figures

- **Left:** satellite missions, grouped by agency. **Right:** ECV projects,
  grouped by domain. A line is a link: the mission supplies that ECV project.
- **Solid line:** direct, the mission's own observations feed the CCI ECV
  product. **Dashed line:** derived, the mission contributes through another
  CCI product.
- **Number in brackets after a mission or an ECV project:** its number of links
  in that figure, direct and derived together. After a group name, the number
  is the count of missions or ECV projects in the group.
- **Rows are missions or satellite series, not single satellites.** Sentinel-3A
  and -3B share the Sentinel-3 row, and the successive Landsat satellites share
  the Landsat row. The same holds for MetOp, Meteosat (MSG), Jason-1/2/3 and
  the other grouped names.

## What the figures leave out

Not every row of the workbook is drawn.

- **Rows with `include` other than `Y`.** This is the workbook's own switch.
- **Historic links**, from missions that are no longer operating. Pass
  `--keep-historic` to draw them. In workbook v1.0 they are all set to
  `include = N` as well, so that flag alone does not bring them back.

In workbook v1.0 this leaves 166 links between 33 missions and 33 ECV projects.

The figures show only each link and its type. The workbook's review and
provenance columns are not written into them. The note under each figure gives the
mapping version (`Mapping v1.0`), taken from the workbook's file name.

Each figure also carries a short summary for screen readers: its title, the
first sentence of its subtitle and the workbook it was drawn from.

## The interactive HTML

- Hover over a mission, an ECV or a link: its links stay lit and the rest of the
  figure fades. A small card sums up what is connected.
- Click to pin the view. The card then lists every connected mission or ECV.
  Click elsewhere or press Esc to clear.
- In a pinned card, each ECV project name is a link to its CCI project page.
  The links are listed in `data/ecv-mission-links.csv`.
- A mission's card shows its years from the workbook's `Mission Status` sheet,
  e.g. Sentinel-6 (2020–present). For a series row such as Landsat it is the
  first launch of the series.
- Agency headers, domain headers and legend entries work the same way.
- It also works from the keyboard (Tab, Enter, Esc) and by touch.

To put a figure on a web page, give its HTML file a web address (the figures in
this repository are served by GitHub Pages; [EMBED.md](EMBED.md) has the code for
each), then paste an embed code like this where the figure should appear:

```html
<iframe src="https://YOUR-SITE/path/ecv-mission.html?embed&dark"
        title="Satellite missions observing the ESA CCI Essential Climate Variables"
        width="100%" height="832" frameborder="0" loading="lazy"
        style="display:block; width:100%; height:auto; aspect-ratio:794/832; border:0; margin:0 auto"></iframe>
```

- `?embed` drops the page background and lets the figure fill the frame.
- `&dark` draws it for a dark page: light text, no background of its own. Leave
  it out for a white page.
- The frame's width sets the figure's size: `width:100%` fills the page column.
  To keep it smaller, add for example `max-width:900px`; `margin:0 auto` centres it.
- `aspect-ratio` keeps the frame the right height at any width; it is the
  figure's width over its height.
- `width`, `height` and `frameborder` repeat the size for websites that remove
  `style` from what is pasted in. The figure then shrinks to fit its frame
  rather than being cut off.

The figure heights change with the workbook, so for an exact fit add this once
to the page and each figure sets its own height:

```html
<script>
  addEventListener("message", e => {
    if (e.data?.type !== "ecv-mission:height") return;
    for (const f of document.querySelectorAll("iframe"))
      if (f.contentWindow === e.source) f.style.height = e.data.height + "px";
  });
</script>
```

Each HTML file is self-contained and needs no internet connection.

## Where things are

| Path | What it is |
|---|---|
| `data/` | the workbook: sheets `README`, `Sankey` (the link table) and `Mission Status` |
| `data/ecv-mission-links.csv` | the web page each ECV project links to in a pinned card (`kind`, `name`, `url`) |
| `src/ecv-mission*.py` | the three scripts: which rows each draws, its wording and its row spacing |
| `src/build_all.py` | runs the three scripts to rebuild every figure |
| `src/ecv_mission_common.py` | what the three scripts share: reading the workbook, ordering, exporting |
| `src/ecv-mission-template.html` | how the figures are drawn, shared by the three scripts |
| `src/ecv-mission-interactive.html` | the hover and click-to-pin behaviour, shared by the three scripts |
| `vendor/` | the D3 selection library, built into each figure |
| `sankeys/` | the figures, in `html/`, `png/`, `pdf/` and `svg/` |
| `environment.yml` | the conda environment: Python, `pandas`, `openpyxl` |

To change what a figure says, edit `TITLE` and `SUBTITLES` near the top of its
script; `LAYOUT` next to them sets its row spacing. To change how all figures
are drawn (colours, sizes, the note under the figure), edit the constants at the
top of the `<script>` in `src/ecv-mission-template.html`. The agency group
names are `AGENCY_LABELS` in `src/ecv_mission_common.py`.

## Licence

MIT, see `LICENSE`.
