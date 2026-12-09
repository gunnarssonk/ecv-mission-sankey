# Embed codes

Paste one of these into a web page where the figure should appear, the same way
as a YouTube embed. Each figure is interactive: hover to see links, click to pin.
The figures are served by GitHub Pages from this repository, so a push to `main`
updates every page that embeds them.

The codes below are for a **dark page** such as the ESA website: white text and
a transparent background.

## Changing the code

| To | Change |
|---|---|
| use it on a white page | delete `&dark` from the address (keep `?embed`) |
| make it bigger | it already fills the page column (`width:100%`); give the column more room on the page itself |
| make it smaller | add `max-width:900px;` (or any width) inside `style="..."`; `margin:0 auto` keeps it centred |

`aspect-ratio` is the figure's width over its height, so the frame keeps the
right shape at any width. `width`, `height` and `frameborder` repeat the size
for websites that remove `style` from pasted code; the figure then shrinks to
fit rather than being cut off.

Static versions: `sankeys/png-dark/` and `sankeys/svg-dark/` for a dark page,
`sankeys/png/` and `sankeys/svg/` for a white one.

## All missions and ECVs

```html
<iframe src="https://gunnarssonk.github.io/ecv-mission-sankey/sankeys/html/ecv-mission.html?embed&dark"
        title="Satellite Missions to ESA CCI ECVs"
        width="100%" height="832" frameborder="0" loading="lazy"
        style="display:block; width:100%; height:auto; aspect-ratio:794/832; border:0; margin:0 auto"></iframe>
```

## Atmosphere

```html
<iframe src="https://gunnarssonk.github.io/ecv-mission-sankey/sankeys/html/ecv-mission-atmosphere.html?embed&dark"
        title="Satellite Missions to ESA CCI Atmosphere ECVs"
        width="100%" height="532" frameborder="0" loading="lazy"
        style="display:block; width:100%; height:auto; aspect-ratio:794/532; border:0; margin:0 auto"></iframe>
```

## Ocean

```html
<iframe src="https://gunnarssonk.github.io/ecv-mission-sankey/sankeys/html/ecv-mission-ocean.html?embed&dark"
        title="Satellite Missions to ESA CCI Ocean ECVs"
        width="100%" height="546" frameborder="0" loading="lazy"
        style="display:block; width:100%; height:auto; aspect-ratio:794/546; border:0; margin:0 auto"></iframe>
```

## Land

```html
<iframe src="https://gunnarssonk.github.io/ecv-mission-sankey/sankeys/html/ecv-mission-land.html?embed&dark"
        title="Satellite Missions to ESA CCI Land ECVs"
        width="100%" height="696" frameborder="0" loading="lazy"
        style="display:block; width:100%; height:auto; aspect-ratio:794/696; border:0; margin:0 auto"></iframe>
```

## Cryosphere

```html
<iframe src="https://gunnarssonk.github.io/ecv-mission-sankey/sankeys/html/ecv-mission-cryosphere.html?embed&dark"
        title="Satellite Missions to ESA CCI Cryosphere ECVs"
        width="100%" height="562" frameborder="0" loading="lazy"
        style="display:block; width:100%; height:auto; aspect-ratio:794/562; border:0; margin:0 auto"></iframe>
```

## Sentinel missions, coloured by mission

```html
<iframe src="https://gunnarssonk.github.io/ecv-mission-sankey/sankeys/html/ecv-mission-sentinel-by-mission.html?embed&dark"
        title="Sentinel Missions Observing the ESA CCI Essential Climate Variables, coloured by mission"
        width="100%" height="785" frameborder="0" loading="lazy"
        style="display:block; width:100%; height:auto; aspect-ratio:794/785; border:0; margin:0 auto"></iframe>
```

If a figure is rebuilt with more or fewer rows its height changes; the README
shows a short script that sizes each frame exactly.
