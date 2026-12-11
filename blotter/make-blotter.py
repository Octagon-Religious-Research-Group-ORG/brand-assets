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


def tab_colours(col, row, n):
    """The fill of every piece of the tab in column col, row row of an n x n sheet, as hex strings."""
    kind, j, depth = place(col, row, n)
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


def points(text):
    """A length as PDF points: 7.5in, 190mm, 19cm, 540pt; a bare number is inches."""
    t = text.strip().lower()
    for unit, k in (("in", 72.0), ("mm", 72.0 / 25.4), ("cm", 72.0 / 2.54), ("pt", 1.0)):
        if t.endswith(unit):
            return float(t[:-len(unit)]) * k
    return float(t) * 72.0


def main():
    ap = argparse.ArgumentParser(description="A square blotter sheet for ORG, drawn as a mosaic: an SVG and a print PDF.")
    ap.add_argument("--grid", type=int, default=25, metavar="N", help="tabs along one side, 9 to 60 (default 25; 30 gives the common 900)")
    ap.add_argument("--size", default="7.5in", help="the sheet's side: 7.5in, 190mm, 19cm, 540pt (default 7.5in)")
    ap.add_argument("--guides", action="store_true", help="add thin perforation lines, as a layer of their own")
    ap.add_argument("--out", default=None, help="where to write, without the ending (default: blotter-NxN beside this script)")
    a = ap.parse_args()
    if not 9 <= a.grid <= 60:
        ap.error("--grid takes 9 to 60")
    try:
        size_pt = points(a.size)
    except ValueError:
        ap.error("--size takes a length such as 7.5in, 190mm, 19cm or 540pt")
    if not 72 <= size_pt <= 14400:
        ap.error("--size takes a side from 1 inch to 200 inches")
    here = os.path.dirname(os.path.abspath(__file__))
    base = a.out or os.path.join(here, "blotter-%dx%d%s" % (a.grid, a.grid, "-guides" if a.guides else ""))
    for ending in (".svg", ".pdf"):
        if base.lower().endswith(ending):
            base = base[:-len(ending)]
    n = a.grid
    tabs = [(col, row, tab_colours(col, row, n)) for row in range(n) for col in range(n)]
    write_svg(base + ".svg", n, size_pt, a.guides, tabs)
    write_pdf(base + ".pdf", n, size_pt, a.guides, tabs)
    print("%d tabs on a %s inch square, %.3f inch a tab" % (n * n, num(size_pt / 72), size_pt / 72 / n))
    print(base + ".svg")
    print(base + ".pdf")


if __name__ == "__main__":
    sys.exit(main())
