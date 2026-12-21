"""How cloth hangs (closet/drawing/drape.py): the flat shapes of shade on a garment, on him and laid out, and the
smoothing that goes with them (closet/drawing/fitting.py)."""
import math
import re

import pytest

from closet.drawing import drape, fitting
from closet.drawing.figure import _cast, figure, plan
from closet.drawing.illustrate import opening
from closet.drawing.templates import CX, build

from .test_figure import COAT, HOODIE, JACKET, JEANS, OVERSHIRT, SHIRT, SNEAKERS, SWEATER, TEE, TROUSERS, answer
from .test_figure import Piece as P

BLAZER = P("jacket", answer("jacket", garment="blazer", collar="notch_lapel", placket="front_placket"), "#232326")


def worn(top, place="base"):
    return plan({place: top, "bottom": JEANS, "shoes": SNEAKERS}).get(place)


def weighed(weight):
    return worn(P("sweater", answer("sweater", {"neck": "crew"}, weight=weight), "#8b8e92"))


def spread(d):
    """How broad a shape of shade is at its broadest, level by level."""
    pts, ys = fitting.points(d), [y for _, y in fitting.points(d)]
    levels = [min(ys) + (max(ys) - min(ys)) * i / 20 for i in range(1, 20)]
    return max(max(xs) - min(xs) for xs in (drape._crossings(pts, y) for y in levels) if len(xs) > 1)


@pytest.mark.parametrize("top", [TEE, SHIRT, OVERSHIRT, SWEATER, HOODIE, JACKET, COAT],
                         ids=["tee", "shirt", "overshirt", "sweater", "hoodie", "jacket", "coat"])
def test_the_shade_on_a_top_lies_on_its_cloth(top):
    shape = worn(top).shape
    outline = fitting.points(shape.outline)
    assert shape.shades
    for d in shape.shades + shape.sleeve_shades:
        for q in fitting.points(d):
            assert fitting.signed_distance(q, outline) < 6 or fitting.inside(q, outline), (q, d)


def test_the_light_comes_from_the_upper_left_on_every_piece():
    """The broader shade is down the right side: of a top's body, of a trouser leg, of a garment laid out flat."""
    left, right = (next(d for d in worn(SWEATER).shape.shades if side * (fitting.points(d)[0][0] - CX) > 30) for side in (-1, 1))
    assert spread(right) > spread(left) > 2
    legs = worn(TROUSERS, "bottom").shape
    right, left = legs.shades[:2]
    middle = legs.anchors["crotch"][0]
    assert fitting.points(right)[0][0] > middle + 20 and max(x for x, _ in fitting.points(left)) < middle + 1
    assert spread(right) > spread(left) > 2
    flat = drape.flat(build("top", {"sleeve": "long"}), {"sleeve": "long"})
    assert min(x for x, _ in fitting.points(flat[0])) > CX + 40


def test_a_light_cloth_folds_more_and_finer_than_a_heavy_one():
    light, mid, heavy = (weighed(w).shape for w in ("lightweight", "midweight", "heavyweight"))
    folds = [len(s.shades) + len(s.sleeve_shades) for s in (light, mid, heavy)]
    assert folds[0] > folds[1] > folds[2] > 0
    assert spread(light.shades[0]) < spread(mid.shades[0]) < spread(heavy.shades[0])


def test_a_tailored_jacket_does_not_crease_at_the_underarm():
    """It is cut and pressed: shade beside its sleeves and inside its elbow, no folds fanning over the chest."""
    assert len(worn(BLAZER, "outer").shape.shades) == 2
    assert len(worn(SHIRT).shape.shades) > 2


def test_the_shade_has_crisp_edges():
    """The owner's style is a bold line and flat colour: the shade is flat shapes in one tone, never a blur."""
    svg = figure({"base": SHIRT, "mid": SWEATER, "outer": COAT, "bottom": TROUSERS, "shoes": SNEAKERS})
    assert "feGaussianBlur" not in svg and "<filter" not in svg and "radialGradient" not in svg


def test_a_fold_is_a_sliver_from_where_the_cloth_is_held():
    d = drape.fold((0, 0), (0, 30), 0, 4)
    pts = fitting.points(d)
    assert pts[0] == (0, 0) and (0, 30) in pts
    assert 2 < spread(d) < 5


def test_a_garment_laid_out_is_shaded_less_than_one_worn():
    for template, piece, place in (("top", SWEATER, "base"), ("pants", TROUSERS, "bottom")):
        p = worn(piece, place)
        laid = drape.flat(build(template, p.spec.params), p.spec.params)
        assert 0 < len(laid) < len(p.shape.shades) + len(p.shape.sleeve_shades)


# ------------------------------------------------------------------ the smoothing


def test_smoothing_keeps_every_point_and_the_corners():
    """A run of straight pieces becomes curves through the same points; a square corner stays one."""
    arc = [(100 * math.cos(a / 10), 100 * math.sin(a / 10)) for a in range(16)]
    d = "M " + " L ".join(f"{x:.1f},{y:.1f}" for x, y in arc) + " L -100,100 L -100,0 Z"
    out = fitting.smooth(d)
    assert "C" in out
    near = fitting.points(out)
    for q in fitting.points(d):
        assert min(math.dist(q, n) for n in near) < 1.5
    assert any(math.dist((-100, 100), n) < 0.2 for n in near)


def test_smoothing_leaves_what_is_below_a_height_as_it_was():
    """A trouser's hem is put on the shoe point for point, and stays so."""
    pts = [(10 + (i % 2) * 0.8, 10.0 * i) for i in range(12)]
    out = fitting.smooth("M " + " L ".join(f"{x:.1f},{y:.1f}" for x, y in pts), above=60)
    above, _, below = out.partition(" L ")
    assert "C" in above
    assert [(float(x), float(y)) for x, y in (q.split(",") for q in below.split())] == [q for q in pts if q[1] > 60]


def test_filling_out_a_sleeves_edge_never_takes_room_from_it():
    """The pinch under a dropped shoulder's seam is filled out to a straight line down the arm; what is outside
    that line already stays where it is."""
    run = [(200.0, 0.0), (210.0, 20.0), (204.0, 40.0), (213.0, 60.0), (214.0, 80.0)]
    now = fitting._filled(run, 1)
    assert set(now) == {(204.0, 40.0)} and now[(204.0, 40.0)][0] == pytest.approx(211, abs=0.6)
    mirror = fitting._filled([(400 - x, y) for x, y in run], -1)
    assert mirror[(196.0, 40.0)][0] == pytest.approx(400 - now[(204.0, 40.0)][0], abs=0.1)


def test_the_back_of_a_neckline_can_be_left_open():
    assert fitting.open_neck("M 10,0 L 10,50 L 0,50 L 0,0 Q 5,4 10,0 Z") == "M 10,0 L 10,50 L 0,50 L 0,0"
    assert fitting.open_neck("M 10,0 L 10,50 L 0,50 Z") is None


def test_trouser_legs_hanging_together_share_one_inseam():
    """Two legs a hair apart were drawn with two lines side by side; they meet, and part again lower down."""
    close = [(199.0, 100.0), (198.8, 150.0), (199.0, 200.0), (190.0, 260.0)]
    d = ("M 120,0 L 120,300 L 190,300 " + " ".join(f"L {x},{y}" for x, y in close[::-1]) + " L 200,90 "
         + " ".join(f"L {400 - x},{y}" for x, y in close) + " L 210,300 L 280,300 L 280,0 Z")
    pts = fitting.points(fitting.meet_inseams(d, 200.0, 4.5))
    met = [x for x, y in pts if 95 < y < 205 and 150 < x < 250]
    assert met and all(abs(x - 200) < 0.5 for x in met)
    assert (190.0, 260.0) in pts and (210.0, 260.0) in pts


def test_a_hoodies_pocket_ends_at_its_ribbed_band():
    """The pouch is sewn on above the band: it ran over the band's top edge."""
    shape = build("top", {"neck": "hood", "hem": "rib", "pockets": "kangaroo", "sleeve": "long"})
    band = next(fitting.points(part.d) for part in shape.parts if part.role == "band")
    x, y = max((q for q in fitting.points(next(d for d in shape.lines if d.count("M") == 2)) if q[0] > CX), key=lambda q: q[1])
    assert y == pytest.approx(drape._crossing_down(band, x), abs=1.5)


def test_a_drawing_says_which_top_went_on_last():
    """The page shows that top coming down onto him by itself (`garmentOnly` in figure.ts), through this mask."""
    two = figure({"base": TEE, "outer": JACKET, "bottom": JEANS, "shoes": SNEAKERS}, uid="z")
    masks = re.findall(r'<mask id="([^"]+)" data-part="last-on"', two)
    assert masks == ["zon"] and "url(#zon)" not in two   # there to be used by the page, not by the drawing itself
    assert 'data-part="last-on"' not in figure({"base": TEE, "bottom": JEANS, "shoes": SNEAKERS})


# ------------------------------------------------------------------ what he carries, and an open coat's hem


@pytest.mark.parametrize("kind", ["briefcase", "duffel"])
def test_a_bag_hangs_from_his_hand_by_its_handle(kind):
    """His fingers close over the top of its handle and the bag hangs below them: it was held so high that the
    handle lay across the back of his hand."""
    bag = P("bag", answer("bag", accessory="bag", accessory_kind=kind), "#8a6a48")
    layout = plan({"base": SHIRT, "bottom": JEANS, "shoes": SNEAKERS, "accessories": [bag]})
    placed, hand = layout.get("bag"), fitting.points(layout.body.hands[1])
    handle = [placed.point(q) for q in fitting.points(placed.shape.behind[0].d)]
    top, tips = min(y for _, y in handle), max(y for _, y in hand)
    knuckles = min(y for _, y in hand) + (tips - min(y for _, y in hand)) * 0.45
    assert knuckles < top < tips                                             # in his fingers, not over his wrist
    assert min(placed.point(q)[1] for q in fitting.points(placed.shape.outline)) > tips - 1   # the bag itself below them
    over = [x for x, y in handle if y < tips - 6]
    assert min(x for x, _ in hand) < min(over) and max(over) < max(x for x, _ in hand)        # and all of it inside the fist


def test_an_open_coats_shade_falls_only_from_its_fronts():
    """Under a coat cut away in a curve, the shade on the trousers starts where the fronts end at the hem, not where
    they part further up."""
    coat = plan({"base": SHIRT, "outer": COAT, "bottom": TROUSERS, "shoes": SNEAKERS}).get("outer")
    hem, middle = coat.shape.body_box[3], coat.shape.apart * (coat.shape.body_box[2] - coat.shape.body_box[0]) / 2
    apart = max(x - CX for x in drape._crossings(fitting.points(opening(coat.shape)), hem + 0.1))
    assert apart > middle + 5
    defs = []
    _cast(coat, [], "c", defs)
    left, right = (fitting.points(d) for d in re.findall(r'<path d="([^"]+)"', defs[0]))
    assert max(x for x, _ in left) < CX - apart + 3 and min(x for x, _ in right) > CX + apart
