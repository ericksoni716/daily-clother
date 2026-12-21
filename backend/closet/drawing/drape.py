"""How cloth hangs, for the As worn figure: flat shapes of shade, each with a crisp edge (the owner's style is a bold
line and flat colour: no blur). The light comes from the upper left, on every piece alike.

A garment is a set of tubes round him. Each is darker down its right side, where it turns away from the light, and
where another hangs over it: the body beside each sleeve, a trouser leg inside the other. It creases where it is held
or bent: out from the underarm, inside the elbow, above a ribbed cuff or hem that gathers it, out from the crotch,
at the knee. A light cloth creases in more and finer folds, a heavy one in fewer and broader ones.

`top` and `trousers` take a shape already fitted to him and return the shapes of shade; `illustrate._draw` paints
them all in one tone under the seams (`Shape.shades`)."""

from __future__ import annotations

import math
from collections.abc import Callable, Mapping

from . import fitting
from .templates import CX, Shape

Point = tuple[float, float]

# how broad the shade and the folds are drawn, by the cloth's weight, and how many folds a crease has
BROAD = {"lightweight": 0.8, "midweight": 1.0, "heavyweight": 1.2, "super_heavy": 1.4}
FOLDS = {"lightweight": 3, "midweight": 2, "heavyweight": 1, "super_heavy": 1}
AWAY_PX, HUNG_PX = 8.0, 4.6      # the shade on the body beside the right sleeve (turned from the light), the left one
TUBE_PX = {-1: 3.8, 1: 5.4}      # the shade down the right side of a sleeve: the left sleeve's is its inner edge
LEG_PX = {-1: 6.0, 1: 7.5}       # ...and of a trouser leg


def _written(pts: list[Point]) -> str:
    return "M " + " L ".join(f"{x:.1f},{y:.1f}" for x, y in pts) + " Z"


def fold(a: Point, b: Point, bow: float, width: float) -> str:
    """One fold from `a`, where the cloth is held, to `b`, where it runs out: a sliver `width` px at its broadest,
    a third of the way along, pointed at both ends, bowed `bow` px to its left (to its right when negative)."""
    m = math.dist(a, b) or 1.0
    nx, ny = (b[1] - a[1]) / m, -(b[0] - a[0]) / m
    c = (a[0] + (b[0] - a[0]) * 0.36, a[1] + (b[1] - a[1]) * 0.36)
    p, q = ((c[0] + nx * (bow + s * width), c[1] + ny * (bow + s * width)) for s in (1.0, -1.0))
    return (f"M {a[0]:.1f},{a[1]:.1f} Q {p[0]:.1f},{p[1]:.1f} {b[0]:.1f},{b[1]:.1f} "
            f"Q {q[0]:.1f},{q[1]:.1f} {a[0]:.1f},{a[1]:.1f} Z")


def beside(edge: list[Point], inward: float, width: Callable[[float], float]) -> str:
    """The shade lying along an edge, on its side towards `inward` (-1 left, 1 right): `width(t)` px broad, `t` from
    0 at the edge's first point to 1 at its last."""
    n = len(edge) - 1
    return _written(edge + [(x + inward * width(i / n), y) for i, (x, y) in reversed(list(enumerate(edge)))])


def _swell(t: float, start: float = 0.3, end: float = 1.0) -> float:
    """From nothing at 0, full by `start`, and full on to 1 (or down to nothing again there: `end` under 1)."""
    up = min(1.0, t / start) if start else 1.0
    down = min(1.0, (1 - t) / (1 - end)) if end < 1 else 1.0
    s = min(up, down)
    return s * s * (3 - 2 * s)


def _crossings(poly: list[Point], y: float) -> list[float]:
    return sorted(x0 + (y - y0) * (x1 - x0) / (y1 - y0) for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1], strict=True)
                  if (y0 > y) != (y1 > y))


def _along(line: list[Point], n: int = 24) -> list[Point]:
    """The same line as `n + 1` points evenly spaced along it."""
    ds = [0.0]
    for a, b in zip(line, line[1:], strict=False):
        ds.append(ds[-1] + math.dist(a, b))
    out, j = [], 0
    for i in range(n + 1):
        s = ds[-1] * i / n
        while j < len(line) - 2 and ds[j + 1] < s:
            j += 1
        t = (s - ds[j]) / ((ds[j + 1] - ds[j]) or 1.0)
        out.append((line[j][0] + (line[j + 1][0] - line[j][0]) * t, line[j][1] + (line[j + 1][1] - line[j][1]) * t))
    return out


def _edges(sleeve: fitting.Sleeve, d: str) -> tuple[list[Point], list[Point]]:
    """A sleeve's outer and inner edges, each from its top (the shoulder, the underarm) down to its opening."""
    pts = fitting.points(d)

    def near(q: Point) -> int:
        return min(range(len(pts)), key=lambda i: math.dist(pts[i], q))
    out, into, pit = near(sleeve.outer), near(sleeve.inner), near(sleeve.armpit)
    return _along(pts[:out + 1]), _along(pts[into:pit + 1][::-1])


def _x_at(line: list[Point], y: float) -> float | None:
    for (x0, y0), (x1, y1) in zip(line, line[1:], strict=False):
        if min(y0, y1) <= y <= max(y0, y1) and y0 != y1:
            return x0 + (x1 - x0) * (y - y0) / (y1 - y0)
    return None


def top(shape: Shape, params: Mapping, elbow_y: float, arms: Mapping[int, list[Point]] | None = None) -> tuple[list[str], list[str]]:
    """The shade on a top's body and on its sleeves, once it is on him. `arms`: the inner edge of each of his arms,
    down from the shoulder, by side: below a short sleeve the bare arm hangs over the body as the sleeve does."""
    weight = params.get("weight") or "midweight"
    broad, count = BROAD.get(weight, 1.0), FOLDS.get(weight, 2)
    crisp = shape.tailored or params.get("fit") in ("tailored",)   # a tailored jacket is cut and pressed not to crease
    full = params.get("fit") in ("relaxed", "boxy", "oversized")
    poly = fitting.points(shape.outline)
    x0, _, x1, hem_y = shape.body_box
    body: list[str] = []
    on_sleeves: list[str] = []
    pits: dict[int, Point] = {}
    inner: dict[int, list[Point]] = {}
    for sl, (d, _) in zip(fitting.sleeves(shape), shape.sleeves, strict=False):
        out, into = _edges(sl, d)
        pits[sl.side], inner[sl.side] = sl.armpit, into
        on_sleeves += _sleeve(sl.side, out, into, broad, count, crisp, elbow_y, params)
    rib = _rib_top(shape) if params.get("hem") == "rib" else None
    end = (rib or hem_y) - 1.0
    for side in (-1, 1):
        pit = pits.get(side)
        start = pit[1] if pit else armhole_y(shape, side)
        if start is None or end - start < 20:
            continue
        edge = []
        for i in range(19):
            y = start + (end - start) * i / 18
            xs = [x for x in _crossings(poly, y) if side * (x - CX) > 12]
            own = min(xs, key=lambda x: abs(x - CX)) if xs else (x1 if side > 0 else x0)
            hung = _x_at(inner[side], y) if side in inner else None
            if hung is None and arms:
                hung = _x_at(arms[side], y)
            edge.append((own if hung is None else hung if side * (hung - own) < 0 else own, y))
        w = (AWAY_PX if side > 0 else HUNG_PX) * broad
        body.append(beside(edge, -side, lambda t, w=w: w * _swell(t, 0.35)))
        if pit and not crisp:   # drawn in under the arm: folds fan out from there over the chest and down the side
            fan = ((34, 0.55, 4.6), (46, 1.12, 4.2), (22, 0.05, 3.0)) if side > 0 else ((28, 0.7, 4.0), (40, 1.22, 3.4), (18, 0.2, 2.6))
            for length, angle, thick in fan[:count + (1 if full and count < 3 else 0)]:
                k = 1.25 if full else 1.0
                b = (pit[0] - side * length * k * math.cos(angle), pit[1] + 2 + length * k * math.sin(angle))
                body.append(fold((pit[0] - side, pit[1] + 1), b, side * 3.0, thick * broad))
    if rib is not None and not crisp:
        body += _gathered(poly, rib, broad, count)
    return body, on_sleeves


def _sleeve(side: int, out: list[Point], into: list[Point], broad: float, count: int, crisp: bool, elbow_y: float,
            params: Mapping) -> list[str]:
    """One sleeve's: down its right side, inside the elbow, and above a ribbed cuff that holds it."""
    n = len(out) - 1
    edge = out if side > 0 else into
    w = TUBE_PX[side] * broad
    got = [beside(edge, -1, lambda t: w * _swell(t, 0.45 if side > 0 else 0.3))]

    def at(u: float, v: float) -> Point:   # `u` down the sleeve, `v` across it from its outer edge
        i = min(n, max(0, round(u * n)))
        return out[i][0] + (into[i][0] - out[i][0]) * v, out[i][1] + (into[i][1] - out[i][1]) * v
    if out[-1][1] > elbow_y + 30:   # it goes past the elbow: the cloth is pressed together inside the bend
        u = next(i for i, (_, y) in enumerate(into) if y >= elbow_y) / n if into[-1][1] > elbow_y else 0.5
        a = at(u, 0.98)
        got.append(fold(a, at(u - 0.1, 0.3), side * -2.4, 4.4 * broad))
        if not crisp:
            got.append(fold(at(u + 0.05, 0.98), at(u + 0.1, 0.22), side * 2.4, 3.8 * broad))
        if count > 2:
            got.append(fold(at(u - 0.12, 0.98), at(u - 0.22, 0.45), side * -1.5, 2.6 * broad))
        if not crisp and params.get("cuffs") != "rolled":   # and it settles in a fold or two above the cuff
            low = 0.8 if params.get("cuffs") == "rib" else 0.84
            got.append(fold(at(low, 0.02), at(low + 0.05, 0.76), side * -2.4, 3.8 * broad))
            if count > 1:
                got.append(fold(at(low - 0.07, 0.98), at(low - 0.045, 0.35), side * 2.0, 2.8 * broad))
    return got


def _rib_top(shape: Shape) -> float | None:
    """The height of the seam of a ribbed hem, in the middle; None where none is drawn."""
    for part in shape.parts:
        if part.role == "band":
            pts = fitting.points(part.d)
            xs = [x for x, _ in pts]
            if pts and min(xs) < CX - 20 and max(xs) > CX + 20 and max(y for _, y in pts) > shape.body_box[3] - 30:
                return _crossing_down(pts, CX)
    return None


def _crossing_down(poly: list[Point], x: float) -> float | None:
    ys = [y0 + (x - x0) * (y1 - y0) / (x1 - x0) for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1], strict=True)
          if (x0 > x) != (x1 > x)]
    return min(ys, default=None)


def _gathered(poly: list[Point], rib: float, broad: float, count: int) -> list[str]:
    """The cloth above a ribbed hem, drawn in by it: it hangs over the rib a little, and pleats run up out of it."""
    xs = [x for x in _crossings(poly, rib - 6) if abs(x - CX) > 12]
    left, right = max((x for x in xs if x < CX), default=None), min((x for x in xs if x > CX), default=None)
    if left is None or right is None:
        return []
    wide = right - left
    line = [(left + wide * i / 16, rib) for i in range(17)]
    lip = line + [(x, y - 3.0 * broad * _swell((x - left) / wide, 0.6)) for x, y in reversed(line)]
    got = [_written(lip)]
    for share, high, lean in ((0.86, 19, 3), (0.17, 15, -2), (0.68, 12, 1), (0.38, 10, -1))[:count + 1]:
        x = left + wide * share
        got.append(fold((x, rib), (x + lean, rib - high * broad), 0.8, 3.0 * broad))
    return got


def armhole_y(shape: Shape, side: int) -> float | None:
    """The bottom of a sleeveless top's armhole: where its side starts to fall straight."""
    poly, hem_y = fitting.points(shape.outline), shape.body_box[3]
    pts = [(x, y) for x, y in poly if side * (x - CX) > 12 and y < hem_y - 20]
    wide = max((side * (x - CX) for x, _ in pts), default=None)
    if wide is None:
        return None
    return min((y for x, y in pts if side * (x - CX) > wide - 3 and y > min(v for _, v in poly) + 60), default=None)


def trousers(shape: Shape, params: Mapping, knee_y: float) -> list[str]:
    """The shade on a pair of trousers, once they are on him."""
    weight = params.get("weight") or "midweight"
    broad, count = BROAD.get(weight, 1.0), FOLDS.get(weight, 2)
    poly = fitting.points(shape.outline)
    a = shape.anchors
    if "crotch" not in a or "leg_l" not in a:
        return []
    (cx, cy), hem_y = a["crotch"], max(a["leg_l"][1], a["leg_r"][1])
    top_y = shape.body_box[1]
    slim = params.get("leg") in ("skinny", "slim", "tapered")
    got: list[str] = []

    def leg(side: int, y: float) -> tuple[float, float] | None:
        xs = [x for x in _crossings(poly, y) if side * (x - cx) >= -0.5]
        return (min(xs), max(xs)) if len(xs) >= 2 else None
    # each leg is darker down its right side: the right one from the hip, the left one from the crotch
    for side, start in ((1, top_y + (cy - top_y) * 0.35), (-1, cy + 6.0)):
        edge = []
        for i in range(23):
            y = start + (hem_y - 3.0 - start) * i / 22
            xs = _crossings(poly, y)
            if y <= cy + 1 or side > 0:
                x = max(xs, default=None)
            else:
                both = leg(-1, y)
                x = both[1] if both else None
            if x is not None:
                edge.append((x, y))
        if len(edge) > 4:
            got.append(beside(edge, -1, lambda t, w=LEG_PX[side] * broad: w * _swell(t, 0.3)))
    # drawn out from the crotch when he stands, over the tops of the thighs
    for side, fan in ((1, ((38, -0.36, 4.6), (30, 0.62, 3.8), (20, 0.08, 2.6))), (-1, ((32, -0.44, 4.0), (26, 0.72, 3.4), (18, 0.16, 2.4)))):
        for length, angle, thick in fan[:max(1, count)]:
            b = (cx + side * length * math.cos(angle), cy - 3 + length * math.sin(angle))
            got.append(fold((cx + side, cy - 2), b, side * 2.6, thick * broad))
    short = hem_y < knee_y + 25
    if short:
        return got
    for side in (-1, 1):
        at = leg(side, knee_y + 6)
        if at is None:
            continue
        lo, hi = at
        inside = hi if side < 0 else lo
        wide = hi - lo
        got.append(fold((inside, knee_y + 4), (inside + side * wide * 0.66, knee_y - 7), side * 3.2, 4.6 * broad))
        if count > 1 and slim:
            got.append(fold((inside, knee_y + 15), (inside + side * wide * 0.5, knee_y + 21), side * -2.4, 3.4 * broad))
    return got


def flat(shape: Shape, params: Mapping) -> list[str]:
    """The shade on a garment's own drawing, laid out flat: much less than on him, since little of it hangs. A soft
    round down the right side of the body and under each sleeve (down the right of each leg), and a fold or two
    where the sleeves meet the body (at the crotch). A light cloth's folds are lines of the template's own."""
    weight = params.get("weight") or "midweight"
    broad = BROAD.get(weight, 1.0)
    poly = fitting.points(shape.outline)
    if "crotch" in shape.anchors:
        return _flat_legs(shape, poly, broad, weight)
    x0, _, x1, hem_y = shape.body_box
    got: list[str] = []
    start, inner = None, None
    for sl, (d, _) in zip(fitting.sleeves(shape), shape.sleeves, strict=False):
        _, into = _edges(sl, d)
        long = math.dist(sl.shoulder, sl.outer) > 100
        # the under side of a sleeve lying at an angle: its inner edge, towards its middle
        mid = [((a[0] + sl.side * 1.0), a[1]) for a in into]
        w = (5.0 if long else 4.0) * broad
        got.append(beside(mid, sl.side, lambda t, w=w: w * _swell(t, 0.2, 0.985)))
        if sl.side > 0:
            start, inner = sl.armpit[1], into
        if not shape.tailored and weight != "lightweight":
            s = sl.side
            for length, angle, thick in ((30, 0.85, 3.6), (20, 0.35, 2.8)) if s > 0 else ((25, 0.95, 3.2),):
                b = (sl.armpit[0] - s * length * math.cos(angle), sl.armpit[1] + 2 + length * math.sin(angle))
                got.append(fold((sl.armpit[0] - s, sl.armpit[1] + 1), b, s * 2.4, thick * broad))
    if start is None:
        start = armhole_y(shape, 1)
    if start is None or hem_y - start < 20:
        return got
    edge = []
    for i in range(17):
        y = start + (hem_y - 1.0 - start) * i / 16
        xs = [x for x in _crossings(poly, y) if x - CX > 12]
        hung = _x_at(inner, y) if inner else None
        x = min(xs, key=lambda v: abs(v - CX)) if xs else x1
        edge.append((x if hung is None else min(x, hung), y))
    return [beside(edge, -1, lambda t: 7.0 * broad * _swell(t, 0.4))] + got


def _flat_legs(shape: Shape, poly: list[Point], broad: float, weight: str) -> list[str]:
    cx, cy = shape.anchors["crotch"]
    top_y, hem_y = shape.body_box[1], max(y for _, y in poly)
    got = []
    for side, start in ((1, top_y + (cy - top_y) * 0.4), (-1, cy + 8.0)):
        edge = []
        for i in range(21):
            y = start + (hem_y - 4.0 - start) * i / 20
            xs = [x for x in _crossings(poly, y) if side > 0 or x <= cx + 0.5]
            if xs:
                edge.append((max(xs), y))
        if len(edge) > 4:
            got.append(beside(edge, -1, lambda t, s=side: (7.0 if s > 0 else 5.5) * broad * _swell(t, 0.3)))
    if weight != "super_heavy":
        for side, fan in ((1, ((34, -0.4, 3.8), (24, 0.5, 3.0))), (-1, ((29, -0.5, 3.4),))):
            for length, angle, thick in fan:
                b = (cx + side * length * math.cos(angle), cy - 3 + length * math.sin(angle))
                got.append(fold((cx + side, cy - 2), b, side * 2.4, thick * broad))
    return got
