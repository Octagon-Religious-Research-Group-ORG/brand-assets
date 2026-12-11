# A blotter sheet, drawn as a mosaic

**A redraw made for Tripp's project. ORG decides what it is used for.** It is not one of ORG's official files.
[`BRAND-GUIDELINES.md`](../BRAND-GUIDELINES.md) asks people not to redraw or recolour the mark. This sheet does both,
so it waits here for ORG's word before anyone prints or shares it.

<img src="blotter-25x25.png" width="480" alt="A square sheet of 625 small octagons. Their colours shift so the whole sheet shows one large octagon with eight coloured wedges.">

## What it is

A square sheet of small tabs, 25 by 25 on a 7.5 inch square.

- **Up close, every tab is a complete small mark.** It has ORG's octagon: eight wedges, a frame, spokes and a core
  with a light in it. In each of the tab's four corners sits one figure, with its head toward the corner.
- **From arm's length, the sheet is one picture.** The colours shift from tab to tab, so the whole sheet shows one
  large octagon. It is drawn the way a tab is: night round the outside, a frame, eight wedges between spokes, and a
  core with a light in it.
- **Nothing is white.** Every part of every tab has a colour.

## What is in this folder

| File | What it is |
|---|---|
| `make-blotter.py` | The script that draws the sheet |
| `blotter-25x25.svg` | The sheet as a drawing that can be opened and edited |
| `blotter-25x25.pdf` | The same drawing for print, exactly 7.5 by 7.5 inches |
| `blotter-25x25.png` | A picture to look at, 2400 pixels wide |

## How to make another

You need Python 3 and nothing else.

```sh
python3 -I make-blotter.py                  # 25 by 25 tabs on a 7.5 inch square
python3 -I make-blotter.py --grid 30        # 30 by 30, the common 900 tabs
python3 -I make-blotter.py --size 190mm     # another size: in, mm, cm or pt
python3 -I make-blotter.py --guides         # adds the perforation lines
python3 -I make-blotter.py --out my-sheet   # writes my-sheet.svg and my-sheet.pdf
```

Each run writes an SVG and a PDF. `--grid` takes 9 to 60. With `--guides` the perforation lines are a layer of their
own in both files, so a printer can show or hide them. The PNG here is the SVG opened in a browser and saved at
2400 pixels.

## Where the colours come from

Every fill is a mix of ORG's own tones. No other colour was added.

| Tone | Where it is from |
|---|---|
| `#5a43f0` `#9a4dff` `#d04ce8` `#e65aa8` `#f29a3a` `#e4d548` `#6fd84a` `#3ccfe0` | The eight wedges of ORG's profile banner, from the top, clockwise |
| `#100e1c` `#2a1f52` `#c9a4ff` | The night banner: its ground, its deep violet, its lavender |
| `#221d33` `#6b4fa0` `#f5f3fa` | The light banner: its ink, its violet, its paper |
| `#059669` `#064e3b` `#047857` `#d1fae5` | ORG's emerald row in the tones register that its proposals use |

A tab wears one of three looks, by where it sits in the large picture:

1. **Night.** Outside the large octagon. Dim wedges on a dark ground, with emerald for the lines and the figures.
2. **Light.** On the large octagon's frame and spokes. Pastel wedges on pale lavender, with violet lines and figures.
3. **Leaned.** Inside a large wedge. The tab keeps its eight colours in order, and each one leans toward that wedge's
   colour. A tab in the orange wedge runs from gold to red. A tab in the indigo wedge runs from blue to purple.

## Where the shapes come from

- **The octagon** is drawn from the eight wedge shapes of ORG's profile banner, in the same proportions.
- **The figure** is one of the sixteen seated figures in [`logo-original.jpeg`](../logo-original.jpeg), the one at
  the top. It was traced by hand as one clean outline, then placed four times in each tab.

## What was checked

- The PNG was counted pixel by pixel. No pixel is white or near white (0.00 percent). The lightest colour on the
  sheet is a pale lavender.
- The PDF is 540 by 540 points, which is 7.5 inches. Its picture matches the SVG.

## Good to know before printing

- The sheet has no bleed. The picture ends at the edge of the page.
- The colours are screen colours (RGB). A print shop will convert them, and they may shift a little.
- At 25 by 25 each tab is 0.3 inch wide, so a figure is a little over 1 millimetre tall.

## Who made it

A helper (Alfred · ClaudeCodeCLI · Anthropic [Fable-5.2]) made it on 2026-12-11 for Christopher, who looks after
these pages. All rights stay with ORG, as for everything in this repository.
