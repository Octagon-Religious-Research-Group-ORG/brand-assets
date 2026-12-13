#!/usr/bin/env python3
"""make-blotter.py: a square blotter sheet for ORG, drawn as a mosaic.

    python3 -I make-blotter.py                     25 x 25 tabs on a 7.5 inch square
    python3 -I make-blotter.py --grid 30           30 x 30 tabs (the common 900)
    python3 -I make-blotter.py --size 190mm        another sheet size (in, mm, cm or pt)
    python3 -I make-blotter.py --guides            adds the perforation lines, as a layer of their own
    python3 -I make-blotter.py --out /tmp/sheet    writes /tmp/sheet.svg and /tmp/sheet.pdf

Standard library only. It writes two files that hold the same drawing: an SVG, and a PDF at the exact size for print.

Every tab is a complete small mark: ORG's octagon (eight wedges, a frame, spokes, a core with a light in it), and in
each of the tab's four corners one seated figure with its head toward the corner. The fills shift from tab to tab,
so that from arm's length the whole sheet is one large octagon. The sheet is drawn the way a tab is: night round
the outside, a frame one tab wide, eight wedges between spokes, an inner frame, a core with a light in it.

Where things come from:
  the octagon   the eight wedge polygons of ORG's profile banner (.github, profile/assets/banner-prism.svg)
  the figure    one of the sixteen seated figures of logo-original.jpeg, redrawn by hand as one clean path
  the colours   the banner's eight wedge colours, the night and paper tones of ORG's two banners, and ORG's
                emerald row in my-template's TONES.md. Every fill is a mix of those; nothing is white.

A redraw made for Tripp's project. ORG decides what it is used for.
"""
import argparse
import math
import os
import sys
import zlib

# ---------------------------------------------------------------- ORG's own tones
WEDGE_HEX = ["5a43f0", "9a4dff", "d04ce8", "e65aa8", "f29a3a", "e4d548", "6fd84a", "3ccfe0"]  # w0..w7, from the top, clockwise
NIGHT, DEEP_VIOLET, INK = "100e1c", "2a1f52", "221d33"        # banner-night.svg's ground and deep violet; banner-prism.svg's ink
ACCENT, PAPER, LAVENDER = "6b4fa0", "f5f3fa", "c9a4ff"         # the core's violet and the light banner's paper; the night banner's lavender
EMERALD, EMERALD_DEEP, EMERALD_MID, EMERALD_TINT = "059669", "064e3b", "047857", "d1fae5"  # TONES.md, the O-R-G row

# ---------------------------------------------------------------- one tab, on a 100 x 100 square
TAB = 100.0
K = math.tan(math.pi / 8)
AP = 46.0                    # the octagon's apothem: centre to the middle of a flat side
AP_IN = AP * 37.0 / 122.0    # the inner octagon, in the banner's own proportion (37 of 122)
LINE = 2.4                   # the frame and the spokes
DOT = 5.2                    # the core's light
FIG_H = 18.4                 # the figure's height
FIG_HEAD = 3.4               # from the tab's corner to the top of the head (room for a perforation hole)
EPS = 0.2                    # the corner squares overlap by this much, so no hairline shows between them

# ---------------------------------------------------------------- the seated figure
# Redrawn from the figure at the top of logo-original.jpeg (the one above the indigo wedge), measured on an
# eight-times enlargement: x from the figure's centre line, y from its base (negative is up). The right half of
# the outline, from the top of the head down to the dip between the feet; the left half is its mirror.
FIG_UNITS = 560.0
FIG_HALF = [
    ("M", (0, -560)),
    ("C", (31, -560), (56, -522), (56, -482)),      # the head
    ("C", (56, -455), (46, -440), (34, -428)),
    ("L", (34, -410)),                               # the neck
    ("C", (36, -390), (85, -386), (104, -376)),     # the shoulder
    ("C", (125, -366), (132, -330), (137, -296)),
    ("C", (141, -262), (148, -232), (158, -204)),   # the arm
    ("C", (166, -182), (186, -172), (192, -150)),
    ("C", (196, -138), (206, -130), (218, -126)),   # the hand on the knee
    ("C", (232, -120), (236, -98), (231, -82)),
    ("C", (225, -54), (196, -30), (156, -15)),      # the knee, round to the folded legs
    ("C", (124, -3), (88, 2), (60, -6)),
    ("C", (36, -12), (16, -26), (0, -27)),
]
# The opening between the right arm and the body; the left one is its mirror.
FIG_GAP = [
    ("M", (93, -292)),
    ("C", (84, -262), (74, -226), (72, -188)),
    ("C", (71, -166), (76, -146), (92, -134)),
    ("C", (112, -126), (150, -126), (160, -140)),
    ("C", (164, -150), (150, -172), (138, -190)),
    ("C", (124, -212), (104, -262), (93, -292)),
]


def _cubics(segs):
    """Path segments as a list of cubic curves (p0, c1, c2, p3)."""
    out, cur = [], None
    for s in segs:
        if s[0] == "M":
            cur = s[1]
        elif s[0] == "L":
            p = s[1]
            out.append((cur, (cur[0] + (p[0] - cur[0]) / 3, cur[1] + (p[1] - cur[1]) / 3),
                        (cur[0] + 2 * (p[0] - cur[0]) / 3, cur[1] + 2 * (p[1] - cur[1]) / 3), p))
            cur = p
        else:
            out.append((cur, s[1], s[2], s[3]))
            cur = s[3]
    return out


def _mirror(cubics):
    m = lambda p: (-p[0], p[1])
    return [(m(p3), m(c2), m(c1), m(p0)) for p0, c1, c2, p3 in reversed(cubics)]


def figure_loops():
    """The figure as three closed loops of cubics, in units of its own height: the outline, then the two openings."""
    s = 1.0 / FIG_UNITS
    sc = lambda loop: [tuple((p[0] * s, p[1] * s) for p in c) for c in loop]
    half, gap = _cubics(FIG_HALF), _cubics(FIG_GAP)
    return [sc(half + _mirror(half)), sc(gap), sc(_mirror(gap))]


FIG_LOOPS = figure_loops()


def corner_matrix(i, side, head, height):
    """Where the figure of corner i sits (0 top right, then clockwise) on a square from 0 to side:
    the matrix (a, b, c, d, e, f) that takes the figure's own units to the square, head toward the corner."""
    cx, cy = [(side, 0.0), (side, side), (0.0, side), (0.0, 0.0)][i]
    ang = math.radians(45 + 90 * i)
    ux, uy = math.sin(ang), -math.cos(ang)            # the way the head points
    bx, by = cx - ux * (head + height), cy - uy * (head + height)
    ca, sa = math.cos(ang) * height, math.sin(ang) * height
    return (ca, sa, -sa, ca, bx, by)


def apply(m, p):
    a, b, c, d, e, f = m
    return (a * p[0] + c * p[1] + e, b * p[0] + d * p[1] + f)


# ---------------------------------------------------------------- one tab's pieces
NORMALS = [(math.sin(math.radians(45 * k)), -math.cos(math.radians(45 * k))) for k in range(8)]
SPOKES = [(math.sin(math.radians(45 * k + 22.5)), -math.cos(math.radians(45 * k + 22.5))) for k in range(8)]


def octagon(a, c=50.0):
    """An octagon with flat sides up, down, left and right, from the left end of the top side, clockwise."""
    k = a * K
    return [(c - k, c - a), (c + k, c - a), (c + a, c - k), (c + a, c + k),
            (c + k, c + a), (c - k, c + a), (c - a, c + k), (c - a, c - k)]


OUT, INN = octagon(AP), octagon(AP_IN)
SHAPES = []          # (id, kind, geometry), in the order they are painted
for i, (x, y) in enumerate([(50, 0), (50, 50), (0, 50), (0, 0)]):       # the four corner squares, top right first
    SHAPES.append(("q%d" % i, "rect", (x - EPS, y - EPS, 50 + 2 * EPS, 50 + 2 * EPS)))
for i in range(8):                                                       # the eight wedges, from the top, clockwise
    SHAPES.append(("w%d" % i, "poly", [INN[i], OUT[i], OUT[(i + 1) % 8], INN[(i + 1) % 8]]))
SHAPES.append(("c", "poly", INN))                                        # the inner octagon
SHAPES.append(("l", "lines", None))                                      # the frame, the spokes, the inner frame
SHAPES.append(("o", "circle", (50, 50, DOT)))                            # the core's light
for i in range(4):                                                       # the four figures
    SHAPES.append(("f%d" % i, "figure", corner_matrix(i, TAB, FIG_HEAD, FIG_H)))


# ---------------------------------------------------------------- colour: OKLab, so mixes stay clean
def _lin(c):
    c /= 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _gam(c):
    c = min(1.0, max(0.0, c))
    return 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055


def lab(hexrgb):
    r, g, b = (_lin(int(hexrgb[i:i + 2], 16)) for i in (0, 2, 4))
    l = (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b) ** (1 / 3)
    m = (0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b) ** (1 / 3)
    s = (0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b) ** (1 / 3)
    return (0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
            1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
            0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s)


def linear(c):
    l = (c[0] + 0.3963377774 * c[1] + 0.2158037573 * c[2]) ** 3
    m = (c[0] - 0.1055613458 * c[1] - 0.0638541728 * c[2]) ** 3
    s = (c[0] - 0.0894841775 * c[1] - 1.2914855480 * c[2]) ** 3
    return (4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
            -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
            -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s)


def hexa(c):
    return "%02x%02x%02x" % tuple(int(round(255 * _gam(v))) for v in linear(c))


def mix(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def lch(c):
    return c[0], math.hypot(c[1], c[2]), math.atan2(c[2], c[1])


def from_lch(L, C, h):
    """Back to OKLab, with the chroma let down until the colour can be shown."""
    for _ in range(60):
        c = (L, C * math.cos(h), C * math.sin(h))
        if all(-0.0005 <= v <= 1.0005 for v in linear(c)):
            break
        C *= 0.95
    return c


W = [lab(h) for h in WEDGE_HEX]
C_NIGHT, C_DEEP, C_INK, C_ACCENT, C_PAPER, C_LAV = (lab(h) for h in (NIGHT, DEEP_VIOLET, INK, ACCENT, PAPER, LAVENDER))
C_EM, C_EM_DEEP, C_EM_MID, C_EM_TINT = (lab(h) for h in (EMERALD, EMERALD_DEEP, EMERALD_MID, EMERALD_TINT))
# What a wedge colour deepens toward: its cooler neighbour, so yellow goes to amber and not to olive.
SHADE = [W[0], W[0], W[1], W[2], W[3], W[4], C_EM_MID, W[0]]


def lean(i, toward, turn, keep_c, keep_l):
    """Wedge i's own colour, leaned toward another: its hue turned part of the way round to that colour's hue
    (turn 0 keeps it, 1 takes it over), its chroma and lightness mixed. Leaning the hue, not mixing straight
    across, keeps every wedge a clear colour: two opposite colours mixed straight across make grey."""
    Li, Ci, hi = lch(W[i])
    Lt, Ct, ht = lch(toward)
    d = (hi - ht + math.pi) % (2 * math.pi) - math.pi
    return from_lch(Lt + (Li - Lt) * keep_l, Ct + (Ci - Ct) * keep_c, ht + d * (1 - turn))


def deepen(c, light, chroma):
    """The same hue, darker and nearly as strong: a deep jewel tone, not a greyed one."""
    L, C, h = lch(c)
    return from_lch(L * light, C * chroma, h)


# ---------------------------------------------------------------- the large picture: the sheet as one tab
# Seen from arm's length each tab is one tessera. The sheet is drawn the way a tab is: night round the outside,
# the frame, eight wedges between spokes, an inner frame and a core with a light in it. A tab on one of the large
# lines wears ORG's light look; a tab inside a large wedge leans its own eight colours toward that wedge's colour;
# a tab outside wears ORG's night look, with emerald for its lines and figures.
def rings(n):
    """The large octagon's frame and inner frame, as distances from the centre in tabs, each on a row of tabs."""
    outer = n / 2.0 - 1.5                            # the row next to the outermost one, as a tab's own frame sits
    step = 0.0 if n % 2 else 0.5
    inner = max(1.0 + step, round(outer * 37.0 / 122.0 - step) + step)
    return outer, inner


def place(col, row, n):
    """Where a tab is in the large picture: (kind, sector, depth). kind is night, line, wedge, core or light.
    A large line is one tab wide and steps the way a drawn line of squares steps: one tab for each row it crosses."""
    outer, inner = rings(n)
    x, y = col + 0.5 - n / 2.0, row + 0.5 - n / 2.0
    dots = [nx * x + ny * y for nx, ny in NORMALS]
    j = max(range(8), key=lambda k: (round(dots[k], 6), -k))
    r = dots[j]
    side = 0.5 if j % 2 == 0 else 0.5 * math.cos(math.pi / 4)        # a flat side, or a slanted one
    if r > outer + side - 1e-6:
        return "night", j, r - outer
    if abs(r - outer) < side - 1e-6:
        return "line", j, 0.0
    if r < inner - side + 1e-6:
        d = math.hypot(x, y)
        return ("light" if d < 0.9 else "core"), j, d
    if abs(r - inner) < side - 1e-6:
        return "line", j, 0.0
    near = min(r - inner, outer - r)
    for sx, sy in SPOKES:
        if sx * x + sy * y > 0:
            d = abs(sx * y - sy * x)
            if d < 0.5 * math.cos(math.pi / 8) - 1e-6:
                return "line", j, 0.0
            near = min(near, d)
    return "wedge", j, near


SMALL = 16          # below this many tabs a side, the large octagon is drawn the small way (place_small)


def place_small(col, row, n):
    """place() for a small sheet. At 10 tabs a side, lines one tab wide would take most of the picture and leave each
    wedge a tab or two. So the large octagon drops its spokes and its inner frame, and its wedges meet colour to
    colour; its frame is the outermost ring of tabs, drawn as a rim: the wedge's own colours on ORG's light ground,
    so the frame reads as light and the wedges still run out to the edge. The middle tabs are the light in the core."""
    x, y = col + 0.5 - n / 2.0, row + 0.5 - n / 2.0
    dots = [nx * x + ny * y for nx, ny in NORMALS]
    j = max(range(8), key=lambda k: (round(dots[k], 6), -k))
    r, half = dots[j], n / 2.0
    if r > half + 1e-6:
        return "night", j, r - (half - 0.5)
    if r > half - 1.0 + 1e-6:
        return "rim", j, 0.0
    d = math.hypot(x, y)
    if d < 1.0:
        return "light", j, d
    return "wedge", j, 1.0


def tab_colours(col, row, n):
    """The fill of every piece of the tab in column col, row row of an n x n sheet, as hex strings."""
    kind, j, depth = (place_small if n < SMALL else place)(col, row, n)
    hue = W[j]
    out = {}
    if kind == "night":                       # the mark as it is on ORG's night ground, with emerald for its light
        g = math.exp(-((depth - 1.0) / 1.7) ** 2)                 # the frame's glow, fading outward
        far = smooth((depth - 1.0) / (n * 0.26))
        sky = mix(mix(C_EM_DEEP, C_NIGHT, 0.35 + 0.45 * far), mix(C_EM_MID, hue, 0.35), 0.40 * g)
        for i in range(8):
            out["w%d" % i] = lean(i, sky, 0.12, 0.56 + 0.12 * g, 0.27 + 0.13 * g)
        ground = mix(sky, C_NIGHT, 0.45)
        heart = mix(C_ACCENT, sky, 0.40)
        glow = mix(C_EM, C_EM_TINT, 0.20 + 0.50 * g)
    elif kind in ("line", "light"):           # the mark as it is on ORG's light ground: paper, pastel, violet ink
        paper = mix(mix(C_LAV, C_PAPER, 0.48), hue, 0.10 if kind == "line" else 0.0)
        for i in range(8):
            out["w%d" % i] = mix(W[i], C_PAPER, 0.54)
        ground = paper
        heart = mix(paper, C_PAPER, 0.25)
        glow = mix(C_ACCENT, C_INK, 0.25)
    elif kind == "rim":                       # a small sheet's frame: the wedge's leaning colours on the light ground
        body = mix(hue, C_PAPER, 0.10)
        for i in range(8):
            out["w%d" % i] = lean(i, body, 0.66, 0.50, 0.26)
        ground = mix(mix(C_LAV, C_PAPER, 0.48), hue, 0.12)
        heart = mix(ground, C_PAPER, 0.25)
        glow = mix(C_ACCENT, C_INK, 0.25)
    else:                                     # inside a large wedge, or the core: the eight colours lean to one
        if kind == "core":
            hue = mix(mix(W[0], C_PAPER, 0.38), mix(C_ACCENT, C_DEEP, 0.35), smooth((depth - 0.8) / 1.5))
            shade, deep = C_DEEP, 0.0
        else:
            shade, deep = SHADE[j], 0.035 * min(depth, 3.0)       # a little deeper toward the middle of a wedge
        body = mix(hue, C_NIGHT, 0.08 + deep)
        for i in range(8):
            out["w%d" % i] = lean(i, body, 0.66, 0.50, 0.26)
        ground = deepen(mix(hue, shade, 0.45), 0.64 - deep, 0.92)
        heart = mix(body, C_PAPER, 0.22)
        glow = mix(hue, C_PAPER, 0.56)
    for i in range(4):
        out["q%d" % i] = ground
        out["f%d" % i] = glow
    out["c"], out["l"], out["o"] = heart, glow, glow
    return dict((k, hexa(v)) for k, v in out.items())


# ---------------------------------------------------------------- writing: numbers, SVG, PDF
def num(v):
    s = ("%.2f" % v).rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def svg_path(loops, m):
    d = []
    for loop in loops:
        p = apply(m, loop[0][0])
        d.append("M%s %s" % (num(p[0]), num(p[1])))
        for _, c1, c2, p3 in loop:
            d.append("C" + " ".join("%s %s" % (num(x), num(y)) for x, y in (apply(m, q) for q in (c1, c2, p3))))
        d.append("Z")
    return "".join(d)


GUIDE_GAP = TAB / 20.0       # from one perforation dot to the next


def write_svg(path, n, size_pt, guides, tabs):
    side = n * TAB
    inch = num(size_pt / 72.0)
    pts = lambda poly: " ".join("%s,%s" % (num(x), num(y)) for x, y in poly)
    o = ['<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
         'xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" '
         'width="%sin" height="%sin" viewBox="0 0 %s %s" role="img" aria-labelledby="sheet-title sheet-desc">'
         % (inch, inch, num(side), num(side)),
         '<title id="sheet-title">ORG blotter sheet, %d by %d tabs</title>' % (n, n),
         '<desc id="sheet-desc">A square sheet of %d tabs. Every tab is ORG\'s octagon with a seated figure in each of '
         'its four corners, head toward the corner. The fills shift from tab to tab, so the whole sheet reads as one large '
         'octagon. A redraw made for Tripp\'s project: ORG decides what it is used for.</desc>' % (n * n),
         "<defs>"]
    for sid, kind, geo in SHAPES:
        if kind == "rect":
            o.append('<rect id="%s" x="%s" y="%s" width="%s" height="%s"/>' % ((sid,) + tuple(num(v) for v in geo)))
        elif kind == "poly":
            o.append('<polygon id="%s" points="%s"/>' % (sid, pts(geo)))
        elif kind == "circle":
            o.append('<circle id="%s" cx="%s" cy="%s" r="%s"/>' % ((sid,) + tuple(num(v) for v in geo)))
        elif kind == "figure":
            o.append('<path id="%s" fill-rule="evenodd" d="%s"/>' % (sid, svg_path(FIG_LOOPS, geo)))
        else:
            spokes = "".join("M%s %sL%s %s" % (num(INN[i][0]), num(INN[i][1]), num(OUT[i][0]), num(OUT[i][1])) for i in range(8))
            o.append('<g id="%s" fill="none" stroke-width="%s" stroke-linejoin="round" stroke-linecap="round">'
                     '<polygon points="%s"/><polygon points="%s"/><path d="%s"/></g>' % (sid, num(LINE), pts(OUT), pts(INN), spokes))
    o.append("</defs>")
    o.append('<rect width="%s" height="%s" fill="#%s"/>' % (num(side), num(side), NIGHT))
    o.append('<g id="artwork" inkscape:groupmode="layer" inkscape:label="Artwork">')
    for col, row, fills in tabs:
        o.append('<g transform="translate(%s %s)">' % (num(col * TAB), num(row * TAB)) + "".join(
            '<use xlink:href="#%s" %s="#%s"/>' % (sid, "stroke" if sid == "l" else "fill", fills[sid]) for sid, _, _ in SHAPES) + "</g>")
    o.append("</g>")
    if guides:
        d = "".join("M%s 0V%sM0 %sH%s" % (num(i * TAB), num(side), num(i * TAB), num(side)) for i in range(1, n))
        o.append('<g id="perforation-guides" inkscape:groupmode="layer" inkscape:label="Perforation guides" fill="none" stroke-linecap="round">'
                 '<path d="%s" stroke="#%s" stroke-width="1.5"/>'
                 '<path d="%s" stroke="#%s" stroke-width="1.5" stroke-dasharray="0 %s"/></g>' % (d, NIGHT, d, EMERALD_TINT, num(GUIDE_GAP)))
    o.append("</svg>")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(o) + "\n")


def pdf_shape(kind, geo):
    """One piece as PDF path operators, in tab units (y down; the page turns it over once)."""
    f = lambda *v: " ".join(num(x) for x in v)
    closed = lambda poly: " ".join("%s %s" % (f(x, y), "m" if i == 0 else "l") for i, (x, y) in enumerate(poly)) + " h"
    if kind == "rect":
        return "%s re f" % f(*geo)
    if kind == "poly":
        return closed(geo) + " f"
    if kind == "circle":
        cx, cy, r = geo
        k = r * 0.5522847498
        return ("%s m %s c %s c %s c %s c h f" % (
            f(cx + r, cy), f(cx + r, cy + k, cx + k, cy + r, cx, cy + r), f(cx - k, cy + r, cx - r, cy + k, cx - r, cy),
            f(cx - r, cy - k, cx - k, cy - r, cx, cy - r), f(cx + k, cy - r, cx + r, cy - k, cx + r, cy)))
    if kind == "figure":
        ops = []
        for loop in FIG_LOOPS:
            ops.append("%s m" % f(*apply(geo, loop[0][0])))
            for _, c1, c2, p3 in loop:
                ops.append("%s c" % f(*(apply(geo, c1) + apply(geo, c2) + apply(geo, p3))))
            ops.append("h")
        return " ".join(ops) + " f*"
    return " ".join(["%s w 1 j 1 J" % num(LINE), closed(OUT) + " S", closed(INN) + " S",
                     " ".join("%s m %s l" % (f(*INN[i]), f(*OUT[i])) for i in range(8)) + " S"])


def write_pdf(path, n, size_pt, guides, tabs):
    side = n * TAB
    s = size_pt / side
    objs = {}                                    # object number -> its body
    names = [sid for sid, _, _ in SHAPES]
    first_form = 6 if guides else 5
    for i, (sid, kind, geo) in enumerate(SHAPES):
        body = zlib.compress(pdf_shape(kind, geo).encode("ascii"), 9)
        objs[first_form + i] = (b"<< /Type /XObject /Subtype /Form /BBox [-2 -2 102 102] /Resources << >> "
                                b"/Filter /FlateDecode /Length %d >>\nstream\n" % len(body)) + body + b"\nendstream"
    hexc = lambda h: " ".join("%.4g" % (int(h[i:i + 2], 16) / 255.0) for i in (0, 2, 4))
    c = ["%.6f 0 0 %.6f 0 %s cm" % (s, -s, num(size_pt)),
         "%s rg 0 0 %s %s re f" % (hexc(NIGHT), num(side), num(side))]
    for col, row, fills in tabs:
        ops = ["q 1 0 0 1 %s %s cm" % (num(col * TAB), num(row * TAB))]
        for sid in names:
            ops.append("%s %s /%s Do" % (hexc(fills[sid]), "RG" if sid == "l" else "rg", sid))
        ops.append("Q")
        c.append(" ".join(ops))
    if guides:
        lines = " ".join("%s 0 m %s %s l 0 %s m %s %s l" % (num(i * TAB), num(i * TAB), num(side), num(i * TAB), num(side), num(i * TAB))
                         for i in range(1, n))
        c.append("/OC /guides BDC 1.5 w 1 J %s RG %s S [0 %s] 0 d %s RG %s S EMC"
                 % (hexc(NIGHT), lines, num(GUIDE_GAP), hexc(EMERALD_TINT), lines))
    content = zlib.compress("\n".join(c).encode("ascii"), 9)
    xobj = " ".join("/%s %d 0 R" % (sid, first_form + i) for i, sid in enumerate(names))
    props = " /Properties << /guides 5 0 R >>" if guides else ""
    ocp = " /OCProperties << /OCGs [5 0 R] /D << /Order [5 0 R] /ON [5 0 R] >> >>" if guides else ""
    objs[1] = ("<< /Type /Catalog /Pages 2 0 R%s >>" % ocp).encode("ascii")
    objs[2] = b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>"
    box = "[0 0 %s %s]" % (num(size_pt), num(size_pt))
    objs[3] = ("<< /Type /Page /Parent 2 0 R /MediaBox %s /TrimBox %s /Resources << /XObject << %s >>%s >> /Contents 4 0 R >>"
               % (box, box, xobj, props)).encode("ascii")
    objs[4] = (b"<< /Filter /FlateDecode /Length %d >>\nstream\n" % len(content)) + content + b"\nendstream"
    if guides:
        objs[5] = b"<< /Type /OCG /Name (Perforation guides) >>"
    info = max(objs) + 1
    objs[info] = ("<< /Title (ORG blotter sheet, %d by %d tabs) /Creator (make-blotter.py) >>" % (n, n)).encode("ascii")
    out = bytearray(b"%PDF-1.5\n%\xe2\xe3\xcf\xd3\n")
    offsets = {}
    for k in sorted(objs):
        offsets[k] = len(out)
        out += b"%d 0 obj\n" % k + objs[k] + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (info + 1)
    for k in range(1, info + 1):
        out += b"%010d 00000 n \n" % offsets[k]
    out += b"trailer\n<< /Size %d /Root 1 0 R /Info %d 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (info + 1, info, xref)
    with open(path, "wb") as fh:
        fh.write(bytes(out))


# ================================================================ three more designs, on one shared drawing model
# The Mosaic above paints the same twenty pieces in every tab. The other designs turn, scale and move their pieces,
# and one draws across the perforations, so they share a simpler model: a shape is defined once (a stamp) and
# placed many times, each time with a matrix and a colour. The SVG and the PDF are written from the same list.

def mmul(m, k):
    """The matrix that applies k first, then m."""
    a, b, c, d, e, f = m
    A, B, C, D, E, F = k
    return (a * A + c * B, b * A + d * B, a * C + c * D, b * C + d * D, a * E + c * F + e, b * E + d * F + f)


def move(x, y):
    return (1.0, 0.0, 0.0, 1.0, x, y)


def scale(s):
    return (s, 0.0, 0.0, s, 0.0, 0.0)


def turn(deg):
    """A turn clockwise on the page (y runs down)."""
    t = math.radians(deg)
    return (math.cos(t), math.sin(t), -math.sin(t), math.cos(t), 0.0, 0.0)


def at(deg, r, cx=50.0, cy=50.0):
    """The point r from (cx, cy), deg degrees clockwise from straight up."""
    t = math.radians(deg)
    return (cx + r * math.sin(t), cy - r * math.cos(t))


def corners8(apothem, cx=50.0, cy=50.0):
    """An octagon's corners, corner k at 45k + 22.5 degrees, so its sides face up, down, left and right.
    Side k faces 45k degrees and runs from corner k - 1 to corner k."""
    r = apothem / math.cos(math.pi / 8)
    return [at(45 * k + 22.5, r, cx, cy) for k in range(8)]


def octnorm(x, y):
    """How far out (x, y) is, measured the octagon's way: its largest distance along the eight sides' normals."""
    return max(abs(x), abs(y), (abs(x) + abs(y)) * math.sqrt(0.5))


def sector(x, y):
    """Which of the eight wedges (0 the top one, then clockwise) the direction of (x, y) falls in."""
    return int(((math.degrees(math.atan2(x, -y)) + 22.5) % 360.0) // 45.0) % 8


def tabhash(col, row, n, salt=0):
    """A fixed number from 0 to 1 for a tab. No randomness: the same sheet is drawn on every run."""
    h = ((col + 1) * 73856093) ^ ((row + 1) * 19349663) ^ (n * 83492791) ^ ((salt + 1) * 2654435761)
    h &= 0xffffffff
    h = ((h ^ (h >> 15)) * 2246822519) & 0xffffffff
    h = ((h ^ (h >> 13)) * 3266489917) & 0xffffffff
    h ^= h >> 16
    return (h & 0xffffff) / float(0x1000000)


def hue_at(t):
    """A colour on the ring of the eight wedge colours: t = 0 is the top wedge's, 1 the next one's, and so on."""
    t %= 8.0
    i = int(t)
    return mix(W[i], W[(i + 1) % 8], t - i)


def clip_square(poly, side):
    """A polygon cut to the sheet's square (Sutherland and Hodgman)."""
    def cut(pts, inside, meet):
        out = []
        for i, p in enumerate(pts):
            q = pts[i - 1]
            if inside(p):
                if not inside(q):
                    out.append(meet(q, p))
                out.append(p)
            elif inside(q):
                out.append(meet(q, p))
        return out

    def at_x(x0):
        return lambda q, p: (x0, q[1] + (p[1] - q[1]) * (x0 - q[0]) / (p[0] - q[0]))

    def at_y(y0):
        return lambda q, p: (q[0] + (p[0] - q[0]) * (y0 - q[1]) / (p[1] - q[1]), y0)

    for inside, meet in ((lambda p: p[0] >= 0.0, at_x(0.0)), (lambda p: p[0] <= side, at_x(side)),
                         (lambda p: p[1] >= 0.0, at_y(0.0)), (lambda p: p[1] <= side, at_y(side))):
        poly = cut(poly, inside, meet)
        if not poly:
            break
    return poly


FIG_STAMP = [("c", [tuple((x * 100.0, y * 100.0) for x, y in c) for c in loop]) for loop in FIG_LOOPS]
TAB_SQUARE = [("p", [(-EPS, -EPS), (TAB + EPS, -EPS), (TAB + EPS, TAB + EPS), (-EPS, TAB + EPS)])]


def sitter(cx, cy, height, deg=0.0):
    """Where the figure stamp (100 tall, its base on y = 0) goes: its middle at (cx, cy), its head turned deg degrees
    clockwise from straight up."""
    return mmul(move(cx, cy), mmul(turn(deg), mmul(move(0.0, height / 2.0), scale(height / 100.0))))


class Sheet:
    """A sheet drawn with stamps: each shape is defined once and placed with a matrix and a colour."""

    def __init__(self, n, name, desc):
        self.n, self.name, self.desc = n, name, desc
        self.stamps, self.known, self.groups = [], set(), []

    def stamp(self, sid, paths, mode="fill", width=0.0):
        """paths: ("p", polygon), ("l", open line) or ("c", closed loop of cubics). mode: fill, evenodd or stroke."""
        if sid not in self.known:
            self.known.add(sid)
            self.stamps.append((sid, mode, width, paths))
        return sid

    def group(self, tx, ty, items):
        """items: (stamp, matrix or None, hex colour), painted in this order, the whole group moved by (tx, ty)."""
        self.groups.append((tx, ty, items))


def num4(v):
    s = ("%.4f" % v).rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def mfmt(m):
    return " ".join([num4(v) for v in m[:4]] + [num(v) for v in m[4:]])


def svg_d(paths):
    d = []
    for kind, pts in paths:
        if kind == "c":
            d.append("M%s %s" % (num(pts[0][0][0]), num(pts[0][0][1])))
            for _, c1, c2, p3 in pts:
                d.append("C" + " ".join("%s %s" % (num(x), num(y)) for x, y in (c1, c2, p3)))
            d.append("Z")
        else:
            d.append("M%s %sL" % (num(pts[0][0]), num(pts[0][1])) +
                     " ".join("%s %s" % (num(x), num(y)) for x, y in pts[1:]) + ("Z" if kind == "p" else ""))
    return "".join(d)


def pdf_ops(paths):
    f = lambda p: "%s %s" % (num(p[0]), num(p[1]))
    o = []
    for kind, pts in paths:
        if kind == "c":
            o.append(f(pts[0][0]) + " m")
            for _, c1, c2, p3 in pts:
                o.append("%s %s %s c" % (f(c1), f(c2), f(p3)))
            o.append("h")
        else:
            o.append(f(pts[0]) + " m " + " ".join(f(p) + " l" for p in pts[1:]) + (" h" if kind == "p" else ""))
    return " ".join(o)


def bbox(paths, pad):
    xs, ys = [], []
    for kind, pts in paths:
        for p in ([q for c in pts for q in c] if kind == "c" else pts):
            xs.append(p[0])
            ys.append(p[1])
    return (min(xs) - pad, min(ys) - pad, max(xs) + pad, max(ys) + pad)


def guide_lines(n):
    side = n * TAB
    return side, "".join("M%s 0V%sM0 %sH%s" % (num(i * TAB), num(side), num(i * TAB), num(side)) for i in range(1, n))


def write_sheet_svg(path, sh, size_pt, guides):
    n = sh.n
    side = n * TAB
    inch = num(size_pt / 72.0)
    stroke = set(sid for sid, mode, _, _ in sh.stamps if mode == "stroke")
    o = ['<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
         'xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" '
         'width="%sin" height="%sin" viewBox="0 0 %s %s" role="img" aria-labelledby="sheet-title sheet-desc">'
         % (inch, inch, num(side), num(side)),
         '<title id="sheet-title">ORG blotter sheet, %s, %d by %d tabs</title>' % (sh.name, n, n),
         '<desc id="sheet-desc">A square sheet of %d tabs. %s A drawing made for Tripp\'s project, an idea for ORG\'s '
         'officers: ORG decides what it is used for.</desc>' % (n * n, sh.desc),
         "<defs>"]
    for sid, mode, width, paths in sh.stamps:
        if mode == "stroke":
            o.append('<path id="%s" fill="none" stroke-width="%s" stroke-linejoin="round" stroke-linecap="round" d="%s"/>'
                     % (sid, num(width), svg_d(paths)))
        else:
            o.append('<path id="%s"%s d="%s"/>' % (sid, ' fill-rule="evenodd"' if mode == "evenodd" else "", svg_d(paths)))
    o.append("</defs>")
    o.append('<rect width="%s" height="%s" fill="#%s"/>' % (num(side), num(side), NIGHT))
    o.append('<g id="artwork" inkscape:groupmode="layer" inkscape:label="Artwork">')
    for tx, ty, items in sh.groups:
        uses = "".join('<use xlink:href="#%s"%s %s="#%s"/>'
                       % (sid, (' transform="matrix(%s)"' % mfmt(m)) if m else "", "stroke" if sid in stroke else "fill", c)
                       for sid, m, c in items)
        o.append('<g transform="translate(%s %s)">%s</g>' % (num(tx), num(ty), uses) if (tx or ty) else uses)
    o.append("</g>")
    if guides:
        side, d = guide_lines(n)
        o.append('<g id="perforation-guides" inkscape:groupmode="layer" inkscape:label="Perforation guides" fill="none" stroke-linecap="round">'
                 '<path d="%s" stroke="#%s" stroke-width="1.5"/>'
                 '<path d="%s" stroke="#%s" stroke-width="1.5" stroke-dasharray="0 %s"/></g>' % (d, NIGHT, d, EMERALD_TINT, num(GUIDE_GAP)))
    o.append("</svg>")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(o) + "\n")


def write_sheet_pdf(path, sh, size_pt, guides):
    n = sh.n
    side = n * TAB
    s = size_pt / side
    objs = {}
    first_form = 6 if guides else 5
    stroke = set()
    for i, (sid, mode, width, paths) in enumerate(sh.stamps):
        ops = pdf_ops(paths)
        if mode == "stroke":
            stroke.add(sid)
            body = "%s w 1 j 1 J %s S" % (num(width), ops)
        else:
            body = ops + (" f*" if mode == "evenodd" else " f")
        z = zlib.compress(body.encode("ascii"), 9)
        box = " ".join(num(v) for v in bbox(paths, width + 1.0))
        objs[first_form + i] = (("<< /Type /XObject /Subtype /Form /BBox [%s] /Resources << >> /Filter /FlateDecode /Length %d >>\nstream\n"
                                 % (box, len(z))).encode("ascii") + z + b"\nendstream")
    hexc = lambda h: " ".join("%.4g" % (int(h[i:i + 2], 16) / 255.0) for i in (0, 2, 4))
    c = ["%.6f 0 0 %.6f 0 %s cm" % (s, -s, num(size_pt)),
         "%s rg 0 0 %s %s re f" % (hexc(NIGHT), num(side), num(side))]
    for tx, ty, items in sh.groups:
        ops = ["q 1 0 0 1 %s %s cm" % (num(tx), num(ty))] if (tx or ty) else []
        for sid, m, col in items:
            op = "%s %s /%s Do" % (hexc(col), "RG" if sid in stroke else "rg", sid)
            ops.append("q %s cm %s Q" % (mfmt(m), op) if m else op)
        if tx or ty:
            ops.append("Q")
        c.append(" ".join(ops))
    if guides:
        lines = " ".join("%s 0 m %s %s l 0 %s m %s %s l" % (num(i * TAB), num(i * TAB), num(side), num(i * TAB), num(side), num(i * TAB))
                         for i in range(1, n))
        c.append("/OC /guides BDC 1.5 w 1 J %s RG %s S [0 %s] 0 d %s RG %s S EMC"
                 % (hexc(NIGHT), lines, num(GUIDE_GAP), hexc(EMERALD_TINT), lines))
    content = zlib.compress("\n".join(c).encode("ascii"), 9)
    xobj = " ".join("/%s %d 0 R" % (sid, first_form + i) for i, (sid, _, _, _) in enumerate(sh.stamps))
    props = " /Properties << /guides 5 0 R >>" if guides else ""
    ocp = " /OCProperties << /OCGs [5 0 R] /D << /Order [5 0 R] /ON [5 0 R] >> >>" if guides else ""
    objs[1] = ("<< /Type /Catalog /Pages 2 0 R%s >>" % ocp).encode("ascii")
    objs[2] = b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>"
    box = "[0 0 %s %s]" % (num(size_pt), num(size_pt))
    objs[3] = ("<< /Type /Page /Parent 2 0 R /MediaBox %s /TrimBox %s /Resources << /XObject << %s >>%s >> /Contents 4 0 R >>"
               % (box, box, xobj, props)).encode("ascii")
    objs[4] = (b"<< /Filter /FlateDecode /Length %d >>\nstream\n" % len(content)) + content + b"\nendstream"
    if guides:
        objs[5] = b"<< /Type /OCG /Name (Perforation guides) >>"
    info = max(objs) + 1
    objs[info] = ("<< /Title (ORG blotter sheet, %s, %d by %d tabs) /Creator (make-blotter.py) >>" % (sh.name, n, n)).encode("ascii")
    out = bytearray(b"%PDF-1.5\n%\xe2\xe3\xcf\xd3\n")
    offsets = {}
    for k in sorted(objs):
        offsets[k] = len(out)
        out += b"%d 0 obj\n" % k + objs[k] + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (info + 1)
    for k in range(1, info + 1):
        out += b"%010d 00000 n \n" % offsets[k]
    out += b"trailer\n<< /Size %d /Root 1 0 R /Info %d 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (info + 1, info, xref)
    with open(path, "wb") as fh:
        fh.write(bytes(out))


# ---------------------------------------------------------------- Facets: one large jewel, every tab a small one
# Every tab is a jewel seen from above, cut the way a brilliant is cut: an octagonal table, eight star facets on its
# sides, eight kites and sixteen girdle facets. The light sits above the middle of the sheet, so in every tab the
# facets that face the middle are lit and the far ones are in shade, and which facet flashes changes from tab to tab.
# Each jewel takes its colour from the large jewel under the middle of its tab: eight wedges in the eight colours, a
# pale table in the middle, and night in the four corners; where the large jewel's edge crosses a tab, the pieces
# outside it are night. In each tab's table sits one figure.
FC_GIRDLE, FC_TABLE, FC_STAR = 47.0, 20.0, 33.0      # one tab's jewel: the girdle, the table, the tips of the stars
FC_RISE_TABLE, FC_RISE_STAR = 15.0, 8.0              # how high the table and the star tips stand above the girdle
FC_FIG = 27.0                                        # the figure in the table


def facets_cut(table=FC_TABLE, star=FC_STAR):
    """One tab's jewel: (name, outline, corners in 3-D), the table first."""
    g, t = corners8(FC_GIRDLE), corners8(table)
    s = [at(45 * k, star) for k in range(8)]
    up = lambda p, z: (p[0], p[1], z)
    T, S = FC_RISE_TABLE, FC_RISE_STAR
    out = [("t", t, [up(p, T) for p in t])]
    for k in range(8):
        out.append(("s%d" % k, [t[k - 1], s[k], t[k]], [up(t[k - 1], T), up(s[k], S), up(t[k], T)]))
    for k in range(8):
        k1 = (k + 1) % 8
        out.append(("k%d" % k, [t[k], s[k], g[k], s[k1]], [up(t[k], T), up(s[k], S), up(g[k], 0), up(s[k1], S)]))
    for k in range(8):
        m = ((g[k - 1][0] + g[k][0]) / 2.0, (g[k - 1][1] + g[k][1]) / 2.0)
        out.append(("g%d" % (2 * k), [s[k], g[k - 1], m], [up(s[k], S), up(g[k - 1], 0), up(m, 0)]))
        out.append(("g%d" % (2 * k + 1), [s[k], m, g[k]], [up(s[k], S), up(m, 0), up(g[k], 0)]))
    return out


def facing(pts):
    """The way a facet faces (Newell's method), turned to face up."""
    nx = ny = nz = 0.0
    for i, (x, y, z) in enumerate(pts):
        X, Y, Z = pts[(i + 1) % len(pts)]
        nx += (y - Y) * (z + Z)
        ny += (z - Z) * (x + X)
        nz += (x - X) * (y + Y)
    if nz < 0:
        nx, ny, nz = -nx, -ny, -nz
    k = math.sqrt(nx * nx + ny * ny + nz * nz)
    return (nx / k, ny / k, nz / k)


def unit(v):
    k = math.sqrt(sum(x * x for x in v))
    return tuple(x / k for x in v)


def inside(poly, x, y):
    """Whether (x, y) is inside a polygon (even and odd crossings)."""
    hit = False
    for i, (ax, ay) in enumerate(poly):
        bx, by = poly[i - 1]
        if (ay > y) != (by > y) and x < ax + (bx - ax) * (y - ay) / (by - ay):
            hit = not hit
    return hit


# The large jewel is cut with the same pieces as a tab's, in its own proportions: a smaller table (the banner's
# 37 of 122) and longer stars, so that from across a room its eight stars show as one eight-pointed star round
# the table. How light each kind of facet is: the stars brightest, the kites darker, the girdle facets darker again.
FC_BIG_TABLE, FC_BIG_STAR = FC_GIRDLE * 37.0 / 122.0, FC_GIRDLE * 0.74
FC_BIG_LIGHT = {"t": 1.0, "s": 1.04, "k": 0.74, "g0": 0.60, "g1": 0.54}


def facets_big_cut(n):
    """The large jewel, cut with a tab's pieces, scaled up to the sheet, in tabs from its middle. Each: (name,
    outline, colour in OKLab)."""
    k = (n / 2.0 - 0.3) / FC_GIRDLE
    out = []
    for name, poly, _ in facets_cut(FC_BIG_TABLE, FC_BIG_STAR):
        pts = [((x - 50.0) * k, (y - 50.0) * k) for x, y in poly]
        i = int(name[1:]) if len(name) > 1 else 0
        if name == "t":
            colour, light = mix(C_LAV, C_PAPER, 0.25), FC_BIG_LIGHT["t"]
        elif name[0] == "s":
            colour, light = W[i], FC_BIG_LIGHT["s"]
        elif name[0] == "k":
            colour, light = mix(W[i], W[(i + 1) % 8], 0.5), FC_BIG_LIGHT["k"]
        else:
            w = i // 2
            colour = mix(W[w], W[(w + (1 if i % 2 else -1)) % 8], 0.22)
            light = FC_BIG_LIGHT["g1" if i % 2 else "g0"]
        out.append((name, pts, deepen(colour, light, 1.0) if name != "t" else colour))
    return out


def facets_big(x, y, n, cut=None):
    """The large jewel at (x, y), in tabs from the middle of the sheet: (kind, colour in OKLab). On a sheet of 16 tabs
    a side or more it is cut like a tab's jewel (cut: facets_big_cut); on a small one it is a pale table in the middle
    and eight wedges in the eight colours, which still read at 10 tabs."""
    outer = n / 2.0 - 0.3
    r = octnorm(x, y)
    if r > outer:
        return "night", mix(C_EM_DEEP, C_NIGHT, 0.55)
    if cut:
        for name, pts, colour in cut:
            if inside(pts, x, y):
                return ("table" if name == "t" else "wedge"), colour
        return "wedge", cut[-1][2]
    table = outer * 37.0 / 122.0
    if r < table:
        return "table", mix(mix(C_LAV, C_PAPER, 0.25), C_ACCENT, 0.30 * smooth(r / table))
    return "wedge", W[sector(x, y)]


def facets_light(base, kind, diff, spec):
    """A facet's colour: shade where it turns from the light, its own colour where it faces it, a flash where it
    sends the light straight up."""
    dark = deepen(base, 0.30 if kind == "night" else 0.40, 0.90)
    c = mix(dark, base, smooth(diff))
    flash = mix(C_EM, C_EM_TINT, 0.55) if kind == "night" else mix(base, C_LAV, 0.55)
    return mix(c, flash, min(1.0, spec))


def design_facets(n):
    sh = Sheet(n, "Facets", "Every tab is a small jewel, cut with an octagonal table, eight star facets, eight kites "
               "and sixteen girdle facets, with a seated figure in its table. The light sits above the middle of the "
               "sheet, so in every tab the facets facing the middle are lit. Together the tabs make one large jewel "
               "in the eight colours, on night.")
    pieces = facets_cut()
    sh.stamp("q", TAB_SQUARE)
    for name, poly, _ in pieces:
        sh.stamp(name, [("p", poly)])
    sh.stamp("f", FIG_STAMP, "evenodd")
    faces = dict((name, facing(p3)) for name, _, p3 in pieces)
    mids = dict((name, (sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly))) for name, poly, _ in pieces)
    height = max(2.2, 0.2 * n)                       # the light, in tabs above the middle of the sheet
    fig = sitter(50.0, 50.0 + 1.0, FC_FIG)
    cut = facets_big_cut(n) if n >= SMALL else None
    for row in range(n):
        for col in range(n):
            x0, y0 = col - n / 2.0, row - n / 2.0
            kind, base = facets_big(x0 + 0.5, y0 + 0.5, n, cut)
            items = [("q", None, hexa(deepen(base, 0.24 if kind == "night" else 0.30, 0.85)))]
            table = None
            for name, _, _ in pieces:
                mx, my = mids[name]
                x, y = x0 + mx / TAB, y0 + my / TAB
                if kind != "night" and octnorm(x, y) <= n / 2.0 - 0.3:
                    k, b = kind, base                # one jewel, one colour; only the large jewel's edge cuts a tab
                else:
                    k, b = facets_big(x, y, n, cut)
                light = unit((-x, -y, height))
                half = unit((light[0], light[1], light[2] + 1.0))
                nf = faces[name]
                diff = max(0.0, sum(a * b_ for a, b_ in zip(nf, light)))
                spec = max(0.0, sum(a * b_ for a, b_ in zip(nf, half))) ** 60
                if k != "night":                     # the large jewel is brightest under the light, dimmer at its rim
                    b = deepen(b, 0.82 + 0.18 * light[2], 1.0)
                c = facets_light(b, k, diff, spec)
                if name == "t":
                    table = (k, b, c)
                items.append((name, None, hexa(c)))
            k, b, c = table
            figc = deepen(b, 0.30, 0.9) if c[0] > 0.62 else mix(c, mix(b, C_PAPER, 0.6), 0.75)
            items.append(("f", fig, hexa(figc)))
            sh.group(col * TAB, row * TAB, items)
    return sh


# ---------------------------------------------------------------- Wave: a field of octagons turning like a wave
# Every tab holds the octagon with its eight wedges, cut apart by dark lines, and a figure sitting upright in its
# core. A wave spreads across the sheet in rings from a point beyond the top left corner, so its crests curve. On
# a crest the octagons are large and bright, in a trough small and dim, and on the slopes between they tip one way
# and then the other, while the figures stay upright. The wave carries the eight colours with it, one after
# another from corner to corner: every octagon keeps its eight colours in order and leans them toward the colour
# of the water it is in. From across a room the sheet shows curved bands of colour rolling corner to corner.
WV_OUT, WV_IN, WV_LINE, WV_FIG = 45.0, 18.0, 2.6, 25.0


def wave_at(col, row, n):
    """For one tab: (how far along the wave it is, 0 to 1; its swell, 0 in a trough to 1 on a crest; its tip in
    degrees)."""
    src = -0.45 * n
    d = math.hypot(col + 0.5 - src, row + 0.5 - src) / n
    near, far = math.hypot(0.45, 0.45), math.hypot(1.45, 1.45)
    u = (d - near) / (far - near)
    phase = 2.0 * math.pi * max(1.5, n / 8.5) * u
    return u, 0.5 + 0.5 * math.cos(phase), 22.5 * math.sin(phase)


def design_wave(n):
    sh = Sheet(n, "Wave", "Every tab holds ORG's octagon, its eight wedges in order, with a seated figure upright in "
               "its core. A wave rolls across the sheet from corner to corner in curved crests: the octagons swell on "
               "the crests, shrink in the troughs and tip on the slopes, and the eight colours ride along with it.")
    out, inn = corners8(WV_OUT, 0.0, 0.0), corners8(WV_IN, 0.0, 0.0)
    sh.stamp("q", TAB_SQUARE)
    for k in range(8):
        sh.stamp("w%d" % k, [("p", [inn[k - 1], out[k - 1], out[k], inn[k]])])
    sh.stamp("c", [("p", inn)])
    sh.stamp("l", [("p", out), ("p", inn)] + [("l", [inn[k], out[k]]) for k in range(8)], "stroke", WV_LINE)
    sh.stamp("f", FIG_STAMP, "evenodd")
    for row in range(n):
        for col in range(n):
            u, swell, deg = wave_at(col, row, n)
            band = hue_at(8.0 * u - 0.5)
            size = 0.50 + 0.50 * swell
            ground = mix(C_NIGHT, deepen(band, 0.40, 0.85), 0.30 + 0.30 * swell)
            m = mmul(move(50.0, 50.0), mmul(turn(deg), scale(size)))
            items = [("q", None, hexa(ground))]
            for k in range(8):
                items.append(("w%d" % k, m, hexa(deepen(lean(k, band, 0.58, 0.70, 0.55), 0.86 + 0.14 * swell, 1.0))))
            items.append(("c", m, hexa(deepen(band, 0.28, 0.8))))
            items.append(("l", m, hexa(mix(ground, C_NIGHT, 0.60))))
            items.append(("f", sitter(50.0, 50.0 + 0.5, WV_FIG * size), hexa(mix(band, C_PAPER, 0.70))))
            sh.group(col * TAB, row * TAB, items)
    return sh


# ---------------------------------------------------------------- Circle: the figures round the light, at night
# One picture across the whole sheet, seen through a window in every tab. At night, the large octagon glows in the
# middle with its eight wedges; a ray of each wedge's colour runs from it out to the edge of the sheet, across the
# perforations; round it sit sixteen figures (eight on a small sheet), heads out, as on ORG's own mark, each in a
# tab of its own, in a halo of the nearest ray's colour. Every tab is a regular octagon, a window onto that picture:
# its four corners are a deep shade of what lies under them, so in the hand each tab is an octagon, and the whole
# sheet is octagons and small squares, like leaded glass.
CI_FIG = 72.0
CI_RAYS = ((5.0, 0.24), (2.8, 0.46), (1.2, 0.75))     # each ray, wide and dim to narrow and bright: (half angle, strength)
CI_GLOWS = ((2.6, 0.10), (2.1, 0.20), (1.7, 0.32), (1.4, 0.46), (1.18, 0.62))   # (size, strength) round the octagon


def design_circle(n):
    sh = Sheet(n, "Circle", "At night, the large octagon glows in the middle of the sheet with its eight wedges, a ray "
               "of each wedge's colour runs out to the edge across the perforations, and seated figures sit in a circle "
               "round it, heads out, each in a tab of its own. Every tab is an octagonal window onto that one picture.")
    side, c = n * TAB, n * TAB / 2.0
    big = 0.21 * n * TAB                              # the large octagon's apothem
    reach = [big * 0.95, big * 1.6, big * 2.6, side * 2.0]
    halo_w, line_w = max(8.0, 0.11 * big), max(4.0, 0.045 * big)
    sky = mix(C_NIGHT, C_DEEP, 0.28)
    glow_c = mix(C_DEEP, C_ACCENT, 0.55)
    halo_c, line_c, core_c = mix(C_LAV, C_ACCENT, 0.45), mix(C_LAV, C_PAPER, 0.40), mix(C_DEEP, C_NIGHT, 0.3)

    # where the figures sit: sixteen in pairs either side of each ray, or eight between the rays on a small sheet
    ring = 0.34 * n
    angles = [45.0 * k + a for k in range(8) for a in (-11.25, 11.25)] if n >= SMALL else [45.0 * k + 22.5 for k in range(8)]
    seats = {}
    for a in angles:
        x, y = ring * math.sin(math.radians(a)), -ring * math.cos(math.radians(a))
        if n % 2:
            col, row = int(round(x + n / 2.0 - 0.5)), int(round(y + n / 2.0 - 0.5))
        else:
            col, row = int(math.floor(x + n / 2.0)), int(math.floor(y + n / 2.0))
        seats[(col, row)] = a

    def seat_hue(a):
        return W[int(round(a / 45.0)) % 8] if n >= SMALL else mix(W[int(a // 45) % 8], W[int(a // 45 + 1) % 8], 0.5)

    aura = max(0.9, 0.05 * n) * TAB                   # each figure's glow, spreading into the tabs round it

    def ray_colour(k, w, s):
        half, keep = CI_RAYS[w]
        return mix(sky, mix(W[k], C_PAPER, 0.12 * w), keep * (1.0, 0.72, 0.45)[s] + 0.04 * w)

    def under(px, py):
        """What the large picture shows at (px, py), drawn the same way it is painted, for the windows' corners."""
        dx, dy = px - c, py - c
        r = octnorm(dx, dy)
        if r <= big * 0.32:
            return core_c
        if r <= big:
            return W[sector(dx, dy)]
        if r <= big + halo_w / 2.0:
            return halo_c
        ang = math.degrees(math.atan2(dx, -dy)) % 360.0
        k = int(round(ang / 45.0)) % 8
        off, dist = abs((ang - 45.0 * k + 180.0) % 360.0 - 180.0), math.hypot(dx, dy)
        for w in (2, 1, 0):
            if off <= CI_RAYS[w][0]:
                for s_ in range(3):
                    if dist <= reach[s_ + 1]:
                        return ray_colour(k, w, s_)
        for (col, row), a in seats.items():
            ra = octnorm(px - (col + 0.5) * TAB, py - (row + 0.5) * TAB)
            if ra <= aura:
                return mix(sky, seat_hue(a), 0.26 if ra <= aura * 0.72 else 0.14)
        for size, glow in reversed(CI_GLOWS):
            if r <= big * size:
                return mix(sky, glow_c, glow)
        return sky

    free = []                                         # what is drawn across the whole sheet, in order
    sh.stamp("sky", [("p", [(0, 0), (side, 0), (side, side), (0, side)])])
    free.append(("sky", None, hexa(sky)))
    for i, (size, glow) in enumerate(CI_GLOWS):
        sid = sh.stamp("glow%d" % i, [("p", clip_square(corners8(big * size, c, c), side))])
        free.append((sid, None, hexa(mix(sky, glow_c, glow))))
    for (col, row), a in sorted(seats.items()):
        for i, (size, glow) in enumerate(((1.0, 0.14), (0.72, 0.26))):
            sid = sh.stamp("aura%d_%d_%d" % (col, row, i), [("p", clip_square(corners8(aura * size, (col + 0.5) * TAB, (row + 0.5) * TAB), side))])
            free.append((sid, None, hexa(mix(sky, seat_hue(a), glow))))
    for k in range(8):
        for w, (half, _) in enumerate(CI_RAYS):
            for s_ in range(3):
                r0, r1 = reach[s_], reach[s_ + 1]
                poly = clip_square([at(45 * k - half, r0, c, c), at(45 * k - half, r1, c, c),
                                    at(45 * k + half, r1, c, c), at(45 * k + half, r0, c, c)], side)
                if len(poly) >= 3:
                    sid = sh.stamp("ray%d_%d_%d" % (k, w, s_), [("p", poly)])
                    free.append((sid, None, hexa(ray_colour(k, w, s_))))
    out, inn = corners8(big, c, c), corners8(big * 0.32, c, c)
    sh.stamp("halo", [("p", out)], "stroke", halo_w)
    free.append(("halo", None, hexa(halo_c)))
    for k in range(8):
        sid = sh.stamp("bw%d" % k, [("p", [inn[k - 1], out[k - 1], out[k], inn[k]])])
        free.append((sid, None, hexa(W[k])))
    sh.stamp("bc", [("p", inn)])
    free.append(("bc", None, hexa(core_c)))
    sh.stamp("bl", [("p", out), ("p", inn)] + [("l", [inn[k], out[k]]) for k in range(8)], "stroke", line_w)
    free.append(("bl", None, hexa(line_c)))
    sh.group(0.0, 0.0, free)

    leg = TAB * (1.0 - math.tan(math.pi / 8)) / 2.0    # a regular octagon's corner, cut from the tab
    corners = [[(0, 0), (leg, 0), (0, leg)], [(TAB, 0), (TAB, leg), (TAB - leg, 0)],
               [(TAB, TAB), (TAB - leg, TAB), (TAB, TAB - leg)], [(0, TAB), (0, TAB - leg), (leg, TAB)]]
    for i, tri in enumerate(corners):
        sh.stamp("k%d" % i, [("p", tri)])
    sh.stamp("star", [("p", [at(22.5 * k, (10.0 if k % 4 == 0 else (5.0 if k % 2 == 0 else 2.2)), 0.0, 0.0)
                             for k in range(16)])])        # four long points and four short ones
    for i, ap_ in enumerate((50.0, 40.0, 31.0)):
        sh.stamp("seat%d" % i, [("p", corners8(ap_))])
    sh.stamp("f", FIG_STAMP, "evenodd")
    sh.stamp("fl", FIG_STAMP, "stroke", 6.0)
    for row in range(n):
        for col in range(n):
            x, y = col + 0.5 - n / 2.0, row + 0.5 - n / 2.0
            items = []
            if (col, row) in seats:
                a = seats[(col, row)]
                hue = seat_hue(a)
                for i, glow in enumerate((0.40, 0.58, 0.76)):
                    items.append(("seat%d" % i, None, hexa(mix(sky, hue, glow))))
                m = sitter(50.0, 50.0, CI_FIG, a)
                items += [("fl", m, hexa(mix(hue, C_PAPER, 0.50))), ("f", m, hexa(mix(C_NIGHT, hue, 0.15)))]
            elif octnorm(x, y) * TAB > big + 0.7 * TAB:
                h = tabhash(col, row, n)
                size = 0.45 + 0.75 * tabhash(col, row, n, 1) ** 2
                jx, jy = (tabhash(col, row, n, 2) - 0.5) * 26.0, (tabhash(col, row, n, 3) - 0.5) * 26.0
                tone = (mix(C_LAV, C_PAPER, 0.30), mix(C_EM_TINT, C_EM, 0.25), mix(W[sector(x, y)], C_PAPER, 0.45))[int(h * 3)]
                items.append(("star", mmul(move(50.0 + jx, 50.0 + jy), mmul(turn(11.25 * int(h * 8)), scale(size))), hexa(tone)))
            for i, tri in enumerate(corners):
                mx, my = sum(p[0] for p in tri) / 3.0, sum(p[1] for p in tri) / 3.0
                items.append(("k%d" % i, None, hexa(mix(under(col * TAB + mx, row * TAB + my), C_NIGHT, 0.62))))
            sh.group(col * TAB, row * TAB, items)
    light = []                                        # the light in the core, over the windows, so no corner hides it
    for i, (k, glow) in enumerate(((0.20, 0.35), (0.13, 0.65), (0.075, 1.0))):
        sid = sh.stamp("bo%d" % i, [("c", circle_cubics(c, c, big * k))])
        light.append((sid, None, hexa(mix(C_ACCENT, mix(C_LAV, C_PAPER, 0.35), glow))))
    sh.group(0.0, 0.0, light)
    return sh


def circle_cubics(cx, cy, r):
    k = r * 0.5522847498
    return [((cx, cy - r), (cx + k, cy - r), (cx + r, cy - k), (cx + r, cy)),
            ((cx + r, cy), (cx + r, cy + k), (cx + k, cy + r), (cx, cy + r)),
            ((cx, cy + r), (cx - k, cy + r), (cx - r, cy + k), (cx - r, cy)),
            ((cx - r, cy), (cx - r, cy - k), (cx - k, cy - r), (cx, cy - r))]


DESIGNS = {"facets": design_facets, "wave": design_wave, "circle": design_circle}

# The sheets kept in this folder: (design, tabs a side, with the perforation guides). --all writes them all again.
KEPT = [("mosaic", 25, False), ("mosaic", 30, True), ("mosaic", 10, True),
        ("facets", 30, True), ("facets", 10, True),
        ("wave", 30, True), ("wave", 10, True),
        ("circle", 30, True), ("circle", 10, True)]


def points(text):
    """A length as PDF points: 7.5in, 190mm, 19cm, 540pt; a bare number is inches."""
    t = text.strip().lower()
    for unit_, k in (("in", 72.0), ("mm", 72.0 / 25.4), ("cm", 72.0 / 2.54), ("pt", 1.0)):
        if t.endswith(unit_):
            return float(t[:-len(unit_)]) * k
    return float(t) * 72.0


def make(design, n, size_pt, guides, base):
    """Write one sheet as base.svg and base.pdf."""
    if design == "mosaic":
        tabs = [(col, row, tab_colours(col, row, n)) for row in range(n) for col in range(n)]
        write_svg(base + ".svg", n, size_pt, guides, tabs)
        write_pdf(base + ".pdf", n, size_pt, guides, tabs)
    else:
        sh = DESIGNS[design](n)
        write_sheet_svg(base + ".svg", sh, size_pt, guides)
        write_sheet_pdf(base + ".pdf", sh, size_pt, guides)
    print("%s, %d tabs on a %s inch square, %.3f inch a tab" % (design, n * n, num(size_pt / 72), size_pt / 72 / n))
    print(base + ".svg")
    print(base + ".pdf")


def name_of(design, n):
    return "blotter-%s%dx%d" % ("" if design == "mosaic" else design + "-", n, n)


def main():
    ap = argparse.ArgumentParser(description="Square blotter sheets for ORG, in four designs: an SVG and a print PDF.")
    ap.add_argument("--design", default="mosaic", choices=["mosaic"] + sorted(DESIGNS),
                    help="mosaic (the first sheet, the default), facets, wave or circle")
    ap.add_argument("--grid", type=int, default=25, metavar="N", help="tabs along one side, 9 to 60 (default 25)")
    ap.add_argument("--size", default=None, help="the sheet's side: 7.5in, 190mm, 19cm, 540pt (default 0.3 inch a tab)")
    ap.add_argument("--guides", action="store_true", help="add the perforation lines, as a layer of their own")
    ap.add_argument("--out", default=None, help="where to write, without the ending (default: blotter-[design-]NxN beside this script)")
    ap.add_argument("--all", action="store_true", help="write every sheet kept in this folder again, as it is kept")
    a = ap.parse_args()
    here = os.path.dirname(os.path.abspath(__file__))
    if a.all:
        for design, n, guides in KEPT:
            make(design, n, 540.0 * n / 25.0, guides, os.path.join(here, name_of(design, n)))
        return 0
    if not 9 <= a.grid <= 60:
        ap.error("--grid takes 9 to 60")
    n = a.grid
    try:
        size_pt = 540.0 * n / 25.0 if a.size is None else points(a.size)
    except ValueError:
        ap.error("--size takes a length such as 7.5in, 190mm, 19cm or 540pt")
    if not 72 <= size_pt <= 14400:
        ap.error("--size takes a side from 1 inch to 200 inches")
    base = a.out or os.path.join(here, name_of(a.design, n))
    for ending in (".svg", ".pdf"):
        if base.lower().endswith(ending):
            base = base[:-len(ending)]
    make(a.design, n, size_pt, a.guides, base)
    return 0


if __name__ == "__main__":
    sys.exit(main())
