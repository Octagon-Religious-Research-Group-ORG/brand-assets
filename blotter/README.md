# Blotter sheets, in four designs

**Drawings made for Tripp's project: ideas for ORG's officers to choose from.** Nothing here is offered, sold or
promised, and none of it is one of ORG's official files. [`BRAND-GUIDELINES.md`](../BRAND-GUIDELINES.md) asks people
not to redraw or recolour the mark. These sheets do both, so they wait here for ORG's word before anyone prints or
shares them.

<img src="contact-sheet.png" width="720" alt="Four square sheets side by side, each at 30 by 30 tabs above and 10 by 10 tabs below: Mosaic, Facets, Wave and Circle.">

## The four designs

Each is a square sheet of small tabs. Up close every tab is a small finished picture; from across a room the whole
sheet is one larger picture. All four are made of ORG's octagon, its eight wedges, its seated figures and its
colours.

| Design | Up close, one tab | From across a room, the sheet |
|---|---|---|
| **Mosaic** (the first sheet) | ORG's octagon, with a seated figure in each corner | One large octagon, drawn the way a tab is: night round the outside, a frame, eight wedges, a core with a light in it |
| **Facets** | A cut jewel seen from above: an octagonal table with a seated figure in it, eight star facets, eight kites and sixteen girdle facets. The facets that face the middle of the sheet are lit | One large jewel in the eight colours with a pale table, glowing from its middle and dimmer toward its rim, on night |
| **Wave** | The octagon with its eight wedges cut apart by dark lines, and a figure sitting upright in its core | A wave rolling from corner to corner in curved crests: the octagons swell on the crests, shrink in the troughs and tip on the slopes, and the eight colours ride along with it |
| **Circle** | A regular octagon, a window onto the night: a star, a ray of colour, a piece of the large octagon, or one of the seated figures in its glow | At night, the large octagon glows in the middle with its eight wedges, a ray of each wedge's colour runs out to the edge across the perforations, and figures sit in a circle round it, heads out, as on ORG's own mark |

### Mosaic

The first sheet, at 25 by 25, is kept exactly as it was made. At 30 by 30 it is drawn the same way. At 10 by 10 a
line one tab wide would take most of the picture, so a small sheet draws its large octagon more simply: no spokes and
no inner frame, so the eight wedges meet colour to colour; a frame one tab wide all round, in which each tab keeps its
wedge's colours on ORG's light ground; and the light in the middle.

### Facets

Every tab is a small jewel, cut the way a brilliant is cut, with ORG's octagon as its table. The light sits above the
middle of the sheet, so in every tab the facets that face the middle are lit and the far ones are in shade, and which
facet flashes changes from tab to tab. Each jewel is one colour, the colour of the large jewel under the middle of its
tab; only where the large jewel's edge crosses a tab are the pieces outside it night. In each table sits one figure:
dark against the light near the middle of the sheet, light where the table is in shade. The large jewel is a pale
table in the middle and eight wedges in the eight colours, brightest under the light and dimmer toward its rim. Its
layout is the Mosaic's; what differs is the tab, and the light.

### Wave

The wave spreads in rings from a point beyond the top left corner, so its crests curve. On a crest the octagons are
large, in a trough small, and on the slopes between they tip one way and then the other, while the figures stay
upright. Every octagon keeps its eight colours in order and leans them toward the colour of the water it is in, and
the wave carries the eight colours from the top left corner to the bottom right. A 30 by 30 sheet has three crests and a
half; a 10 by 10 sheet has one and a half.

### Circle

One picture across the whole sheet, seen through a window in every tab. Every tab is a regular octagon: its four
corners are a deep shade of what lies under them, so the whole sheet is octagons and small squares, like leaded glass.
Sixteen figures sit round the octagon in pairs, one either side of each ray (eight, between the rays, on a small
sheet), each in a tab of its own, with a glow of the nearest ray's colour reaching into the tabs round it. The stars
fall one to a tab, each placed and sized by a fixed number, so the sheet is drawn the same on every run.

## Sizes

**These sizes are our best reading of the printer's two formats. They are for Tripp to confirm with the printer before
anything is printed.** The usual blotter sheet is 7.5 inches square. The first sheet fills it with 25 tabs of 0.3 inch;
the same 7.5 inches at 30 by 30 is quarter-inch tabs, and 10 by 10 at a quarter inch is a 2.5 inch sheet. No sheet
has bleed.

| Tabs | One tab | Sheet | Kept here |
|---|---|---|---|
| 30 by 30 (900 tabs) | 0.25 inch (6.35 mm) | 7.5 by 7.5 inches (190.5 mm) | all four designs |
| 25 by 25 (625 tabs) | 0.3 inch (7.62 mm) | 7.5 by 7.5 inches (190.5 mm) | the Mosaic, the first sheet |
| 10 by 10 (100 tabs) | 0.25 inch (6.35 mm) | 2.5 by 2.5 inches (63.5 mm) | all four designs |

The drawings are vectors, so another size costs nothing: `--tab 0.3in` gives 0.3 inch tabs at any grid (9 inches at 30
by 30, 3 inches at 10 by 10), and `--size` sets the whole sheet's side instead.

## What is in this folder

For every sheet there are three files. The SVG (the drawing, which can be opened and edited) and the PDF (for print,
at the exact size) are the true files. The PNG is a preview only: 1600 pixels wide and reduced to 256 colours, to keep
this public folder light. The first sheet's PNG is kept as it was made, 2400 pixels. The SVG and the PDF of every
sheet except the first carry the perforation lines as a layer of their own, named "Perforation guides", so a printer
can show or hide them; the previews show them.

| Design | 30 by 30 | 25 by 25 | 10 by 10 |
|---|---|---|---|
| Mosaic | `blotter-30x30.*` | `blotter-25x25.*` (no guides layer) | `blotter-10x10.*` |
| Facets | `blotter-facets-30x30.*` | | `blotter-facets-10x10.*` |
| Wave | `blotter-wave-30x30.*` | | `blotter-wave-10x10.*` |
| Circle | `blotter-circle-30x30.*` | | `blotter-circle-10x10.*` |

Also: `make-blotter.py`, the script that draws them all, and `contact-sheet.png` and `contact-sheet.pdf` (one page,
as a picture), the four designs side by side with their names.

## How to make each

You need Python 3 and nothing else.

```sh
python3 -I make-blotter.py                                     # the Mosaic, 25 by 25, exactly the first sheet
python3 -I make-blotter.py --grid 30 --guides                  # the Mosaic, 30 by 30 (7.5 inches), with the perforation layer
python3 -I make-blotter.py --grid 10 --guides                  # the Mosaic, 10 by 10 (2.5 inches)
python3 -I make-blotter.py --design facets --grid 30 --guides  # Facets; also --design wave or --design circle
python3 -I make-blotter.py --all                               # every sheet in this folder, as it is kept here
python3 -I make-blotter.py --design circle --grid 30 --tab 0.3in --out my-sheet   # another tab size, another name
```

| Option | What it does |
|---|---|
| `--design` | `mosaic` (the default), `facets`, `wave` or `circle` |
| `--grid N` | tabs along one side, 9 to 60 (default 25) |
| `--tab` | one tab's side, in in, mm, cm or pt (default 0.3 inch for 25 tabs, a quarter inch for any other grid) |
| `--size` | the whole sheet's side instead of `--tab` |
| `--guides` | adds the perforation lines, as a layer of their own |
| `--out` | where to write, without the ending (default `blotter-NxN` for the Mosaic, `blotter-DESIGN-NxN` for the others, beside the script) |
| `--all` | writes every SVG and PDF kept here again; each comes out byte for byte the same |

Each run writes an SVG and a PDF. The same options always give the same files: nothing is left to chance, the stars
of Circle included. The previews are the SVGs opened in a browser, saved at 1600 pixels and reduced to 256 colours,
and the contact sheet was put together from them; neither step is part of the script.

## Where the colours come from

Every fill is a mix of ORG's own tones. No other colour was added.

| Tone | Where it is from |
|---|---|
| `#5a43f0` `#9a4dff` `#d04ce8` `#e65aa8` `#f29a3a` `#e4d548` `#6fd84a` `#3ccfe0` | The eight wedges of ORG's profile banner, from the top, clockwise |
| `#100e1c` `#2a1f52` `#c9a4ff` | The night banner: its ground, its deep violet, its lavender |
| `#221d33` `#6b4fa0` `#f5f3fa` | The light banner: its ink, its violet, its paper |
| `#059669` `#064e3b` `#047857` `#d1fae5` | ORG's emerald row in the tones register that its proposals use |

In the Mosaic a tab wears one of three looks, by where it sits in the large picture:

1. **Night.** Outside the large octagon. Dim wedges on a dark ground, with emerald for the lines and the figures.
2. **Light.** On the large octagon's frame and spokes. Pastel wedges on pale lavender, with violet lines and figures.
3. **Leaned.** Inside a large wedge. The tab keeps its eight colours in order, and each one leans toward that wedge's
   colour. A tab in the orange wedge runs from gold to red. A tab in the indigo wedge runs from blue to purple.

Facets and Circle use the eight colours as they are, shaded or mixed toward the night; Wave leans them, as the
Mosaic does, toward the colour of its band.

## Where the shapes come from

- **The octagon** is drawn from the eight wedge shapes of ORG's profile banner, in the same proportions.
- **The figure** is one of the sixteen seated figures in [`logo-original.jpeg`](../logo-original.jpeg), the one at
  the top. It was traced by hand as one clean outline, then placed in every design: four times in a Mosaic tab, once
  in a Facets or Wave tab, and sixteen times (eight on a small sheet) round Circle's octagon.
- **The jewel** of Facets is ORG's octagon cut as a brilliant is cut: the octagon is its table and its girdle.

## What was checked

- **The first sheet is unchanged.** `blotter-25x25.svg`, `.pdf` and `.png` are byte for byte the files of 2026-12-11,
  and `python3 -I make-blotter.py` still writes the same SVG and PDF.
- **Every sheet is the same on every run.** `--all` was run again in another place: all 18 SVG and PDF files were
  equal.
- **No white.** Every sheet was counted pixel by pixel, both the full 1600 pixel render and the preview kept here: no
  pixel has every channel at 220 or more (0.00 percent on all eight new sheets), and nothing is left unpainted.
- **The PDFs match.** 7.5 inches is 540 by 540 points and 2.5 inches 180 by 180. Each PDF's picture was compared with its
  SVG's at 1200 pixels: they differ only at edges and on the perforation lines, which the PDF viewer draws a little
  heavier.
- **The SVGs stand alone.** Each opens on its own: no linked font, no linked picture, nothing fetched.
- **Every design was looked at** whole and with one tab enlarged, at 30 and at 10 tabs.
- **The folder is light.** With the previews at 1600 pixels it comes to about 11.2 MB in 31 files.

## Good to know before printing

- No sheet has bleed. The picture ends at the edge of the page.
- The colours are screen colours (RGB). A print shop will convert them, and they may shift a little.
- The perforation lines are drawn on a layer of their own. If the perforation should not be printed, hide that layer.
- At a quarter inch a tab, a Mosaic figure is a little over 1 millimetre tall, a Facets figure about 1.7, a Wave
  figure 0.8 to 1.6 (it grows with its octagon), and a Circle figure about 4.6.

## Who made it

A helper (Alfred · ClaudeCodeCLI · Anthropic [Fable-5.2]) made the Mosaic on 2026-12-11, and a helper
(Alfred · ClaudeCodeCLI · Anthropic [Opus-5.5]) made the other three designs and the two new sizes on 2026-12-12,
both for Christopher, who looks after these pages. All rights stay with ORG, as for everything in this repository.
