#!/usr/bin/env python3
"""DT Link Toolkit icons: the toolkit's app icon and one glyph icon per tool,
drawn as vector artwork.

The DT Link Toolkit's copy of the AZBMOST icon machinery (azbmost_icons.py,
ICONS_VERSION 2.2.0): every icon is drawn in a 1024-unit square through a small
"painter", so the same drawing is crisp on a Tk canvas (inside the windows, at
any size) and exact in SVG.  The painters, the lit tubes and the knot helpers
are AZBMOST's, unchanged; the artwork is the toolkit's own.

Colours are the DiLiuLab palette (gr_colors V3.3) and blends between its
entries. App icon: a charcoal squircle (neutral T80 to T100) with the Borromean
rings as lit tubes. Tool icons: a squircle in one palette hue (T80 to T100)
with a white or charcoal line glyph: a knot or link diagram (broken where a
strand passes under), or a plain sign.

    python3 dtlink_icons.py --svg OUT_DIR     write every icon as SVG
"""
from __future__ import annotations

import math
import re
import sys
from typing import Callable, Dict, Iterable, List, Optional, Sequence, Tuple

ICONS_VERSION = "1.0.0"   # the DT Link Toolkit port of azbmost_icons.py 2.2.0

LAB: Dict[str, Dict[str, str]] = {
    "red": {"T100": "#e64c4c", "T80": "#eb7070", "T60": "#f09494", "T40": "#f5b7b7", "T20": "#fadbdb"},
    "blue": {"T100": "#4c79e6", "T80": "#7094eb", "T60": "#94aff0", "T40": "#b7c9f5", "T20": "#dbe4fa"},
    "magenta": {"T100": "#e64cd2", "T80": "#eb70db", "T60": "#f094e4", "T40": "#f5b7ed", "T20": "#fadbf6"},
    "cyan": {"T100": "#4ce6cc", "T80": "#70ebd6", "T60": "#94f0e0", "T40": "#b7f5eb", "T20": "#dbfaf5"},
    "orange": {"T100": "#e69f4c", "T80": "#ebb270", "T60": "#f0c594", "T40": "#f5d9b7", "T20": "#faecdb"},
    "purple": {"T100": "#724ce6", "T80": "#8e70eb", "T60": "#aa94f0", "T40": "#c7b7f5", "T20": "#e3dbfa"},
    "green": {"T100": "#52e64c", "T80": "#75eb70", "T60": "#97f094", "T40": "#baf5b7", "T20": "#dcfadb"},
    "yellow": {"T100": "#d9e64c", "T80": "#e1eb70", "T60": "#e8f094", "T40": "#f0f5b7", "T20": "#f7fadb"},
    "mint": {"T100": "#4ce698", "T80": "#70ebad", "T60": "#94f0c1", "T40": "#b7f5d6", "T20": "#dbfaea"},
    "neutral": {"T100": "#000000", "T80": "#333333", "T60": "#666666", "T40": "#999999", "T20": "#cccccc"},
}


def lab(hue: str, tint: str = "T100") -> str:
    return LAB[hue][tint]


def _rgb(color: str) -> Tuple[int, int, int]:
    color = color.lstrip("#")
    return int(color[0:2], 16), int(color[2:4], 16), int(color[4:6], 16)


def mix(color_a: str, color_b: str, t: float) -> str:
    """Blend color_a toward color_b by t (0 keeps a, 1 gives b)."""
    ra, ga, ba = _rgb(color_a)
    rb, gb, bb = _rgb(color_b)
    t = max(0.0, min(1.0, float(t)))
    return "#%02x%02x%02x" % (round(ra + (rb - ra) * t), round(ga + (gb - ga) * t), round(ba + (bb - ba) * t))


def luminance(color: str) -> float:
    def lin(v: int) -> float:
        c = v / 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = _rgb(color)
    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


APP_TOP = LAB["neutral"]["T80"]
APP_BOTTOM = LAB["neutral"]["T100"]
CHARCOAL = LAB["neutral"]["T80"]
WHITE = "#ffffff"
BLACK = "#000000"
# Hues light enough to need a charcoal glyph rather than a white one.
LIGHT_HUES = {"cyan", "green", "yellow", "mint", "orange"}

ART = 1024.0
BODY0, BODY1 = 100.0, 924.0
# Toward the light (upper left, mostly from above): highlights sit on this side.
LIGHT = (-0.40, -0.917)


# ------------------------------------------------------------------ shape
def squircle_points(cx: float, cy: float, half: float, n: float = 4.6, steps: int = 180) -> List[Tuple[float, float]]:
    pts = []
    for i in range(steps):
        t = 2 * math.pi * i / steps
        c, s = math.cos(t), math.sin(t)
        x = cx + half * math.copysign(abs(c) ** (2 / n), c)
        y = cy + half * math.copysign(abs(s) ** (2 / n), s)
        pts.append((x, y))
    return pts


def squircle_halfwidth(dy: float, half: float, n: float = 4.6) -> float:
    v = 1 - abs(dy / half) ** n
    return half * (v ** (1 / n)) if v > 0 else 0.0


def body_color(y: float, top: str = APP_TOP, bottom: str = APP_BOTTOM) -> str:
    """The squircle's own colour at height y (its vertical gradient)."""
    return mix(top, bottom, (y - BODY0) / (BODY1 - BODY0))


# --------------------------------------------------------------- geometry
Pt = Tuple[float, float]


def _unit(dx: float, dy: float) -> Pt:
    d = math.hypot(dx, dy) or 1.0
    return dx / d, dy / d


def arc_points(cx: float, cy: float, rx: float, ry: Optional[float], a0: float, a1: float,
               n: Optional[int] = None) -> List[Pt]:
    """Points on an ellipse from angle a0 to a1 (degrees, counterclockwise as seen on screen)."""
    ry = rx if ry is None else ry
    n = n or max(8, int(abs(a1 - a0) / 3))
    out = []
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * i / n)
        out.append((cx + rx * math.cos(a), cy - ry * math.sin(a)))
    return out


def bezier(p0: Pt, p1: Pt, p2: Pt, p3: Pt, n: int = 40) -> List[Pt]:
    out = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        out.append((u * u * u * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t * t * t * p3[0],
                    u * u * u * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t * t * t * p3[1]))
    return out


def polyline_normals(pts: Sequence[Pt]) -> List[Pt]:
    """Unit normals (tangent turned 90 degrees) at every point of a polyline."""
    n = len(pts)
    out = []
    for i in range(n):
        a = pts[max(0, i - 1)]
        b = pts[min(n - 1, i + 1)]
        tx, ty = _unit(b[0] - a[0], b[1] - a[1])
        out.append((-ty, tx))
    return out


def offset_polyline(pts: Sequence[Pt], d: float) -> List[Pt]:
    return [(x + nx * d, y + ny * d) for (x, y), (nx, ny) in zip(pts, polyline_normals(pts))]


def rrect_points(x0: float, y0: float, x1: float, y1: float, r: float, n: int = 10) -> List[Pt]:
    pts: List[Pt] = []
    for cx, cy, a0 in ((x1 - r, y0 + r, 0), (x0 + r, y0 + r, 90), (x0 + r, y1 - r, 180), (x1 - r, y1 - r, 270)):
        pts += arc_points(cx, cy, r, r, a0, a0 + 90, n)
    return pts


def rotate(pts: Iterable[Pt], cx: float, cy: float, deg: float) -> List[Pt]:
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return [(cx + (x - cx) * c + (y - cy) * s, cy - (x - cx) * s + (y - cy) * c) for x, y in pts]


def arrow_parts(pts: Sequence[Pt], width: float, arrow: str,
                shape: Optional[Tuple[float, float, float]] = None) -> Tuple[List[Pt], List[List[Pt]]]:
    """Shorten a polyline for its arrowheads and return (line points, head triangles).

    shape = (length, back, half-spread) of each head: the head is a triangle with its
    tip at the end of the line, `length` long, `half-spread` beyond the line's edge.
    The same geometry serves both painters, so arrows match exactly.
    """
    pts = list(pts)
    length, _back, spread = shape or (width * 2.3, width * 2.3, width * 0.95)
    heads = []
    ends = []
    if arrow in ("last", "both"):
        ends.append(("last", pts[-1], pts[-2]))
    if arrow in ("first", "both"):
        ends.append(("first", pts[0], pts[1]))
    for which, tip, prev in ends:
        ux, uy = _unit(tip[0] - prev[0], tip[1] - prev[1])
        px, py = -uy, ux
        base = (tip[0] - ux * length, tip[1] - uy * length)
        hw = width / 2 + spread
        heads.append([tip, (base[0] + px * hw, base[1] + py * hw), (base[0] - px * hw, base[1] - py * hw)])
        stop = (tip[0] - ux * length * 0.7, tip[1] - uy * length * 0.7)
        if which == "last":
            pts[-1] = stop
        else:
            pts[0] = stop
    return pts, heads


# --------------------------------------------------------------- painters
class _Painter:
    """What both painters share: arrows are drawn as polygons, identically.

    detail: device pixels per art unit (about 1 for the 1024-px SVG, about 0.1 for a
    50-point canvas on a retina screen); helpers use it to draw fewer, longer strokes
    when the icon is small.
    """

    detail = 1.0

    def line(self, pts: Sequence[Pt], color: str, width: float, smooth: bool = False, cap: str = "round",
             arrow: Optional[str] = None, arrowshape: Optional[Tuple[float, float, float]] = None) -> None:
        pts = list(pts)
        if arrow:
            pts, heads = arrow_parts(pts, width, arrow, arrowshape)
            self._line(pts, color, width, smooth, cap)
            for head in heads:
                self.poly(head, color, color, width * 0.22)
        else:
            self._line(pts, color, width, smooth, cap)

    def _line(self, pts, color, width, smooth, cap) -> None:  # pragma: no cover - abstract
        raise NotImplementedError

    def poly(self, pts, fill, outline="", width=0.0, smooth=False) -> None:  # pragma: no cover - abstract
        raise NotImplementedError

    # Finishing touches only the SVG painter can show (a Tk canvas has no blur or
    # transparency): no-ops here.
    def begin(self, effect: str) -> None:
        return

    def end(self) -> None:
        return


class CanvasPainter(_Painter):
    """Draws 1024-unit artwork onto a Tk canvas; the squircle fills `size`."""

    def __init__(self, canvas, size: float, ox: float = 0.0, oy: float = 0.0) -> None:
        self.c = canvas
        self.k = size / (BODY1 - BODY0)
        self.ox = ox - BODY0 * self.k
        self.oy = oy - BODY0 * self.k
        self.size = size
        self.detail = 2.0 * self.k  # retina: two pixels per point
        self._bg: Optional[Tuple[str, str]] = None
        self._glows: List[Tuple[float, float, float, str, float]] = []

    def X(self, x: float) -> float:
        return self.ox + x * self.k

    def Y(self, y: float) -> float:
        return self.oy + y * self.k

    def _flat(self, pts: Iterable[Pt]) -> List[float]:
        out: List[float] = []
        for x, y in pts:
            out += [self.X(x), self.Y(y)]
        return out

    def _rows(self) -> List[float]:
        rows = max(12, int((BODY1 - BODY0) * self.k * 2))
        return [BODY0 + (BODY1 - BODY0) * i / rows for i in range(rows + 1)]

    def _inner_halfwidth(self, y: float) -> float:
        """Half-width of a scanline at y that stays 0.6 pt inside the squircle on every
        side, so the outline drawn by _edge alone defines the edge."""
        half = (BODY1 - BODY0) / 2
        reach = (0.5 + 0.6) / self.k
        return min(squircle_halfwidth(y - 512 - reach, half), squircle_halfwidth(y - 512 + reach, half)) - 0.6 / self.k

    def _edge(self) -> None:
        # An outline in the gradient's own colour along the edge: it alone draws the
        # squircle's boundary, smoothly, over the scanlines' stepped ends.
        top, bottom = self._bg or (APP_TOP, APP_BOTTOM)
        w = 2.0  # points
        half = (BODY1 - BODY0) / 2 - (w / 2) / self.k
        pts = squircle_points(512, 512, half, steps=240)
        pts.append(pts[0])
        prev = None
        for i in range(len(pts) - 1):
            col = body_color((pts[i][1] + pts[i + 1][1]) / 2, top, bottom)
            if prev and prev[0] == col:
                prev[1].append(pts[i + 1])
                continue
            if prev:
                self.c.create_line(*self._flat(prev[1]), fill=prev[0], width=w, capstyle="round", joinstyle="round")
            prev = (col, [pts[i], pts[i + 1]])
        if prev:
            self.c.create_line(*self._flat(prev[1]), fill=prev[0], width=w, capstyle="round", joinstyle="round")

    def background(self, top: str, bottom: str) -> None:
        # Scanlines through the squircle give a crisp gradient without images.
        self._bg = (top, bottom)
        cx = (BODY0 + BODY1) / 2
        for y in self._rows():
            hw = self._inner_halfwidth(y)
            if hw <= 0.5:
                continue
            self.c.create_line(self.X(cx - hw), self.Y(y), self.X(cx + hw), self.Y(y), fill=body_color(y, top, bottom),
                               width=1.0, capstyle="butt")
        self._edge()

    def glow(self, cx: float, cy: float, r: float, color: str, opacity: float = 0.45) -> None:
        """The radial glow, baked into the scanlines it covers (no transparency on a canvas)."""
        if not self._bg:
            return
        self._glows.append((cx, cy, r, color, opacity))
        top, bottom = self._bg
        piece = 1.6 / self.k  # about 1.6 points per piece
        for y in self._rows():
            dy = y - cy
            if abs(dy) >= r:
                continue
            hw = self._inner_halfwidth(y)
            span = math.sqrt(r * r - dy * dy)
            x0, x1 = max(512 - hw, cx - span), min(512 + hw, cx + span)
            if x1 - x0 <= 0.5:
                continue
            base = body_color(y, top, bottom)
            n = max(1, int((x1 - x0) / piece))
            for j in range(n):
                xa = x0 + (x1 - x0) * j / n
                xb = x0 + (x1 - x0) * (j + 1) / n
                d = math.hypot((xa + xb) / 2 - cx, dy) / r
                col = mix(base, color, opacity * max(0.0, 1 - d))
                xe = min(x1, xb + 0.4 / self.k)
                self.c.create_line(self.X(xa), self.Y(y), self.X(xe), self.Y(y), fill=col, width=1.0, capstyle="butt")
        self._edge()

    def sheen(self) -> None:
        """Skipped on a canvas: at window sizes a rim highlight only reads as a seam."""
        return

    def _line(self, pts, color, width, smooth, cap) -> None:
        kw = dict(fill=color, width=max(0.6, width * self.k), capstyle=cap, joinstyle="round")
        if smooth:
            kw.update(smooth=True, splinesteps=16)
        self.c.create_line(*self._flat(pts), **kw)

    def poly(self, pts: Sequence[Pt], fill: str, outline: str = "", width: float = 0.0,
             smooth: bool = False) -> None:
        kw = dict(fill=fill, outline=outline, width=max(0.0, width * self.k) if outline else 0.0, joinstyle="round")
        if smooth:
            kw.update(smooth=True, splinesteps=16)
        self.c.create_polygon(*self._flat(pts), **kw)

    def circle(self, cx: float, cy: float, r: float, fill: str = "", outline: str = "", width: float = 0.0) -> None:
        self.c.create_oval(self.X(cx - r), self.Y(cy - r), self.X(cx + r), self.Y(cy + r), fill=fill,
                           outline=outline, width=max(0.0, width * self.k) if outline else 0.0)


_COLOR_RE = re.compile(r'(?:stroke|fill)="(#[0-9a-fA-F]{6})"')


class SvgPainter(_Painter):
    """The same artwork as SVG, with soft shadow, glow, bloom and sheen."""

    def __init__(self) -> None:
        self.items: List[str] = []
        self.defs: List[str] = []
        self._gid = 0
        self._body_d = ""
        self._stack: List[Tuple[str, int]] = []
        self._bg: Optional[Tuple[str, str]] = None
        self._glows: List[Tuple[float, float, float, str, float]] = []

    def _id(self, prefix: str) -> str:
        self._gid += 1
        return f"{prefix}{self._gid}"

    @staticmethod
    def _d(pts: Sequence[Pt], closed: bool = False, smooth: bool = False) -> str:
        pts = list(pts)
        if not smooth or len(pts) < 3:
            d = "M " + " L ".join(f"{x:.1f} {y:.1f}" for x, y in pts)
            return d + (" Z" if closed else "")
        # Tk's smooth=true: a quadratic B-spline through the segment midpoints.
        if closed:
            ext = pts + [pts[0], pts[1]]
            mids = [((ext[i][0] + ext[i + 1][0]) / 2, (ext[i][1] + ext[i + 1][1]) / 2) for i in range(len(ext) - 1)]
            d = f"M {mids[0][0]:.1f} {mids[0][1]:.1f}"
            for i in range(1, len(ext) - 1):
                d += f" Q {ext[i][0]:.1f} {ext[i][1]:.1f} {mids[i][0]:.1f} {mids[i][1]:.1f}"
            return d + " Z"
        mids = [((pts[i][0] + pts[i + 1][0]) / 2, (pts[i][1] + pts[i + 1][1]) / 2) for i in range(len(pts) - 1)]
        d = f"M {pts[0][0]:.1f} {pts[0][1]:.1f} L {mids[0][0]:.1f} {mids[0][1]:.1f}"
        for i in range(1, len(pts) - 1):
            d += f" Q {pts[i][0]:.1f} {pts[i][1]:.1f} {mids[i][0]:.1f} {mids[i][1]:.1f}"
        return d + f" L {pts[-1][0]:.1f} {pts[-1][1]:.1f}"

    def background(self, top: str, bottom: str) -> None:
        self._bg = (top, bottom)
        gid = self._id("bg")
        self.defs.append(
            f'<linearGradient id="{gid}" x1="0" y1="{BODY0}" x2="0" y2="{BODY1}" gradientUnits="userSpaceOnUse">'
            f'<stop offset="0" stop-color="{top}"/><stop offset="1" stop-color="{bottom}"/></linearGradient>')
        d = self._d(squircle_points(512, 512, (BODY1 - BODY0) / 2), closed=True)
        self.defs.append(
            '<filter id="shadow" x="-20%" y="-20%" width="140%" height="140%">'
            '<feGaussianBlur in="SourceAlpha" stdDeviation="5"/><feOffset dy="4" result="s1"/>'
            '<feComponentTransfer in="s1" result="s1a"><feFuncA type="linear" slope="0.22"/></feComponentTransfer>'
            '<feGaussianBlur in="SourceAlpha" stdDeviation="18"/><feOffset dy="14" result="s2"/>'
            '<feComponentTransfer in="s2" result="s2a"><feFuncA type="linear" slope="0.30"/></feComponentTransfer>'
            '<feMerge><feMergeNode in="s2a"/><feMergeNode in="s1a"/><feMergeNode in="SourceGraphic"/></feMerge>'
            '</filter>')
        self.items.append(f'<path d="{d}" fill="url(#{gid})" filter="url(#shadow)"/>')
        self.defs.append(f'<clipPath id="body"><path d="{d}"/></clipPath>')
        self._body_d = d

    def sheen(self) -> None:
        gid = self._id("sh")
        self.defs.append(
            f'<linearGradient id="{gid}" x1="0" y1="{BODY0}" x2="0" y2="560" gradientUnits="userSpaceOnUse">'
            '<stop offset="0" stop-color="#ffffff" stop-opacity="0.10"/>'
            '<stop offset="1" stop-color="#ffffff" stop-opacity="0"/></linearGradient>')
        rid = self._id("rim")
        self.defs.append(
            f'<linearGradient id="{rid}" x1="0" y1="{BODY0}" x2="0" y2="{BODY1}" gradientUnits="userSpaceOnUse">'
            '<stop offset="0" stop-color="#ffffff" stop-opacity="0.30"/>'
            '<stop offset="0.35" stop-color="#ffffff" stop-opacity="0.06"/>'
            '<stop offset="1" stop-color="#ffffff" stop-opacity="0.03"/></linearGradient>')
        self.items.append(f'<path d="{self._body_d}" fill="url(#{gid})"/>')
        self.items.append(f'<path d="{self._body_d}" fill="none" stroke="url(#{rid})" '
                          'stroke-width="5" clip-path="url(#body)"/>')

    def glow(self, cx: float, cy: float, r: float, color: str, opacity: float = 0.45) -> None:
        self._glows.append((cx, cy, r, color, opacity))
        gid = self._id("gl")
        self.defs.append(
            f'<radialGradient id="{gid}" cx="{cx}" cy="{cy}" r="{r}" gradientUnits="userSpaceOnUse">'
            f'<stop offset="0" stop-color="{color}" stop-opacity="{opacity}"/>'
            f'<stop offset="1" stop-color="{color}" stop-opacity="0"/></radialGradient>')
        self.items.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="url(#{gid})" clip-path="url(#body)"/>')

    def begin(self, effect: str) -> None:
        self._stack.append((effect, len(self.items)))

    def end(self) -> None:
        if not self._stack:
            return
        effect, start = self._stack.pop()
        body = self.items[start:]
        del self.items[start:]
        if effect == "bloom":
            # A blurred copy of the bright strokes, screened over the artwork: the strands
            # glow, and the glow also spills over the gaps they cut.
            bright = []
            for item in body:
                m = _COLOR_RE.search(item)
                if m and luminance(m.group(1)) > 0.10:
                    bright.append(item)
            fid = self._id("bloom")
            self.defs.append(f'<filter id="{fid}" x="-25%" y="-25%" width="150%" height="150%">'
                             '<feGaussianBlur stdDeviation="16"/></filter>')
            self.items.extend(body)
            self.items.append(f'<g clip-path="url(#body)" style="mix-blend-mode:screen">'
                              f'<g filter="url(#{fid})" opacity="0.42">{"".join(bright)}</g></g>')
        elif effect == "lift":
            # A soft drop shadow under a tool glyph, cast by its ink only: strokes in the
            # tile's own colours (knock-outs) cast none.
            ink = [item for item in body if not self._on_tile(item)]
            fid = self._id("lift")
            self.defs.append(f'<filter id="{fid}" x="-25%" y="-25%" width="150%" height="150%">'
                             '<feGaussianBlur in="SourceAlpha" stdDeviation="10"/><feOffset dy="9"/>'
                             '<feComponentTransfer><feFuncA type="linear" slope="0.20"/></feComponentTransfer>'
                             '</filter>')
            self.items.append(f'<g filter="url(#{fid})" clip-path="url(#body)">{"".join(ink)}</g>')
            self.items.extend(body)
        else:
            self.items.extend(body)

    def _on_tile(self, item: str) -> bool:
        """Whether an item is painted in the tile's own gradient colours (a knock-out)."""
        m = _COLOR_RE.search(item)
        if not m or not self._bg:
            return False
        c = _rgb(m.group(1))
        a, b = _rgb(self._bg[0]), _rgb(self._bg[1])
        span = sum((b[i] - a[i]) ** 2 for i in range(3)) or 1
        t = max(0.0, min(1.0, sum((c[i] - a[i]) * (b[i] - a[i]) for i in range(3)) / span))
        return all(abs(c[i] - (a[i] + (b[i] - a[i]) * t)) <= 2 for i in range(3))

    def _line(self, pts, color, width, smooth, cap) -> None:
        d = self._d(pts, smooth=smooth)
        cap_svg = {"round": "round", "butt": "butt", "projecting": "square"}.get(cap, "round")
        self.items.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{width:.2f}" '
                          f'stroke-linecap="{cap_svg}" stroke-linejoin="round"/>')

    def poly(self, pts, fill, outline="", width=0.0, smooth=False) -> None:
        d = self._d(pts, closed=True, smooth=smooth)
        stroke = f' stroke="{outline}" stroke-width="{width:.2f}" stroke-linejoin="round"' if outline else ""
        self.items.append(f'<path d="{d}" fill="{fill or "none"}"{stroke}/>')

    def circle(self, cx, cy, r, fill="", outline="", width=0.0) -> None:
        stroke = f' stroke="{outline}" stroke-width="{width:.2f}"' if outline else ""
        self.items.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="{fill or "none"}"{stroke}/>')

    def svg(self) -> str:
        while self._stack:
            self.end()
        # isolation keeps the screen-blended bloom inside the icon (the page stays transparent)
        return ('<svg xmlns="http://www.w3.org/2000/svg" width="1024" height="1024" viewBox="0 0 1024 1024">'
                f'<defs>{"".join(self.defs)}</defs><g style="isolation:isolate">{"".join(self.items)}</g></svg>')


# ------------------------------------------------------------- strands
DEEP = mix(BLACK, CHARCOAL, 0.43)  # #161616: what a strand fades toward as it turns away


def _merged(p, pts, colors, widths, cap, a, b) -> None:
    i = a
    while i < b:
        j = i + 1
        while j < b and colors[j] == colors[i] and abs(widths[j] - widths[i]) < 0.05:
            j += 1
        p.line(pts[i:j + 1], colors[i], widths[i], cap=cap)
        i = j


def stroke_runs(p, pts: Sequence[Pt], colors: Sequence[str], widths: Sequence[float], cap: str = "round",
                ends: Tuple[bool, bool] = (True, True)) -> None:
    """A polyline with a colour and width per segment; equal neighbours merge into one stroke.

    Pieces join with round caps (with finely stepped colours the caps' arcs do not
    show). ends: whether the polyline's own start / end are round. A square end is drawn
    as one single stroke over its last half-width, stopping exactly at its point, so a
    run that continues in another stroke joins it without anything spilling across.
    """
    n = len(pts) - 1
    if n < 1:
        return
    if cap != "round" or (ends[0] and ends[1]):
        _merged(p, pts, colors, widths, cap, 0, n)
        return
    e = max(widths) / 2
    cum = [0.0]
    for i in range(n):
        cum.append(cum[-1] + math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]))
    total = cum[-1]
    i0 = 0 if ends[0] else next((i for i in range(1, n + 1) if cum[i] >= e), n)
    i1 = n if ends[1] else next((i for i in range(n - 1, -1, -1) if total - cum[i] >= e), 0)
    if i0 >= i1:
        p.line(pts, colors[n // 2], max(widths), cap="butt")
        return
    if i0 > 0:
        p.line(pts[:i0 + 1], colors[i0 // 2], max(widths[:i0]), cap="butt")
    if i1 < n:
        p.line(pts[i1:], colors[(i1 + n) // 2], max(widths[i1:]), cap="butt")
    _merged(p, pts, colors, widths, "round", i0, i1)


def surface(p, x: float, y: float) -> str:
    """What the tile shows at (x, y) before any artwork: its gradient and glows."""
    top, bottom = getattr(p, "_bg", None) or (APP_TOP, APP_BOTTOM)
    color = body_color(y, top, bottom)
    for gx, gy, r, gc, op in getattr(p, "_glows", ()):
        d = math.hypot(x - gx, y - gy) / r
        if d < 1:
            color = mix(color, gc, op * (1 - d))
    return color


def cut_color(p, dark: float = 0.18) -> Callable[[float, float], str]:
    """The colour of the gap a strand cuts through what lies behind it: the surface, a
    little deeper, so the cut reads as a clean gap and not as an outline."""
    if getattr(p, "detail", 1.0) < 0.5:
        dark *= 0.25  # small: a darker cut would only show as a beaded outline
    return lambda x, y: mix(surface(p, x, y), BLACK, dark)


def cut_polyline(pts: Sequence[Pt], s0: float, s1: float) -> List[Pt]:
    """The part of a polyline between arc lengths s0 and s1."""
    out: List[Pt] = []
    acc = 0.0
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        seg = math.hypot(b[0] - a[0], b[1] - a[1])
        if seg <= 0:
            continue
        lo, hi = acc, acc + seg
        if hi >= s0 and lo <= s1:
            t0 = max(0.0, (s0 - lo) / seg)
            t1 = min(1.0, (s1 - lo) / seg)
            q0 = (a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0)
            q1 = (a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1)
            if not out:
                out.append(q0)
            out.append(q1)
        acc = hi
    return out


def polyline_length(pts: Sequence[Pt]) -> float:
    return sum(math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(len(pts) - 1))


def halo_line(p, pts: Sequence[Pt], color, width: float, caps: Tuple[bool, bool] = (False, False),
              strips: int = 1) -> None:
    """A wide stroke under a strand that cuts it out of whatever lies behind.

    color: a colour or a function of (x, y) (so the cut can match the surface). The ends
    are square unless capped, so consecutive runs of one strand join without a seam; the
    middle has round joins.
    """
    colfn = color if callable(color) else (lambda _x, _y, c=color: c)
    if strips > 1:
        # side by side strips, each coloured where it lies: a wide cut then matches a
        # surface that changes across it (the glow)
        w = width / strips
        for k in range(strips):
            off = (k - (strips - 1) / 2) * w
            halo_line(p, offset_polyline(pts, off) if off else pts, colfn, w + 2.0, caps)
        return

    def mid(a, b):
        return colfn((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)

    total = polyline_length(pts)
    e = width / 2
    if total <= 2 * e + 1:
        cap = "round" if (caps[0] and caps[1]) else "butt"
        p.line(pts, mid(pts[0], pts[-1]), width, cap=cap)
        for flag, q in zip(caps, (pts[0], pts[-1])):
            if flag and cap == "butt":
                p.circle(q[0], q[1], e, fill=colfn(q[0], q[1]))
        return
    body = cut_polyline(pts, e, total - e)
    cols = [mid(body[i], body[i + 1]) for i in range(len(body) - 1)]
    stroke_runs(p, body, cols, [width] * len(cols))
    for flag, piece in ((caps[0], cut_polyline(pts, 0, e)), (caps[1], cut_polyline(pts, total - e, total))):
        if len(piece) >= 2:
            p.line(piece, mid(piece[0], piece[-1]), width, cap="round" if flag else "butt")


def _extend_open_ends(run, caps: Tuple[bool, bool], by: float):
    """Lengthen a run's open (square) ends a little along their tangents, so a run and
    its neighbour overlap instead of meeting edge to edge (which leaves a hairline)."""
    run = list(run)
    if not caps[0]:
        a, b = run[0], run[1]
        ux, uy = _unit(a[0] - b[0], a[1] - b[1])
        run.insert(0, (a[0] + ux * by, a[1] + uy * by) + tuple(a[2:]))
    if not caps[1]:
        a, b = run[-1], run[-2]
        ux, uy = _unit(a[0] - b[0], a[1] - b[1])
        run.append((a[0] + ux * by, a[1] + uy * by) + tuple(a[2:]))
    return run


def _toward_light(pts: Sequence[Pt], amounts: Sequence[float]) -> List[Pt]:
    """Shift each point sideways toward the light by amounts[i] (0 where the strand runs
    straight at the light)."""
    out = []
    for (x, y), (nx, ny), a in zip(pts, polyline_normals(pts), amounts):
        o = a * (nx * LIGHT[0] + ny * LIGHT[1])
        out.append((x + nx * o, y + ny * o))
    return out


def tube(p, run, color: str, width: float, back: str = DEEP, halo=None, gap: float = 9.0, shade: float = 0.40,
         thin: float = 0.82, hi: float = 0.55, rim: float = 0.42, caps: Tuple[bool, bool] = (False, False),
         levels: int = 48, halo_from: float = 0.0) -> None:
    """One run of a strand drawn as a lit tube.

    run: [(x, y, d)] with d in -1..1 (1 = nearest the viewer). Passes: a halo that cuts
    the strand cleanly out of anything drawn before it; the tube as a darker rim with a
    core set toward the light (so it reads round); and a highlight line. The tube darkens
    and thins as it turns away.
    halo: a colour, a function of (x, y) giving one, or None. caps: the run starts / ends
    a strand (round halo ends there). rim: how much darker the tube's edges are.
    halo_from: cut only where the tube is at least this near (0..1), e.g. to keep the
    cut away from the joints of a helix strand.
    """
    if len(run) < 2:
        return
    detail = getattr(p, "detail", 1.0)
    levels = max(4, min(levels, int(levels * detail * 1.5)))
    run = _extend_open_ends(run, caps, 3.0)
    pts = [(s[0], s[1]) for s in run]
    kk = [(s[2] + 1) / 2 for s in run]
    seg = [round((kk[i] + kk[i + 1]) / 2 * levels) / levels for i in range(len(run) - 1)]
    if callable(color):  # a colour along the run: color(f), f = 0..1
        n = len(seg)
        base = [color((i + 0.5) / n) for i in range(n)]
        cols = [mix(back, c, shade + (1 - shade) * k) for c, k in zip(base, seg)]
    else:
        cols = [mix(back, color, shade + (1 - shade) * k) for k in seg]
    wids = [width * (thin + (1 - thin) * k) for k in seg]
    pw = [width * (thin + (1 - thin) * k) for k in kk]
    if halo is not None:
        hw = sum(wids) / len(wids) + 2 * gap
        i, n = 0, len(pts)
        while i < n:
            if kk[i] < halo_from:
                i += 1
                continue
            j = i
            while j + 1 < n and kk[j + 1] >= halo_from:
                j += 1
            if j > i:
                halo_line(p, pts[i:j + 1], halo, hw, (caps[0] and i == 0, caps[1] and j == n - 1))
            i = j + 1
    if rim > 0:
        rims = [mix(c, BLACK, rim) for c in cols]
        if detail < 0.5:  # small: one stroke for the outline keeps the edge smooth
            rims = [rims[len(rims) // 2]] * len(rims)
            wids = [max(wids)] * len(wids)
        stroke_runs(p, pts, rims, wids, ends=caps)
        stroke_runs(p, _toward_light(pts, [w * 0.10 for w in pw]), cols, [w * 0.70 for w in wids], ends=caps)
    else:
        stroke_runs(p, pts, cols, wids, ends=caps)
    if hi > 0:
        hp = _toward_light(pts, [w * 0.22 for w in pw])
        i = 0
        n = len(seg)
        while i < n:
            if seg[i] <= 0.6:
                i += 1
                continue
            j = i
            while j < n and seg[j] > 0.6:
                j += 1
            hc = [mix(cols[m], WHITE, hi * ((seg[m] - 0.6) / 0.4) ** 1.2) for m in range(i, j)]
            stroke_runs(p, hp[i:j + 1], hc, [wids[m] * 0.22 for m in range(i, j)])
            i = j


def split_runs(samples, level: float = 0.0):
    """Split [(x, y, d)] where d crosses `level`: [(in_front, run), ...] with the crossing point shared."""
    runs = []
    cur = [samples[0]]
    front = samples[0][2] >= level
    for s in samples[1:]:
        f = s[2] >= level
        if f != front:
            a = cur[-1]
            t = (level - a[2]) / ((s[2] - a[2]) or 1e-9)
            m = (a[0] + (s[0] - a[0]) * t, a[1] + (s[1] - a[1]) * t, level)
            cur.append(m)
            runs.append((front, cur))
            cur = [m]
            front = f
        cur.append(s)
    runs.append((front, cur))
    return runs


def helix_samples(cx: float, y_top: float, y_bot: float, radius: float, turns: float, phase: float,
                  n: int = 160) -> List[Tuple[float, float, float]]:
    """One strand of an upright right-handed helix, bottom to top: [(x, y, depth)].

    depth = -sin(t) > 0 toward the viewer, so the strand runs in front while x grows
    and climbs: front segments slope "/" as a right-handed helix must.
    """
    out = []
    for i in range(n + 1):
        f = i / n
        t = phase + 2 * math.pi * turns * f
        out.append((cx + radius * math.cos(t), y_bot + (y_top - y_bot) * f, -math.sin(t)))
    return out


def draw_strands(p, strands, rungs=(), width: float = 52.0, halo=None, gap: float = 9.0,
                 middle: Optional[Callable] = None, rung_split: float = 0.0, level: float = 0.3, **kw) -> None:
    """Strands [(samples, colour)] on one cylinder of depth: every back run, then the
    rungs (and `middle`, anything at the axis), then every front run. Two strands of
    one helix only ever cross with one in front and one behind (at depth about +-0.9),
    so this order is exact. Runs split at depth `level` rather than 0: the turn at the
    helix's silhouette, where the projected strand bends tighter than the tube is wide,
    then stays inside one stroke. Only front runs need a halo.
    rungs: [(a, b, colour_a, colour_b, width)] with a, b = (x, y, d)."""
    halo = cut_color(p) if halo is None else halo
    fronts = []
    backs = []
    for samples, color in strands:
        runs = split_runs(samples, level)
        # a stub at a strand's end reads as a lump: fold it into its neighbour
        if len(runs) > 1 and polyline_length([q[:2] for q in runs[0][1]]) < width * 1.6:
            runs = [(runs[1][0], runs[0][1] + runs[1][1][1:])] + runs[2:]
        if len(runs) > 1 and polyline_length([q[:2] for q in runs[-1][1]]) < width * 1.6:
            runs = runs[:-2] + [(runs[-2][0], runs[-2][1] + runs[-1][1][1:])]
        for i, (front, run) in enumerate(runs):
            caps = (i == 0, i == len(runs) - 1)
            (fronts if front else backs).append((run, color, caps))
    for run, color, caps in backs:
        tube(p, run, color, width, halo=None, caps=caps, **kw)
    if middle:
        middle()
    for a, b, ca, cb, w in rungs:
        rung(p, a, b, ca, cb, w, trim=(_rung_trim(strands, a, width, w, level),
                                       _rung_trim(strands, b, width, w, level)), split=rung_split)
    for run, color, caps in fronts:
        tube(p, run, color, width, halo=halo, gap=gap, caps=caps, halo_from=0.75, **kw)


def _rung_trim(strands, q, width: float, rung_w: float, level: float) -> float:
    """How far a rung must stop short of strand point q: to the tube's edge, measured
    along the rung, when the strand there is drawn before the rung (behind it)."""
    best = None
    for samples, _c in strands:
        for i, s in enumerate(samples):
            d2 = (s[0] - q[0]) ** 2 + (s[1] - q[1]) ** 2
            if best is None or d2 < best[0]:
                best = (d2, samples, i)
    if best is None or best[0] > 400 or q[2] >= level:
        return width * 0.40
    _d2, samples, i = best
    a = samples[max(0, i - 1)]
    b = samples[min(len(samples) - 1, i + 1)]
    _tx, ty = _unit(b[0] - a[0], b[1] - a[1])
    return (width / 2) / max(0.3, abs(ty)) + rung_w / 2 + 3


def rung(p, a, b, ca: str, cb: str, width: float, trim=0.0, split: float = 0.0,
         back: str = DEEP, shade: float = 0.30) -> None:
    """A base pair between two strand points: two half-bars, shaded by depth.
    trim: how far each end stops short of its strand point (one value, or a pair)."""
    (x1, y1, d1), (x2, y2, d2) = a, b
    ta, tb = trim if isinstance(trim, tuple) else (trim, trim)
    length = math.hypot(x2 - x1, y2 - y1)
    if length < ta + tb + width:
        return
    ux, uy = (x2 - x1) / length, (y2 - y1) / length
    s = (x1 + ux * ta, y1 + uy * ta)
    e = (x2 - ux * tb, y2 - uy * tb)
    m = ((x1 + x2) / 2, (y1 + y2) / 2)
    k = ((d1 + d2) / 2 + 1) / 2
    p.line([s, (m[0] - ux * split, m[1] - uy * split)], mix(back, ca, shade + (1 - shade) * k), width)
    p.line([(m[0] + ux * split, m[1] + uy * split), e], mix(back, cb, shade + (1 - shade) * k), width)


# ---------------------------------------------------------------- knots
def trefoil(t: float, cx: float, cy: float, s: float):
    x = math.sin(t) + 2 * math.sin(2 * t)
    y = math.cos(t) - 2 * math.cos(2 * t)
    z = -math.sin(3 * t)
    return cx + s * x, cy + s * y, z


def _seg_hit(p1, p2, p3, p4):
    d = (p2[0] - p1[0]) * (p4[1] - p3[1]) - (p2[1] - p1[1]) * (p4[0] - p3[0])
    if abs(d) < 1e-12:
        return None
    ta = ((p3[0] - p1[0]) * (p4[1] - p3[1]) - (p3[1] - p1[1]) * (p4[0] - p3[0])) / d
    tb = ((p3[0] - p1[0]) * (p2[1] - p1[1]) - (p3[1] - p1[1]) * (p2[0] - p1[0])) / d
    if 0 <= ta < 1 and 0 <= tb < 1:
        return ta, tb
    return None


def find_crossings(pts3d) -> List[Tuple[float, float]]:
    """Self-crossings of a closed 3D polyline seen from +z: [(over_index, under_index)] as
    fractional indices (pts3d[-1] repeats pts3d[0])."""
    n = len(pts3d) - 1
    out = []
    for i in range(n):
        a, b = pts3d[i], pts3d[i + 1]
        for j in range(i + 2, n):
            if i == 0 and j == n - 1:
                continue
            c, d = pts3d[j], pts3d[j + 1]
            if max(a[0], b[0]) < min(c[0], d[0]) or max(c[0], d[0]) < min(a[0], b[0]):
                continue
            if max(a[1], b[1]) < min(c[1], d[1]) or max(c[1], d[1]) < min(a[1], b[1]):
                continue
            hit = _seg_hit(a, b, c, d)
            if hit:
                ta, tb = hit
                za = a[2] + (b[2] - a[2]) * ta
                zb = c[2] + (d[2] - c[2]) * tb
                out.append((i + ta, j + tb) if za > zb else (j + tb, i + ta))
    return out


class Rope:
    """A closed centreline dressed as a duplex: two strands winding round it.

    The rope is drawn whole once, then each over-crossing is drawn again on top
    (with its halo), which gives exact over/under without any depth artefacts.
    """

    def __init__(self, pts3d, radius: float, pitch: float, phases=(0.0, 2.4)) -> None:
        self.pts = [(x, y) for x, y, _ in pts3d]
        self.z = [z for _, _, z in pts3d]
        self.n = len(pts3d) - 1
        self.nrm = polyline_normals(self.pts)
        # close the normals smoothly
        a, b = self.pts[-2], self.pts[1]
        tx, ty = _unit(b[0] - a[0], b[1] - a[1])
        self.nrm[0] = self.nrm[-1] = (-ty, tx)
        self.s = [0.0]
        for i in range(self.n):
            self.s.append(self.s[-1] + math.hypot(self.pts[i + 1][0] - self.pts[i][0],
                                                  self.pts[i + 1][1] - self.pts[i][1]))
        self.length = self.s[-1]
        # a whole number of turns so the closed rope has no seam
        turns = max(1, round(self.length / pitch))
        self.pitch = self.length / turns
        self.r = radius
        self.phases = phases
        zmin, zmax = min(self.z), max(self.z)
        self.zk = [(z - zmin) / ((zmax - zmin) or 1) for z in self.z]
        step = max(1, self.n // 160)
        coarse = [(self.pts[i][0], self.pts[i][1], self.z[i]) for i in range(0, self.n + 1, step)]
        if coarse[-1][:2] != (self.pts[-1][0], self.pts[-1][1]):
            coarse.append((self.pts[-1][0], self.pts[-1][1], self.z[-1]))
        self.crossings = [(a * step, b * step) for a, b in find_crossings(coarse)]

    def strand(self, j: int, idx: Sequence[int]):
        """Strand j as [(x, y, depth)]. Right-handed: with the normal (-ty, tx) on a
        y-down screen, depth = -sin turns the strand anticlockwise about the direction
        of travel, so front segments lean clockwise from the axis ("/" on an upright
        axis), as in helix_samples."""
        out = []
        for i in idx:
            th = 2 * math.pi * self.s[i] / self.pitch + self.phases[j]
            x, y = self.pts[i]
            nx, ny = self.nrm[i]
            u = self.r * math.cos(th)
            out.append((x + nx * u, y + ny * u, -math.sin(th)))
        return out

    def window(self, center: float, half: float) -> List[int]:
        """Indices within arc length `half` of fractional index `center` (wrapping)."""
        n = self.n
        c = int(round(center)) % n
        idx = [c]
        acc = 0.0
        i = c
        while acc < half:
            j = (i - 1) % n
            acc += math.hypot(self.pts[i][0] - self.pts[j][0], self.pts[i][1] - self.pts[j][1])
            idx.insert(0, j)
            i = j
        acc = 0.0
        i = c
        while acc < half:
            j = (i + 1) % n
            acc += math.hypot(self.pts[j][0] - self.pts[i][0], self.pts[j][1] - self.pts[i][1])
            idx.append(j)
            i = j
        return idx




# ------------------------------------------------------------- app art
def _circle_pts(cx: float, cy: float, r: float, n: int = 240, a0: float = 90.0) -> List[Pt]:
    """A closed circle as a polyline (the last point repeats the first), counterclockwise on screen from a0."""
    return [(cx + r * math.cos(math.radians(a0 + 360.0 * i / n)), cy - r * math.sin(math.radians(a0 + 360.0 * i / n)))
            for i in range(n + 1)]


def _circle_hits(c1: Pt, c2: Pt, r: float) -> List[Pt]:
    """The two points where two circles of radius r cross."""
    dx, dy = c2[0] - c1[0], c2[1] - c1[1]
    d = math.hypot(dx, dy)
    if d <= 0 or d >= 2 * r:
        return []
    a = d / 2
    h = math.sqrt(max(0.0, r * r - a * a))
    mx, my = c1[0] + dx * a / d, c1[1] + dy * a / d
    return [(mx - dy * h / d, my + dx * h / d), (mx + dy * h / d, my - dx * h / d)]


def _arc_window(c: Pt, r: float, q: Pt, half: float, n: int = 40) -> List[Tuple[float, float, float]]:
    """The arc of circle (c, r) within arc length `half` of point q on it, as tube samples (x, y, depth 1)."""
    a = math.atan2(-(q[1] - c[1]), q[0] - c[0])
    da = half / r
    return [(c[0] + r * math.cos(a - da + 2 * da * i / n), c[1] - r * math.sin(a - da + 2 * da * i / n), 1.0)
            for i in range(n + 1)]


def art_dt_link(p) -> None:
    """The toolkit's mark: the Borromean rings (the toolkit's launcher icon), as three lit tubes in
    DiLiuLab blue, orange and green.  Each ring passes over the next at both of their crossings (blue
    over orange, orange over green, green over blue), so no two rings are linked and yet the three
    cannot be pulled apart -- the over/under of the real Borromean rings."""
    p.background(APP_TOP, APP_BOTTOM)
    p.glow(512, 548, 420, lab("blue"), 0.30)
    r, d, sw = 192.0, 116.0, 64.0
    cx, cy = 512.0, 556.0
    centres = [(cx + d * math.cos(math.radians(a)), cy - d * math.sin(math.radians(a))) for a in (90, 210, 330)]
    colours = [lab("blue"), lab("orange"), lab("green")]
    cut = cut_color(p, 0.0)
    p.begin("bloom")
    for c, col in zip(centres, colours):
        run = [(x, y, 1.0) for x, y in _circle_pts(c[0], c[1], r)]
        run += run[1:3]
        tube(p, run, col, sw, hi=0.45, rim=0.34, shade=0.45)
    for i in range(3):                     # ring i passes over ring i+1 at both of their crossings
        j = (i + 1) % 3
        for q in _circle_hits(centres[i], centres[j], r):
            window = _arc_window(centres[i], r, q, sw * 1.25 + 24)
            halo_line(p, [(x, y) for x, y, _ in window], cut, sw + 26, strips=3)
            tube(p, window, colours[i], sw, hi=0.45, rim=0.34, shade=0.45)
    p.end()
    p.sheen()


APP_ART: Dict[str, Callable] = {
    "dt_link": art_dt_link,
}


# ------------------------------------------------------------ tool glyphs
class Inks:
    """What a glyph draws with on its tile.

    a: main ink (white on dark hues, charcoal on light ones)
    b: secondary ink (a lighter tint of the hue, or neutral T60)
    c: accent ink (the hue's T100, or its T20 tint)
    tile(y): the tile's own colour at height y, for knock-out gaps.
    """

    def __init__(self, hue: str) -> None:
        self.hue = hue
        self.a, self.b, self.c = tool_inks(hue)
        if hue == "neutral":
            self.top, self.bottom = LAB["neutral"]["T80"], LAB["neutral"]["T100"]
        else:
            self.top, self.bottom = lab(hue, "T80"), lab(hue, "T100")

    def tile(self, y: float) -> str:
        return body_color(y, self.top, self.bottom)


W1, W2, W3 = 52.0, 36.0, 26.0  # main, secondary and fine stroke weights
HEAD = (96, 96, 30)  # arrowhead for main strokes: length, (unused), spread beyond the stroke's edge
HEAD_S = (66, 66, 22)  # arrowhead for fine strokes


def _densify(path: Sequence[Pt], per: int = 24) -> List[Pt]:
    out: List[Pt] = []
    for i in range(len(path) - 1):
        a, b = path[i], path[i + 1]
        for t in range(per):
            out.append((a[0] + (b[0] - a[0]) * t / per, a[1] + (b[1] - a[1]) * t / per))
    out.append(path[-1])
    return out


def _gaps(pts: Sequence[Pt], cuts: Sequence[Tuple[float, float]]) -> List[List[Pt]]:
    """The pieces of an open polyline left after removing [c - half, c + half] (arc
    lengths) for every (c, half): how an under-strand is drawn in a knot diagram."""
    total = polyline_length(pts)
    spans = sorted((max(0.0, c - h), min(total, c + h)) for c, h in cuts)
    pieces, s0 = [], 0.0
    for a, b in spans:
        if a > s0 + 1:
            pieces.append(cut_polyline(pts, s0, a))
        s0 = max(s0, b)
    if total > s0 + 1:
        pieces.append(cut_polyline(pts, s0, total))
    return [q for q in pieces if len(q) >= 2]


def _gap_half(under_w: float, over_w: float, gap: float, du: Pt, do: Pt) -> float:
    """Half-length to cut from an under-strand so it stops `gap` clear of the over-strand,
    allowing for its round cap and the angle between them."""
    a = _unit(*du)
    b = _unit(*do)
    sin = abs(a[0] * b[1] - a[1] * b[0])
    return (over_w / 2 + gap) / max(0.35, sin) + under_w / 2


def _arclen_at(pts: Sequence[Pt], index: float) -> float:
    i = int(index)
    s = polyline_length(pts[:i + 1])
    if i + 1 < len(pts):
        s += (index - i) * math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1])
    return s


def _knot_glyph(p, k: Inks, pts3d, width: float, gap: float = 18.0, ink: Optional[str] = None) -> None:
    """A closed curve in one ink, broken where it passes under itself."""
    ink = ink or k.a
    crossings = find_crossings(pts3d)
    n = len(pts3d) - 1
    # start the open polyline at an over-crossing, so no gap wraps round the seam
    start = int(round(crossings[0][0])) % n if crossings else 0
    xy = [(pts3d[(start + i) % n][0], pts3d[(start + i) % n][1]) for i in range(n + 1)]

    def direction(index: float) -> Pt:
        i = int(index) % n
        return (pts3d[(i + 1) % n][0] - pts3d[i][0], pts3d[(i + 1) % n][1] - pts3d[i][1])

    cuts = [(_arclen_at(xy, (under - start) % n), _gap_half(width, width, gap, direction(under), direction(over)))
            for over, under in crossings]
    for piece in _gaps(xy, cuts):
        p.line(piece, ink, width)




def _link_glyph(p, curves, gap: float = 18.0, closed: bool = True) -> None:
    """Curves [(pts3d, ink, width)] seen from +z, each broken where it passes under another curve or
    itself (larger z = nearer the viewer): how a link diagram is drawn.  closed: the curves are loops
    (the last point may repeat the first); otherwise they are open strands with round ends."""
    polys = []
    for pts, ink, width in curves:
        pts = [tuple(q) for q in pts]
        if closed and pts[0][:2] != pts[-1][:2]:
            pts.append(pts[0])
        polys.append((pts, ink, width))
    flat = [[(q[0], q[1]) for q in pts] for pts, _i, _w in polys]
    cuts: List[List[Tuple[float, float]]] = [[] for _ in polys]
    segs = [(i, k) for i, (pts, _i, _w) in enumerate(polys) for k in range(len(pts) - 1)]
    for ai, (i, a) in enumerate(segs):
        P = polys[i][0]
        a0, a1 = P[a], P[a + 1]
        for j, b in segs[ai + 1:]:
            if i == j:
                n = len(P) - 1
                if abs(a - b) <= 1 or (closed and abs(a - b) >= n - 1):
                    continue
            Q = polys[j][0]
            b0, b1 = Q[b], Q[b + 1]
            if max(a0[0], a1[0]) < min(b0[0], b1[0]) or max(b0[0], b1[0]) < min(a0[0], a1[0]):
                continue
            if max(a0[1], a1[1]) < min(b0[1], b1[1]) or max(b0[1], b1[1]) < min(a0[1], a1[1]):
                continue
            hit = _seg_hit(a0, a1, b0, b1)
            if not hit:
                continue
            ta, tb = hit
            za = a0[2] + (a1[2] - a0[2]) * ta
            zb = b0[2] + (b1[2] - b0[2]) * tb
            da = (a1[0] - a0[0], a1[1] - a0[1])
            db = (b1[0] - b0[0], b1[1] - b0[1])
            if za >= zb:
                cuts[j].append((_arclen_at(flat[j], b + tb), _gap_half(polys[j][2], polys[i][2], gap, db, da)))
            else:
                cuts[i].append((_arclen_at(flat[i], a + ta), _gap_half(polys[i][2], polys[j][2], gap, da, db)))
    for (pts, ink, width), xy, cs in zip(polys, flat, cuts):
        if not closed:
            for piece in _gaps(xy, cs):
                p.line(piece, ink, width)
            continue
        total = polyline_length(xy)
        if not cs:
            p.line(xy + [xy[1]], ink, width)
            continue
        pos = sorted(c for c, _h in cs)
        spans = [((pos[(m + 1) % len(pos)] - pos[m]) % total or total, m) for m in range(len(pos))]
        length, m = max(spans)
        start = (pos[m] + length / 2) % total
        loop = cut_polyline(xy, start, total) + cut_polyline(xy, 0, start)[1:]
        for piece in _gaps(loop, [((c - start) % total, h) for c, h in cs]):
            p.line(piece, ink, width)


def g_generic(p, k: Inks) -> None:
    for y, x in ((350, 404), (512, 620), (674, 460)):
        p.line([(262, y), (762, y)], k.b, W3)
        p.circle(x, y, 54, fill=k.a)


def g_draw(p, k: Inks) -> None:
    """A knot diagram: the trefoil, broken at its three under-crossings."""
    n = 360
    pts = [trefoil(2 * math.pi * i / n, 512, 552, 96) for i in range(n + 1)]
    _knot_glyph(p, k, pts, W1, gap=22)


def g_strand_passage(p, k: Inks) -> None:
    """One crossing, and the turn that passes its strand through the other (a crossing change)."""
    over = [(338, 338), (686, 686)]
    under = [(686, 338), (338, 686)]
    du = (under[1][0] - under[0][0], under[1][1] - under[0][1])
    do = (over[1][0] - over[0][0], over[1][1] - over[0][1])
    half = _gap_half(W1, W1, 22, du, do)
    for piece in _gaps(under, [(polyline_length(under) / 2, half)]):
        p.line(piece, k.a, W1)
    p.line(over, k.a, W1)
    p.line(arc_points(512, 512, 300, 300, 142, 38), k.b, W3, arrow="last", arrowshape=HEAD_S)
    p.line(arc_points(512, 512, 300, 300, 322, 218), k.b, W3, arrow="last", arrowshape=HEAD_S)


def g_score(p, k: Inks) -> None:
    """Diagrams ranked by their score: four bars, best first, and a star over the best."""
    base = 742
    for i, h in enumerate((372, 292, 226, 160)):
        x = 330 + 122 * i
        p.line([(x, base), (x, base - h)], k.a if i == 0 else k.b, 82, cap="butt")
    p.line([(262, base + 30), (762, base + 30)], k.a, W3)
    star = []
    for i in range(10):
        a = math.radians(90 + 36 * i)
        rr = 62 if i % 2 == 0 else 26
        star.append((330 + rr * math.cos(a), 278 - rr * math.sin(a)))
    p.poly(star, k.a, k.a, 6)


def g_puncture(p, k: Inks) -> None:
    """A diagram on the sphere with one face punctured: the drawing it gives in the plane."""
    cx, cy, r = 488, 548, 236
    p.line(_circle_pts(cx, cy, r) + [_circle_pts(cx, cy, r)[1]], k.a, W2)
    p.line(arc_points(cx, cy, r, 78, 180, 360), k.b, W3)
    p.line(arc_points(cx, cy, 92, r, 270, 450), k.b, W3)
    hx, hy = 604, 418
    p.circle(hx, hy, 62, fill=k.c, outline=k.a, width=W3)
    p.line([(hx + 58, hy - 58), (790, 234)], k.a, W3, arrow="last", arrowshape=HEAD_S)


def g_grid(p, k: Inks) -> None:
    """A grid diagram (arc presentation) of the trefoil: vertical runs pass over horizontal ones."""
    n, x0, step = 5, 262, 125
    for i in range(n):
        q = x0 + step * i
        p.line([(q, x0 - 20), (q, x0 + step * (n - 1) + 20)], k.c, 8)
        p.line([(x0 - 20, q), (x0 + step * (n - 1) + 20, q)], k.c, 8)
    xs = [0, 1, 2, 3, 4]             # row of the X in each column; the O sits 3 rows on
    os_ = [(c + 3) % n for c in range(n)]
    verticals = [(c, min(xs[c], os_[c]), max(xs[c], os_[c])) for c in range(n)]
    horizontals = []
    for r in range(n):
        cols = [c for c in range(n) if xs[c] == r or os_[c] == r]
        horizontals.append((r, min(cols), max(cols)))
    w = W2 + 6
    for r, c0, c1 in horizontals:
        y = x0 + step * r
        run = [(x0 + step * c0, y), (x0 + step * c1, y)]
        cuts = []
        for c, r0, r1 in verticals:
            if c0 < c < c1 and r0 < r < r1:
                cuts.append((step * (c - c0), _gap_half(w, w, 20, (1, 0), (0, 1))))
        for piece in _gaps(run, cuts):
            p.line(piece, k.a, w, cap="round")
    for c, r0, r1 in verticals:
        x = x0 + step * c
        p.line([(x, x0 + step * r0), (x, x0 + step * r1)], k.a, w, cap="round")


def g_bing(p, k: Inks) -> None:
    """Two loops clasped, the move a Bing double makes: each passes over the other once and under it once."""
    def stadium(x0, x1, yc, r, z_cap_side):
        """A closed loop: top run x0 -> x1, a cap, the bottom run back, the other cap.  z_cap_side
        ("right" or "left") lifts that cap over whatever it crosses."""
        pts = []
        for i in range(25):
            pts.append((x0 + (x1 - x0) * i / 24, yc - r, 0.0))
        for i in range(1, 37):
            a = math.radians(90 - 180 * i / 36)
            pts.append((x1 + r * math.cos(a), yc - r * math.sin(a), 1.0 if z_cap_side == "right" else 0.0))
        for i in range(1, 25):
            pts.append((x1 + (x0 - x1) * i / 24, yc + r, 0.0))
        for i in range(1, 36):
            a = math.radians(270 - 180 * i / 36)
            pts.append((x0 + r * math.cos(a), yc - r * math.sin(a), 1.0 if z_cap_side == "left" else 0.0))
        return pts
    a = stadium(316, 520, 566, 104, "right")
    b = stadium(504, 708, 458, 104, "left")
    _link_glyph(p, [(a, k.a, W1 - 4), (b, k.b, W1 - 4)], gap=20)


def g_canonical(p, k: Inks) -> None:
    """The DT labels round a diagram and the start that gives the canonical code; the dashed line, its symmetry."""
    cx, cy, r = 512, 532, 226
    for i in range(14):
        y0 = 196 + 47 * i
        p.line([(cx, y0), (cx, y0 + 26)], k.b, 14, cap="round")
    p.line(_circle_pts(cx, cy, r) + [_circle_pts(cx, cy, r)[1]], k.b, W3)
    for i in range(6):
        a = math.radians(90 - 60 * i)
        x, y = cx + r * math.cos(a), cy - r * math.sin(a)
        p.circle(x, y, 50 if i == 0 else 34, fill=k.a)
    p.line(arc_points(cx, cy, r + 92, r + 92, 78, -6), k.a, W3, arrow="last", arrowshape=HEAD_S)


def g_crossings(p, k: Inks) -> None:
    """Crossings round the sphere in two symmetry classes (filled and open): N = 2."""
    cx, cy, r = 512, 520, 244
    p.line(_circle_pts(cx, cy, r) + [_circle_pts(cx, cy, r)[1]], k.a, W2)
    tilt = math.radians(-20)
    ca, sa = math.cos(tilt), math.sin(tilt)

    def orbit(t):
        x, y = r * math.cos(t), 96 * math.sin(t)
        return cx + x * ca - y * sa, cy - (x * sa + y * ca)
    p.line([orbit(math.radians(180 + 180 * i / 60)) for i in range(61)], k.b, W3)
    for i in range(6):
        x, y = orbit(math.radians(15 + 60 * i))
        if i % 2 == 0:
            p.circle(x, y, 40, fill=k.a)
        else:
            p.circle(x, y, 38, fill=k.c, outline=k.a, width=16)


def g_convert(p, k: Inks) -> None:
    """One diagram, every notation: arrows both ways between two codes."""
    p.line([(270, 420), (754, 420)], k.a, W1, arrow="last", arrowshape=HEAD)
    p.line([(754, 604), (270, 604)], k.b, W1, arrow="last", arrowshape=HEAD)


def g_figure(p, k: Inks) -> None:
    """A picture of a link (the Hopf link) in its frame, read into a code."""
    p.poly(rrect_points(232, 252, 792, 772, 70), "", k.a, W2)
    r = 118
    a = [(452 + r * math.cos(2 * math.pi * i / 120), 512 - r * math.sin(2 * math.pi * i / 120),
          math.sin(2 * math.pi * i / 120)) for i in range(121)]
    b = [(572 + r * math.cos(2 * math.pi * i / 120), 512 - r * math.sin(2 * math.pi * i / 120),
          -math.sin(2 * math.pi * i / 120)) for i in range(121)]
    _link_glyph(p, [(a, k.a, W2 + 4), (b, k.b, W2 + 4)], gap=16)


def g_find(p, k: Inks) -> None:
    """A magnifier over a knot: looking a code up in SnapPy's tables."""
    cx, cy, r = 450, 452, 196
    n = 240
    pts = [trefoil(2 * math.pi * i / n, cx, cy + 22, 44) for i in range(n + 1)]
    _knot_glyph(p, k, pts, 30, gap=14, ink=k.b)
    p.line(_circle_pts(cx, cy, r) + [_circle_pts(cx, cy, r)[1]], k.a, W1)
    d = r / math.sqrt(2)
    p.line([(cx + d + 18, cy + d + 18), (772, 772)], k.a, 84, cap="round")


# Tool key -> (glyph, hue). "neutral" means a charcoal tile.  The keys are the launcher's tool keys.
TOOLS: Dict[str, Tuple[Callable, str]] = {
    "generic": (g_generic, "blue"),
    "draw": (g_draw, "blue"),
    "strand-passage": (g_strand_passage, "red"),
    "score": (g_score, "orange"),
    "puncture": (g_puncture, "cyan"),
    "grid": (g_grid, "green"),
    "bing": (g_bing, "magenta"),
    "canonical": (g_canonical, "mint"),
    "crossings": (g_crossings, "yellow"),
    "convert": (g_convert, "purple"),
    "figure": (g_figure, "blue"),
    "find": (g_find, "neutral"),
}


def tool_inks(hue: str) -> Tuple[str, str, str]:
    if hue == "neutral":
        return WHITE, LAB["neutral"]["T20"], LAB["neutral"]["T80"]
    if hue in LIGHT_HUES:
        return CHARCOAL, LAB["neutral"]["T60"], lab(hue, "T20")
    return WHITE, lab(hue, "T40"), lab(hue, "T100")


def draw_tool(p, key: str) -> None:
    glyph, hue = TOOLS.get(key, TOOLS["generic"])
    k = Inks(hue)
    p.background(k.top, k.bottom)
    p.begin("lift")
    glyph(p, k)
    p.end()
    p.sheen()


def draw(p, key: str) -> None:
    """key: "dt_link" (the app icon) or "tool:<name>" (a launcher tool key)."""
    if key.startswith("tool:"):
        draw_tool(p, key[5:])
    else:
        APP_ART.get(key, art_dt_link)(p)


def icon_svg(key: str) -> str:
    painter = SvgPainter()
    draw(painter, key)
    return painter.svg()


def export_svg(out_dir: str) -> List[str]:
    import os
    os.makedirs(out_dir, exist_ok=True)
    written = []
    for key in APP_ART:
        path = os.path.join(out_dir, f"{key}.svg")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(icon_svg(key))
        written.append(path)
    for key in TOOLS:
        path = os.path.join(out_dir, f"tool_{key}.svg")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(icon_svg("tool:" + key))
        written.append(path)
    return written


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "--svg":
        for path in export_svg(sys.argv[2]):
            print(path)
    else:
        print(__doc__)
