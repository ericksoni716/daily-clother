"""Fitting a garment's drawing onto the wearer, for the outfit figure only.

The item drawings are fashion flats: a garment laid out with its sleeves hanging beside it, drawn wider and longer
than it looks worn. The figure draws a person and fits each garment to them, without changing the garment's own
drawing: the template's Shape is built as usual and every point of it is moved by a smooth map (`warp`) before it
is drawn. A top's body is scaled about the middle of the figure; each sleeve is put round the wearer's arm
(`sleeve_map`), so its shoulder point lands on his shoulder, its cuff on the arm and it bends at the elbow as the
arm does; near the armhole the two are blended, so the drawing stays in one piece. Shapes only use absolute M, L, Q, C and Z commands with "x,y" pairs, so a path
is warped point by point (curve control points with their curve).
"""
from __future__ import annotations

import math
import re
from collections.abc import Callable
from dataclasses import dataclass, replace

from .templates import CX, Part, Shape

Point = tuple[float, float]
PAIR = re.compile(r"(-?\d+(?:\.\d+)?),(-?\d+(?:\.\d+)?)")
COMMAND = re.compile(r"([MLQCZ])([^MLQCZ]*)")


def _f(v: float) -> str:
    return f"{v:.1f}".rstrip("0").rstrip(".")


def warp_path(d: str, fn: Callable[[Point], Point]) -> str:
    """The path with every point moved by `fn`."""
    def move(m):
        x, y = fn((float(m[1]), float(m[2])))
        return f"{_f(x)},{_f(y)}"
    return PAIR.sub(move, d)


def split_lines(d: str, step: float) -> str:
    """The path with every straight segment (a closing one too) longer than `step` cut into pieces of at most that,
    so a warp that bends can bend it. The points put in are written before the segment's own end in the same L
    command ("L a b c end"), so the last point of every L is still one of the path's own corners."""
    out: list[str] = []
    cur: Point = (0.0, 0.0)
    start: Point = cur

    def between(q: Point) -> list[str]:
        n = max(1, math.ceil(math.dist(cur, q) / step))
        return [f"{_f(cur[0] + (q[0] - cur[0]) * i / n)},{_f(cur[1] + (q[1] - cur[1]) * i / n)}" for i in range(1, n)]
    for cmd, args in re.findall(r"([MLQCZ])([^MLQCZ]*)", d):
        pts = [(float(a), float(b)) for a, b in PAIR.findall(args)]
        if cmd == "L":
            for q in pts:
                out.append("L " + " ".join(between(q) + [f"{_f(q[0])},{_f(q[1])}"]))
                cur = q
            continue
        if cmd == "Z":
            if math.dist(cur, start) > step:
                out.append("L " + " ".join(between(start)))
            out.append("Z")
            cur = start
            continue
        out.append(f"{cmd} {args.strip()}")
        if pts:
            cur = pts[-1]
            if cmd == "M":
                start = pts[0]
    return " ".join(out)


def points(d: str, steps: int = 8) -> list[Point]:
    """The points along a path (curves sampled), as one run; good enough for distances and extents."""
    out: list[Point] = []
    cur: Point = (0.0, 0.0)
    for cmd, args in re.findall(r"([MLQCZ])([^MLQCZ]*)", d):
        pts = [(float(a), float(b)) for a, b in PAIR.findall(args)]
        if cmd in "ML":
            out += pts
        elif cmd == "Q":
            for i in range(0, len(pts) - 1, 2):
                p1, p2 = pts[i], pts[i + 1]
                out += [((1 - t) ** 2 * cur[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
                         (1 - t) ** 2 * cur[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1])
                        for t in (j / steps for j in range(1, steps + 1))]
                cur = p2
            continue
        elif cmd == "C":
            for i in range(0, len(pts) - 2, 3):
                p1, p2, p3 = pts[i:i + 3]
                out += [tuple((1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b + 3 * (1 - t) * t * t * c + t ** 3 * e
                              for a, b, c, e in zip(cur, p1, p2, p3, strict=True))
                        for t in (j / steps for j in range(1, steps + 1))]
                cur = p3
            continue
        if pts:
            cur = pts[-1]
    return out


def _seg_dist(p: Point, a: Point, b: Point) -> float:
    dx, dy = b[0] - a[0], b[1] - a[1]
    m = dx * dx + dy * dy
    t = 0.0 if m == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / m))
    return math.hypot(p[0] - a[0] - dx * t, p[1] - a[1] - dy * t)


def inside(p: Point, poly: list[Point]) -> bool:
    x, y = p
    hit = False
    for i in range(len(poly)):
        (x0, y0), (x1, y1) = poly[i - 1], poly[i]
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
            hit = not hit
    return hit


def signed_distance(p: Point, poly: list[Point]) -> float:
    """How far `p` is inside the polygon (negative: outside)."""
    d = min(_seg_dist(p, poly[i - 1], poly[i]) for i in range(len(poly)))
    return d if inside(p, poly) else -d


@dataclass
class Sleeve:
    """One sleeve of a top's Shape: its polygon, which side it is on (-1 the viewer's left, 1 the right), and its
    four corners: the shoulder point it hangs from, the outer and the inner corner of its opening, and the
    underarm. Every sleeve path is drawn the same way: M shoulder Q . . L outer L inner L underarm C . . shoulder Z."""
    poly: list[Point]
    side: int
    shoulder: Point
    outer: Point
    inner: Point
    armpit: Point

    @property
    def cuff(self) -> Point:
        return ((self.outer[0] + self.inner[0]) / 2, (self.outer[1] + self.inner[1]) / 2)

    @property
    def half(self) -> float:
        return math.dist(self.outer, self.inner) / 2

    def at(self, u: float, v: float) -> Point:
        """A point of the sleeve: `u` from its armhole (0) to its opening (1), `v` from its outer (0) to its inner
        edge (1)."""
        return _bilinear((self.shoulder, self.outer, self.inner, self.armpit), u, v)


CUFF_NEAR_PX = 8.0   # corners this near the end of a sleeve are its opening's (a mitred cuff's cut corner among them)


def sleeves(shape: Shape) -> list[Sleeve]:
    """The sleeves of a top's Shape, flat or fitted. A sleeve's path is its shoulder's round, its edges (to the outer
    corner of its opening, across it, and up to the underarm; a fitted sleeve's may be cut into pieces or drawn as
    curves, `split_lines` and `smooth`, one command to an edge), and its armhole. A puffer's edges swell between
    its channels and a mitred cuff's corner is cut, so theirs are more than three: the opening's corners are then
    the first and the last of those at its end."""
    out = []
    for d, deg in shape.sleeves:
        cmds = [(cmd, [(float(a), float(b)) for a, b in PAIR.findall(args)]) for cmd, args in COMMAND.findall(d)]
        edges = [pts[-1] for cmd, pts in cmds[2:] if cmd in "LC" and pts][:-1]   # the last curve is the armhole
        if sum(len(pts) for _, pts in cmds) < 6 or len(edges) < 3:
            continue
        outer, inner = edges[0], edges[1]
        if len(edges) > 3:
            down = (-math.sin(math.radians(deg)), math.cos(math.radians(deg)))
            along = [x * down[0] + y * down[1] for x, y in edges[:-1]]
            at_end = [q for q, a in zip(edges, along, strict=False) if a > max(along) - CUFF_NEAR_PX]
            if len(at_end) > 1:
                outer, inner = at_end[0], at_end[-1]
        poly = points(d)
        side = 1 if sum(x for x, _ in poly) / len(poly) > CX else -1
        out.append(Sleeve(poly, side, cmds[0][1][0], outer, inner, edges[-1]))
    return out


def _bilinear(q, u: float, v: float) -> Point:
    s, o, i, a = q
    return ((1 - u) * (1 - v) * s[0] + u * (1 - v) * o[0] + u * v * i[0] + (1 - u) * v * a[0],
            (1 - u) * (1 - v) * s[1] + u * (1 - v) * o[1] + u * v * i[1] + (1 - u) * v * a[1])


def _unbilinear(q, p: Point) -> tuple[float, float]:
    """(u, v) of `p` in the quad `q` (Newton's method; points outside it are carried on past its edges)."""
    s, o, i, a = q
    u = v = 0.5
    for _ in range(12):
        x, y = _bilinear(q, u, v)
        ex, ey = x - p[0], y - p[1]
        du = ((1 - v) * (o[0] - s[0]) + v * (i[0] - a[0]), (1 - v) * (o[1] - s[1]) + v * (i[1] - a[1]))
        dv = ((1 - u) * (a[0] - s[0]) + u * (i[0] - o[0]), (1 - u) * (a[1] - s[1]) + u * (i[1] - o[1]))
        det = du[0] * dv[1] - du[1] * dv[0]
        if abs(det) < 1e-9:
            break
        u -= (ex * dv[1] - ey * dv[0]) / det
        v -= (du[0] * ey - du[1] * ex) / det
        if abs(ex) + abs(ey) < 1e-3:
            break
    return u, v


def sleeve_map(src: Sleeve, to: Callable[[float, float], Point]) -> Callable[[Point], Point]:
    """The map taking the sleeve's cloth to `to(u, v)`: `u` from its armhole (0) to its opening (1), `v` from its
    outer (0) to its inner edge (1), so a sleeve can be bent as the arm is."""
    q = (src.shoulder, src.outer, src.inner, src.armpit)

    def fn(p: Point) -> Point:
        return to(*_unbilinear(q, p))
    return fn


def blend(body: Callable[[Point], Point], parts: list[tuple[list[Point], Callable[[Point], Point]]],
          width: float) -> Callable[[Point], Point]:
    """One smooth map: `body` everywhere but in the polygons of `parts` (their edges included), each of which has its
    own map; outside a polygon the two are blended over `width`."""
    def fn(p: Point) -> Point:
        q = body(p)
        for poly, own in parts:
            w = max(0.0, min(1.0, 1.0 + signed_distance(p, poly) / width))
            if w > 0:
                w = w * w * (3 - 2 * w)
                r = own(p)
                q = (q[0] + (r[0] - q[0]) * w, q[1] + (r[1] - q[1]) * w)
        return q
    return fn


def warp(shape: Shape, fn: Callable[[Point], Point], deg: Callable[[float], float] | None = None,
         radius: float = 1.0, box: Callable[[Point], Point] | None = None, split: float | None = None) -> Shape:
    """The shape with every point moved by `fn`. `deg` turns the sleeves' cloth to their new angle; dots and snaps
    keep their place on the cloth and are scaled by `radius`; the body's box is moved by `box` (default `fn`), as
    wide as its lower edge. With `split`, straight segments are cut into pieces at most that long first, so they
    bend with the map."""
    def path(d: str) -> str:
        return warp_path(split_lines(d, split) if split else d, fn)

    def part(p: Part) -> Part:
        return replace(p, d=path(p.d))

    outline = path(shape.outline)
    pts = points(outline) + [q for p in shape.parts for q in points(path(p.d))]
    xs, ys = [x for x, _ in pts], [y for _, y in pts]
    bx0, by0, bx1, by1 = shape.body_box
    (_, y0), (x0, _), (x1, y1) = (box or fn)((bx0, by0)), (box or fn)((bx0, by1)), (box or fn)((bx1, by1))
    fronts = None
    if shape.fronts:
        fronts = ([fn(q) for q in shape.fronts[0]], shape.fronts[1])
    return replace(
        shape, outline=outline, parts=[part(p) for p in shape.parts], lines=[path(d) for d in shape.lines],
        dots=[(*fn((x, y)), r * radius) for x, y, r in shape.dots],
        body_box=(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)),
        bbox=(min(xs), min(ys), max(xs), max(ys)),
        anchors={k: fn(v) for k, v in shape.anchors.items()},
        behind=[part(p) for p in shape.behind],
        sleeves=[(path(d), deg(a) if deg else a) for d, a in shape.sleeves],
        seams=[path(d) for d in shape.seams], folds=[path(d) for d in shape.folds],
        snaps=[(*fn((x, y)), r * radius) for x, y, r in shape.snaps],
        blocks=[path(d) for d in shape.blocks], fronts=fronts)


# ------------------------------------------------------------------ curves

CORNER_DEG = 24.0     # a run of straight pieces turning more than this at a point has a corner there; less is a curve
THIN_PX = 0.2         # points of a run nearer than this to the line without them are left out of its curve


def _thin(pts: list[Point], near: float = THIN_PX) -> list[Point]:
    """The run without the points that say nothing (nearer than `near` to the line drawn without them)."""
    if len(pts) < 3:
        return pts
    i = max(range(1, len(pts) - 1), key=lambda i: _seg_dist(pts[i], pts[0], pts[-1]))
    if _seg_dist(pts[i], pts[0], pts[-1]) <= near:
        return [pts[0], pts[-1]]
    return _thin(pts[:i + 1], near)[:-1] + _thin(pts[i:], near)


def _toward(a: Point, b: Point) -> Point:
    d = math.dist(a, b) or 1.0
    return ((b[0] - a[0]) / d, (b[1] - a[1]) / d)


def _through(pts: list[Point], first: Point | None = None, last: Point | None = None) -> list[Point]:
    """The control points of one smooth curve through a run's points (C's "c1 c2 p" for each stretch), setting off
    along `first` and arriving along `last` when they are given."""
    n = len(pts)
    along = [_toward(pts[max(0, i - 1)], pts[min(n - 1, i + 1)]) for i in range(n)]
    if n > 2:   # at its ends, the way the curve through the next point goes there
        for i, j in ((0, 1), (n - 1, n - 2)):
            c = _toward(pts[min(i, j)], pts[max(i, j)])
            t = along[j]
            k = 2 * (c[0] * t[0] + c[1] * t[1])
            along[i] = (k * c[0] - t[0], k * c[1] - t[1])
    along[0], along[-1] = first or along[0], last or along[-1]
    out = []
    for a, b, ta, tb in zip(pts, pts[1:], along, along[1:], strict=False):
        h = math.dist(a, b) / 3
        out += [(a[0] + ta[0] * h, a[1] + ta[1] * h), (b[0] - tb[0] * h, b[1] - tb[1] * h), b]
    return out


def _runs(pts: list[Point]) -> list[list[Point]]:
    """A run cut at its corners (CORNER_DEG)."""
    out, start = [], 0
    for i in range(1, len(pts) - 1):
        a, b = _toward(pts[i - 1], pts[i]), _toward(pts[i], pts[i + 1])
        if a[0] * b[0] + a[1] * b[1] < math.cos(math.radians(CORNER_DEG)):
            out.append(pts[start:i + 1])
            start = i
    return out + [pts[start:]]


def _written(pts: list[Point]) -> str:
    return " ".join(f"{_f(x)},{_f(y)}" for x, y in pts)


def _drawn(run: list[Point]) -> str:
    """One command through a run of points: straight, or a curve that keeps the run's corners."""
    pieces = [_thin(piece) for piece in _runs(run)]
    if all(len(piece) == 2 for piece in pieces):
        return "L " + _written([piece[1] for piece in pieces])
    return "C " + _written([q for piece in pieces for q in _through(piece)])


def smooth(d: str, edges: bool = False, above: float = math.inf) -> str:
    """The path with its runs of straight pieces drawn as curves through the same points, their corners kept: what a
    warp bends is cut into short straight pieces first (`split_lines`), and close up those showed as facets.
    Consecutive L commands are one run; with `edges` each stays a command of its own (a sleeve's edges are told
    apart by them, `sleeves`). Only what is `above` a height is drawn anew: a hem stays as it was put on the shoe."""
    out: list[str] = []
    run: list[Point] = []

    def flush():
        nonlocal run
        n = 0
        while n < len(run) - 1:
            low = max(run[n][1], run[n + 1][1]) > above
            m = n + 1
            while m < len(run) - 1 and (max(run[m][1], run[m + 1][1]) > above) == low:
                m += 1
            out.append("L " + _written(run[n + 1:m + 1]) if low else _drawn(run[n:m + 1]))
            n = m
        run = run[-1:]

    start: Point = (0.0, 0.0)
    for cmd, args in COMMAND.findall(d):
        pts = [(float(a), float(b)) for a, b in PAIR.findall(args)]
        if cmd == "L":
            run += [q for q in pts if not run or math.dist(q, run[-1]) > 0.05]
            if edges:
                flush()
            continue
        flush()
        if cmd == "Z":
            run = [start]
        elif pts:
            run = [pts[-1]]
            if cmd == "M":
                start = pts[0]
        out.append(f"{cmd} {args.strip()}".strip())
    flush()
    return " ".join(out)


# ------------------------------------------------------------------ the shoulder

def _cubic(a: Point, b: Point, c: Point, d: Point, t: float) -> Point:
    u = 1 - t
    return tuple(u ** 3 * p + 3 * u * u * t * q + 3 * u * t * t * r + t ** 3 * s for p, q, r, s in zip(a, b, c, d, strict=True))


def _fitted(pts: list[Point], t0: Point, t1: Point) -> tuple[Point, Point]:
    """The two control points of the one curve nearest `pts` that sets off from the first along `t0` and arrives at
    the last along `t1` (least squares over how far each control point is along its line, twice re-measured)."""
    a, d = pts[0], pts[-1]
    lengths = [0.0]
    for p, q in zip(pts, pts[1:], strict=False):
        lengths.append(lengths[-1] + math.dist(p, q))
    ts = [v / lengths[-1] for v in lengths]
    whole = lengths[-1]
    h0 = h1 = whole / 3
    for _ in range(3):
        c00 = c01 = c11 = x0 = x1 = 0.0
        for p, t in zip(pts, ts, strict=True):
            u = 1 - t
            b1, b2 = 3 * u * u * t, 3 * u * t * t
            base = [(u ** 3 + b1) * i + (b2 + t ** 3) * j for i, j in zip(a, d, strict=True)]
            r = (p[0] - base[0], p[1] - base[1])
            v0, v1 = (t0[0] * b1, t0[1] * b1), (-t1[0] * b2, -t1[1] * b2)
            c00 += v0[0] ** 2 + v0[1] ** 2
            c01 += v0[0] * v1[0] + v0[1] * v1[1]
            c11 += v1[0] ** 2 + v1[1] ** 2
            x0 += v0[0] * r[0] + v0[1] * r[1]
            x1 += v1[0] * r[0] + v1[1] * r[1]
        det = c00 * c11 - c01 * c01
        if abs(det) < 1e-9:
            break
        h0, h1 = (x0 * c11 - x1 * c01) / det, (c00 * x1 - c01 * x0) / det
        h0, h1 = (min(max(h, 0.15 * whole), 0.8 * whole) for h in (h0, h1))
        b, c = (a[0] + t0[0] * h0, a[1] + t0[1] * h0), (d[0] - t1[0] * h1, d[1] - t1[1] * h1)
        curve = [_cubic(a, b, c, d, i / 60) for i in range(61)]
        ts = [min(range(61), key=lambda i: math.dist(curve[i], p)) / 60 for p in pts]
    return (a[0] + t0[0] * h0, a[1] + t0[1] * h0), (d[0] - t1[0] * h1, d[1] - t1[1] * h1)


STEP_PX = 60.0   # how far down a sleeve's outer edge, from its shoulder seam, a step in it is filled out


def _filled(run: list[Point], side: int) -> dict[Point, Point]:
    """The points of a sleeve's outer edge (going down it) that lie inside the line round its outermost ones, each
    with its place on that line: the edge filled out, never drawn in, so the sleeve keeps all its room."""
    hull: list[Point] = []
    for q in run:
        while len(hull) > 1 and side * ((hull[-1][0] - hull[-2][0]) * (q[1] - hull[-2][1])
                                        - (q[0] - hull[-2][0]) * (hull[-1][1] - hull[-2][1])) <= 0:
            hull.pop()
        hull.append(q)
    out = {}
    for a, b in zip(hull, hull[1:], strict=False):
        for q in run:
            if a[1] < q[1] < b[1]:
                x = a[0] + (b[0] - a[0]) * (q[1] - a[1]) / (b[1] - a[1])
                if side * (x - q[0]) > 0.05:
                    out[q] = (round(x, 1), q[1])
    return out


def round_shoulders(shape: Shape) -> Shape:
    """A fitted top with each shoulder drawn as one curve, from the neck over the shoulder point and round onto the
    sleeve. On the flat drawing the shoulder line and the round of the sleeve's head are two pieces; fitted round
    the arm by two maps, they met at an angle and the outline showed a notch at each shoulder. The curve is the
    one nearest the two pieces, cut where it passes the shoulder point, so the sleeve's own path still starts
    there (and its armhole ends there)."""
    outline, sleeves_ = shape.outline, []
    for d, deg in shape.sleeves:
        sleeves_.append((d, deg))
        cmds = [(cmd, [(float(a), float(b)) for a, b in PAIR.findall(args)]) for cmd, args in COMMAND.findall(d)]
        if len(cmds) < 6 or [c for c, _ in cmds[:3]] != ["M", "Q", "L"] or cmds[-1][0] != "Z" or cmds[-2][0] != "C":
            continue
        (s,), (k, p1) = cmds[0][1], cmds[1][1]
        texts = [m.group(0).strip() for m in COMMAND.finditer(outline)]
        parsed = [(t[0], [(float(a), float(b)) for a, b in PAIR.findall(t)]) for t in texts]
        out_way = next((i for i, (c, pts) in enumerate(parsed) if c == "Q" and pts == [k, p1] and i > 1), None)
        in_way = next((i for i, (c, pts) in enumerate(parsed) if c == "Q" and pts == [k, s] and i > 0), None)
        if out_way is not None and parsed[out_way - 1][0] == "L" and parsed[out_way - 1][1][-1] == s:
            i = out_way
            neck = parsed[i - 2][1][-1]
            line = [neck] + parsed[i - 1][1]
        elif in_way is not None and in_way + 1 < len(parsed) and parsed[in_way + 1][0] == "L":
            i = in_way
            line = ([s] + parsed[i + 1][1])[::-1]
            neck = line[0]
        else:
            continue
        # a dropped shoulder's seam stood out in a step where its sleeve hangs from it: filled out to one line down the arm
        now = _filled([s, p1] + [q for q in cmds[2][1] if q[1] < s[1] + STEP_PX], 1 if p1[0] > CX else -1)
        p2, on = now.get(p1, p1), [now.get(q, q) for q in cmds[2][1]]
        head = points(f"M {_written([s])} Q {_written([k, p2])}")[1:]
        run = [q for n, q in enumerate(line + head) if n == 0 or q != (line + head)[n - 1]]
        part = line[:max(2, 1 + len(line) // 2)]
        t0, t1 = _toward(neck, part[-1]), _toward(p2, on[min(1, len(on) - 1)])
        b, c = _fitted(run, t0, t1)
        at = min(range(20, 96), key=lambda n: math.dist(_cubic(neck, b, c, p2, n / 100), s)) / 100
        ab, bc, cd = ((p[0] + (q[0] - p[0]) * at, p[1] + (q[1] - p[1]) * at) for p, q in ((neck, b), (b, c), (c, p2)))
        abc, bcd = ((p[0] + (q[0] - p[0]) * at, p[1] + (q[1] - p[1]) * at) for p, q in ((ab, bc), (bc, cd)))
        s2 = (abc[0] + (bcd[0] - abc[0]) * at, abc[1] + (bcd[1] - abc[1]) * at)
        abc, bcd = ((q[0] + s[0] - s2[0], q[1] + s[1] - s2[1]) for q in (abc, bcd))   # through the shoulder point itself
        s2 = s
        if i == out_way:
            texts[i - 1:i + 1] = [f"C {_written([ab, abc, s2])}", f"C {_written([bcd, cd, p2])}"]
        else:
            texts[i:i + 2] = [f"C {_written([cd, bcd, s2])}", f"C {_written([abc, ab, neck])}"]
        whole = [m.group(0).strip() for m in COMMAND.finditer(d)]
        arm = cmds[-2][1]
        whole[0], whole[1], whole[-2] = f"M {_written([s2])}", f"C {_written([bcd, cd, p2])}", f"C {_written(arm[:2] + [s2])}"

        def swapped(text: str, now: dict[Point, Point] = now) -> str:
            pts = [(float(a), float(b)) for a, b in PAIR.findall(text)]
            return f"L {_written([now.get(q, q) for q in pts])}" if text[0] == "L" and any(q in now for q in pts) else text
        outline = " ".join(swapped(t) for t in texts)
        sleeves_[-1] = (" ".join(swapped(t) for t in whole), deg)
    return replace(shape, outline=outline, sleeves=sleeves_)


def eased(d: str) -> str:
    """A line on the cloth (a seam, a stitch) with each of its straight pieces, cut up and bent by the warp, drawn as
    the one curve nearest it: where two maps meet, a yoke's seam came out with a kink in it."""
    out: list[str] = []
    cur: Point | None = None
    for cmd, args in COMMAND.findall(d):
        pts = [(float(a), float(b)) for a, b in PAIR.findall(args)]
        if cmd == "L" and cur is not None and len(pts) > 2:
            run = [cur] + pts
            if len(_thin(run, 0.4)) > 2:
                near = max(1, len(run) // 3)
                b, c = _fitted(run, _toward(run[0], run[near]), _toward(run[-1 - near], run[-1]))
                out.append(f"C {_written([b, c, run[-1]])}")
            else:
                out.append(f"L {_written([run[-1]])}")
        else:
            out.append(f"{cmd} {args.strip()}".strip())
        cur = pts[-1] if pts else cur
    return " ".join(out)


def open_neck(outline: str) -> str | None:
    """The outline without the back of its neckline, when that is its last stretch: "... L left neck point
    Q . . right neck point Z" (a collar's back is straight up from there instead). None when it has none."""
    m = re.fullmatch(r"M (\S+) (.*) Q \S+ (\S+) Z", outline.strip())
    return f"M {m[1]} {m[2]}" if m and m[1] == m[3] else None


def inner_edge(d: str, deg: float) -> str | None:
    """A fitted sleeve's inner edge, from its opening up to the underarm, as a path of its own."""
    found = sleeves(Shape(outline=d, sleeves=[(d, deg)]))
    if not found:
        return None
    out: list[str] = []
    for cmd, args in COMMAND.findall(d):
        pts = [(float(a), float(b)) for a, b in PAIR.findall(args)]
        if out:
            out.append(f"{cmd} {args.strip()}")
            if pts[-1] == found[0].armpit:
                return " ".join(out)
        elif pts and pts[-1] == found[0].inner:
            out.append(f"M {_written(pts[-1:])}")
    return None


def meet_inseams(outline: str, cx: float, near: float) -> str:
    """A pair of trousers whose legs hang closer than `near` px apart, drawn hanging against each other: their
    inseams come together there, so one line is drawn between them and not two side by side, and part again over the
    next `near` px of gap. Only the inseams move: the run of straight pieces either side of the crotch."""
    cmds = [(cmd, [(float(a), float(b)) for a, b in PAIR.findall(args)]) for cmd, args in COMMAND.findall(outline)]
    ends = [pts[-1] if pts else None for _, pts in cmds]
    inside = [i for i, q in enumerate(ends) if q and abs(q[0] - cx) < 2 * near]
    if len(inside) < 3:
        return outline
    crotch = min(inside, key=lambda i: ends[i][1])

    def moved(q: Point) -> Point:
        gap = 2 * abs(q[0] - cx)
        if gap >= 2 * near:
            return q
        t = max(0.0, gap / near - 1)
        return (cx + math.copysign(near * t * t * (2 - t) + 0.2, q[0] - cx), q[1])
    first = last = crotch
    while first - 1 in inside:
        first -= 1
    while last + 1 in inside:
        last += 1
    return " ".join(f"{cmd} {_written([moved(q) for q in pts] if first <= i <= last else pts)}".strip()
                    for i, (cmd, pts) in enumerate(cmds))
