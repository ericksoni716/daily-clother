"""Measuring an item's pattern in the background: when it waits, what it keeps, how its drawing changes, and that
a failure never costs the drawing. The measuring itself is a stand-in here (`closet.patterns` has its own tests)."""
import io
import json

import pytest
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

from closet import app as app_module
from closet import db, patjobs
from closet.drawing import stored
from closet.tagger.tagging import RouteUnavailable

from .conftest import fake_cutter, upload

STRIPES = {"version": stored.VERSION, "kind": "stripes", "orientation": "horizontal",
           "bands": [["#1b2a49", 0.04], ["#f4f1ea", 0.06]] * 10, "trim_bands": None, "sleeves_banded": None}


class Measurer:
    def __init__(self, result=STRIPES, fail=False):
        self.result, self.fail, self.calls = result, fail, []

    def __call__(self, cut, pattern, words, marks):
        self.calls.append((cut.mode, pattern, words, marks))
        if self.fail:
            raise RuntimeError("could not measure")
        return self.result


class Landmarker:
    def __init__(self, unavailable=False):
        self.unavailable, self.calls = unavailable, 0

    def __call__(self, cut, routes):
        self.calls += 1
        if self.unavailable:
            raise RouteUnavailable("no route")
        return {"button_line": [], "neck_center": {"x": 1, "y": 1}, "hem_center": {"x": 1, "y": 9},
                "shoulder_left": {"x": 0, "y": 2}, "shoulder_right": {"x": 9, "y": 2},
                "underarm_left": {"x": 0, "y": 4}, "underarm_right": {"x": 9, "y": 4}}


@pytest.fixture
def make(cfg, claude):
    made = []

    def build(measurer, landmarker=None):
        claude.mode = "answers"
        sv = app_module.build_services(cfg, cutter=fake_cutter, web_dir=None, tagger=claude,
                                       routes=lambda: claude.routes(), corrector=claude.correct,
                                       measurer=measurer, landmarker=landmarker)
        made.append(sv)
        c = TestClient(app_module.create_app(sv))
        return sv, c
    yield build
    for sv in made:
        sv.stop()


def described(sv, c, key="k1"):
    item = upload(c, key=key).json()
    sv.worker.is_ready = lambda: True
    sv.worker.drain()
    sv.tag_worker.drain()
    return item


def row(cfg, item_id):
    conn = db.connect(cfg.db_path("main"))
    try:
        return dict(conn.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone())
    finally:
        conn.close()


def test_a_plain_item_is_never_measured(make, cfg):
    m = Measurer()
    sv, c = make(m)
    item = described(sv, c)
    assert sv.pattern_worker.drain() == 0 and m.calls == []
    assert row(cfg, item["id"])["pattern_state"] is None


@pytest.mark.parametrize("legacy_history", [False, True])
def test_undo_pattern_restores_or_requeues_measurement(make, cfg, legacy_history):
    sv, client = make(Measurer())
    item = described(sv, client)
    url = f"/api/items/{item['id']}"
    assert client.patch(url, json={"pattern": "stripe"}).status_code == 200
    assert sv.pattern_worker.drain() == 1
    assert client.patch(url, json={"pattern": "solid"}).status_code == 200
    change_id = client.get(url + "/history").json()[0]["id"]
    if legacy_history:
        conn = db.connect(cfg.db_path("main"))
        try:
            drawing = json.loads(conn.execute("SELECT drawing FROM changes WHERE id = ?", (change_id,)).fetchone()[0])
            drawing.pop("pattern", None)
            conn.execute("UPDATE changes SET drawing = ? WHERE id = ?", (json.dumps(drawing), change_id))
        finally:
            conn.close()

    assert client.post(f"{url}/history/{change_id}/undo").status_code == 200
    kept = row(cfg, item["id"])
    assert kept["pattern"] == "stripe"
    assert kept["pattern_fill"] or kept["pattern_state"] == "waiting"
    sv.pattern_worker.drain()
    assert client.put(url + "/details", json={"details": {"placket_buttons": 2}}).status_code == 200
    assert row(cfg, item["id"])["pattern_fill"]
    assert "#1b2a49" in client.get(url).json()["illustration_svg"]


def test_undo_name_keeps_measurement_completed_since_edit(make, cfg):
    sv, client = make(Measurer())
    item = described(sv, client)
    url = f"/api/items/{item['id']}"
    # Keep measurement from also changing the colour inputs to the drawing.
    assert client.patch(url, json={"color": "navy", "color_hex": "#1b2a49", "pattern": "stripe"}).status_code == 200
    assert client.patch(url, json={"name": "Renamed polo"}).status_code == 200
    change_id = client.get(url + "/history").json()[0]["id"]
    unmeasured = client.get(url).json()["illustration_svg"]
    assert sv.pattern_worker.drain() == 1
    measured = client.get(url).json()["illustration_svg"]
    assert measured != unmeasured

    response = client.post(f"{url}/history/{change_id}/undo")
    assert response.status_code == 200
    assert response.json()["item"]["illustration_svg"] == measured
    assert row(cfg, item["id"])["pattern_fill"]


def test_a_patterned_item_is_measured_kept_and_drawn(make, cfg):
    m, lm = Measurer(), Landmarker()
    sv, c = make(m, lm)
    item = described(sv, c)
    before = c.get(f"/api/items/{item['id']}").json()
    assert c.patch(f"/api/items/{item['id']}", json={"pattern": "stripe"}).status_code == 200
    got = c.get(f"/api/items/{item['id']}").json()
    assert got["pattern_state"] == "waiting"
    assert any("stripes" in n for n in got["drawing_notes"])          # until measured: shown in its colour, said so
    assert sv.pattern_worker.drain() == 1
    (mode, pattern, words, marks), = m.calls
    assert mode == "RGBA" and pattern == "stripe" and "navy" in words and marks is not None and lm.calls == 1
    got = c.get(f"/api/items/{item['id']}").json()
    assert got["pattern_state"] == "done" and got["pattern_error"] is None
    assert not any("stripes" in n for n in got["drawing_notes"])
    assert got["illustration_svg"] != before["illustration_svg"] and "#1b2a49" in got["illustration_svg"]
    kept = row(cfg, item["id"])
    assert json.loads(kept["pattern_fill"])["kind"] == "stripes" and json.loads(kept["landmarks"])["hem_center"]


def test_landmarks_are_asked_once_and_their_absence_does_not_stop_the_measuring(make, cfg):
    m, lm = Measurer(), Landmarker(unavailable=True)
    sv, c = make(m, lm)
    item = described(sv, c)
    c.patch(f"/api/items/{item['id']}", json={"pattern": "plaid"})
    sv.pattern_worker.drain()
    assert m.calls[0][3] is None and row(cfg, item["id"])["pattern_state"] == "done"


def test_a_failed_measurement_keeps_the_drawing_and_says_why(make, cfg):
    sv, c = make(Measurer(fail=True))
    item = described(sv, c)
    c.patch(f"/api/items/{item['id']}", json={"pattern": "floral"})
    sv.pattern_worker.drain()
    got = c.get(f"/api/items/{item['id']}").json()
    assert got["pattern_state"] == "failed" and got["pattern_error"] == patjobs.FAILED
    assert got["illustration_svg"].startswith("<svg")


def test_a_measurement_that_cannot_be_kept_says_why_and_lets_the_next_item_go(make, cfg, monkeypatch):
    """Keeping a measurement (laying its colours over the item and drawing it) can fail too. The item must say so,
    not stay "working" and be measured again every minute ahead of every other item."""
    m = Measurer()
    sv, c = make(m)
    first, second = described(sv, c, key="k1"), described(sv, c, key="k2")
    for it in (first, second):
        assert c.patch(f"/api/items/{it['id']}", json={"pattern": "stripe"}).status_code == 200
    real = patjobs.illustrations.redraw

    def redraw(conn, item_id):
        if item_id == first["id"]:
            raise ValueError("this fill cannot be drawn")
        real(conn, item_id)
    monkeypatch.setattr(patjobs.illustrations, "redraw", redraw)
    assert sv.pattern_worker.drain() == 2 and len(m.calls) == 2
    got = c.get(f"/api/items/{first['id']}").json()
    assert got["pattern_state"] == "failed" and got["pattern_error"] == patjobs.FAILED
    assert got["illustration_svg"].startswith("<svg") and row(cfg, first["id"])["pattern_fill"] is None
    assert row(cfg, second["id"])["pattern_state"] == "done"
    assert sv.pattern_worker.drain() == 0 and len(m.calls) == 2   # not measured again


def test_the_owner_saying_plain_stops_the_pattern(make, cfg):
    sv, c = make(Measurer())
    item = described(sv, c)
    c.patch(f"/api/items/{item['id']}", json={"pattern": "stripe"})
    sv.pattern_worker.drain()
    c.patch(f"/api/items/{item['id']}", json={"pattern": "solid"})
    got = c.get(f"/api/items/{item['id']}").json()
    assert got["pattern_state"] is None and "#1b2a49" not in got["illustration_svg"]
    assert row(cfg, item["id"])["pattern_fill"] is None


def test_an_interrupted_measurement_starts_again(make, cfg):
    sv, c = make(Measurer())
    item = described(sv, c)
    c.patch(f"/api/items/{item['id']}", json={"pattern": "stripe"})
    conn = db.connect(cfg.db_path("main"))
    conn.execute("UPDATE items SET pattern_state = 'working' WHERE id = ?", (item["id"],))
    conn.close()
    assert sv.pattern_worker.drain() == 1 and row(cfg, item["id"])["pattern_state"] == "done"


def test_a_damaged_kept_pattern_is_drawn_in_its_colour():
    assert stored.fill_from("not json", "#888888") is None
    assert stored.fill_from({"version": 99, "kind": "stripes"}, "#888888") is None
    assert stored.fill_from({"version": stored.VERSION, "kind": "tile", "image": "!!", "width_frac": 0.1}, "#888") is None
    bad_hex = dict(STRIPES, bands=[["red", 0.5]])
    assert stored.fill_from(bad_hex, "#888888") is None
    tile = {"version": stored.VERSION, "kind": "tile", "image": stored.tile_text(Image.new("RGB", (8, 8), "navy")),
            "width_frac": 0.1, "phase": [0.2, 0.3], "phase_right": [0.7, 0.3], "length_frac": 0.1}
    f = stored.fill_from(tile, "#888888")
    assert f.kind == "swatch" and f.swatch.phase == (0.2, 0.3) and f.swatch.phase_right == (0.7, 0.3)


def test_the_demo_closet_is_never_measured(make, cfg):
    m = Measurer()
    sv, c = make(m)
    c.post("/api/profile", json={"profile": "demo"})
    assert sv.pattern_worker.drain() == 0 and m.calls == []


# --- a graphic tee, measured for real (OpenCV) from a made-up photo ---------------------------------------------

def tee_photo(logo=True) -> bytes:
    """A white tee filling the middle of the photo (what the stand-in cutter keeps), with a chest logo if `logo`."""
    im = Image.new("RGB", (900, 1200), (236, 236, 232))
    d = ImageDraw.Draw(im)
    if logo:
        d.ellipse((390, 330, 510, 450), fill=(200, 30, 40))
        d.rectangle((420, 360, 480, 420), fill=(30, 45, 110))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=92)
    return buf.getvalue()


def real_measurer():
    from closet.patterns.measure import measure
    return lambda cut, pattern, words, marks: measure(cut, pattern, words, marks)


def test_a_graphic_tee_keeps_its_print_and_is_drawn_with_it(make, cfg):
    lm = Landmarker()
    sv, c = make(real_measurer(), lm)
    item = upload(c, data=tee_photo(), key="g1").json()
    sv.worker.is_ready = lambda: True
    sv.worker.drain()
    sv.tag_worker.drain()
    plain = c.get(f"/api/items/{item['id']}").json()
    assert "<image" not in plain["illustration_svg"]
    assert c.patch(f"/api/items/{item['id']}", json={"pattern": "graphic", "category": "tee"}).status_code == 200
    waiting = c.get(f"/api/items/{item['id']}").json()
    assert waiting["pattern_state"] == "waiting" and any("graphic print" in n for n in waiting["drawing_notes"])
    assert sv.pattern_worker.drain() == 1
    assert lm.calls == 0                                    # a print needs no landmarks: Claude is not asked
    got = c.get(f"/api/items/{item['id']}").json()
    assert got["pattern_state"] == "done" and got["pattern_error"] is None
    assert "<image" in got["illustration_svg"] and not any("graphic print" in n for n in got["drawing_notes"])
    kept = json.loads(row(cfg, item["id"])["pattern_fill"])
    assert kept["kind"] == "plain" and stored.graphic_from(kept) is not None
    assert kept["colors"] == [] and kept["pattern"] == "graphic"   # a lifted print measures no cloth colours:
    assert got["pattern_colors"] == [] and got["color"] == waiting["color"]   # the item keeps its colour word
    figure = c.post("/api/outfits/figure", json={"base": item["id"]}).text
    assert "<image" in figure                              # the outfit figure shows it too
    c.patch(f"/api/items/{item['id']}", json={"pattern": "solid"})   # the owner says it is plain: the print goes
    assert "<image" not in c.get(f"/api/items/{item['id']}").json()["illustration_svg"]
    assert row(cfg, item["id"])["pattern_fill"] is None


def test_a_print_that_cannot_be_lifted_keeps_the_plain_drawing_and_says_why(make, cfg):
    sv, c = make(real_measurer())
    item = upload(c, data=tee_photo(logo=False), key="g2").json()
    sv.worker.is_ready = lambda: True
    sv.worker.drain()
    sv.tag_worker.drain()
    c.patch(f"/api/items/{item['id']}", json={"pattern": "graphic", "category": "tee"})
    sv.pattern_worker.drain()
    got = c.get(f"/api/items/{item['id']}").json()
    assert got["pattern_state"] == "failed" and got["pattern_error"] == patjobs.GRAPHIC_FAILED
    assert got["illustration_svg"].startswith("<svg") and "<image" not in got["illustration_svg"]
    assert any("graphic print" in n for n in got["drawing_notes"])


def test_which_items_have_a_print_to_lift():
    novelty = json.dumps({"details": {"pattern_name": "novelty"}})
    assert patjobs.method({"category": "tee", "pattern": "graphic", "tag_answer": None}) == patjobs.GRAPHIC
    assert patjobs.method({"category": "hoodie", "pattern": "other", "tag_answer": novelty}) == patjobs.GRAPHIC
    assert patjobs.method({"category": "shirt", "pattern": "other", "tag_answer": None}) == "other"
    assert patjobs.method({"category": "sneakers", "pattern": "graphic", "tag_answer": None}) is None   # tops only
    assert patjobs.method({"category": "tee", "pattern": "solid", "tag_answer": novelty}) is None
    assert patjobs.method({"category": "tee", "pattern": "graphic", "tag_answer": "not json"}) == patjobs.GRAPHIC


def test_a_damaged_kept_graphic_is_not_drawn():
    good = stored.graphic_part(Image.new("RGBA", (10, 10), (200, 0, 0, 255)), (0.3, 0.2, 0.7, 0.4))
    assert stored.graphic_from({"version": stored.VERSION, "kind": "plain", "graphic": good}) is not None
    for bad in ({**good, "image": "!!"}, {**good, "box": [0.5, 0.2, 0.4, 0.4]}, {**good, "box": [0, 0, 2, 1]},
                {**good, "box": "x"}, None, "x"):
        assert stored.graphic_from({"version": stored.VERSION, "kind": "plain", "graphic": bad}) is None
    assert stored.graphic_from({"version": 99, "kind": "plain", "graphic": good}) is None
    assert stored.graphic_from(STRIPES) is None and stored.graphic_from("not json") is None


# --- plaids older measuring code found no repeat in, and cutouts made again ----------------------------------

TILE = {"version": stored.VERSION, "kind": "tile", "width_frac": 0.07, "how": "straightened"}


def _tile(extra):
    buf = io.BytesIO()
    Image.new("RGB", (8, 8), (30, 40, 70)).save(buf, "WEBP")
    import base64
    return {**TILE, "image": base64.b64encode(buf.getvalue()).decode(), **extra}


def _set(cfg, item_id, **fields):
    conn = db.connect(cfg.db_path("main"))
    try:
        conn.execute(f"UPDATE items SET {', '.join(f'{k} = ?' for k in fields)} WHERE id = ?", [*fields.values(), item_id])
    finally:
        conn.close()


def test_a_plaid_that_cannot_be_measured_says_what_photo_would_work(make, cfg):
    sv, c = make(Measurer(result=None))
    item = described(sv, c)
    c.patch(f"/api/items/{item['id']}", json={"pattern": "plaid"})
    sv.pattern_worker.drain()
    got = c.get(f"/api/items/{item['id']}").json()
    assert got["pattern_state"] == "failed" and got["pattern_error"] == patjobs.PLAID_FAILED
    assert "laid flat" in got["pattern_error"] and "straight above" in got["pattern_error"]
    assert got["illustration_svg"].startswith("<svg")                 # drawn in its colour, not as a guess


@pytest.mark.parametrize("old", ["whole", "failed"])
def test_a_plaid_older_code_found_no_repeat_in_is_cut_out_and_measured_again_once(make, cfg, old):
    """What the jacket on the duvet had: the whole-garment measure meant for madras, kept as if it had worked."""
    m = Measurer(result=_tile({}))
    sv, c = make(m, Landmarker())
    item = described(sv, c)
    c.patch(f"/api/items/{item['id']}", json={"pattern": "plaid"})
    sv.pattern_worker.drain()
    assert len(m.calls) == 1
    whole = _tile({"width_frac": 0.87})
    del whole["how"]                                                    # as the older code kept it
    if old == "whole":
        _set(cfg, item["id"], pattern_fill=json.dumps({**whole, "pattern": "plaid", "colors": []}), pattern_state="done")
    else:
        _set(cfg, item["id"], pattern_fill=None, pattern_state="failed", pattern_error=patjobs.FAILED)
    before = row(cfg, item["id"])
    assert before["landmarks"]
    sv.worker.drain()                                                   # finds it, and makes its cutout again first
    after = row(cfg, item["id"])
    assert after["cutout_state"] == "ready" and after["pattern_state"] == "waiting"
    assert after["landmarks"] is None                                   # points in the old cutout's pixels
    # described again: Claude described the old cutout, the jacket with the duvet (the owner's decision, 19 November)
    assert after["tag_state"] == "waiting"
    sv.tag_worker.drain()
    assert row(cfg, item["id"])["tagged_at"] > before["tagged_at"]
    sv.pattern_worker.drain()
    got = row(cfg, item["id"])
    assert len(m.calls) == 2 and got["pattern_state"] == "done" and got["pattern"] == "plaid"   # the owner's word
    assert json.loads(got["pattern_fill"])["how"] == "straightened" and got["landmarks"]
    sv.worker.drain()                                                   # once: not found again
    sv.tag_worker.drain()
    sv.pattern_worker.drain()
    assert len(m.calls) == 2 and row(cfg, item["id"])["pattern_state"] == "done"


def test_a_plaid_that_still_cannot_be_measured_is_not_tried_for_ever(make, cfg):
    m = Measurer(result=None)
    sv, c = make(m)
    item = described(sv, c)
    c.patch(f"/api/items/{item['id']}", json={"pattern": "plaid"})
    _set(cfg, item["id"], pattern_state="failed", pattern_error=patjobs.FAILED)
    for _ in range(3):
        sv.worker.drain()
        sv.tag_worker.drain()      # its cutout made again, it is described again (once) before it is measured
        sv.pattern_worker.drain()
    assert len(m.calls) == 1 and row(cfg, item["id"])["pattern_error"] == patjobs.PLAID_FAILED


def test_a_measured_repeat_and_other_patterns_are_left_alone(make, cfg):
    m = Measurer(result=_tile({}))
    sv, c = make(m)
    item = described(sv, c)
    c.patch(f"/api/items/{item['id']}", json={"pattern": "plaid"})
    sv.pattern_worker.drain()
    older = _tile({"width_frac": 0.12})
    del older["how"]                                                    # a repeat the older code did find
    _set(cfg, item["id"], pattern_fill=json.dumps({**older, "pattern": "plaid", "colors": []}))
    sv.worker.drain()
    sv.pattern_worker.drain()
    assert len(m.calls) == 1 and row(cfg, item["id"])["pattern_state"] == "done"


def test_a_pattern_waits_for_a_cutout_that_is_being_made(make, cfg):
    m = Measurer(result=_tile({}))
    sv, c = make(m)
    item = described(sv, c)
    c.patch(f"/api/items/{item['id']}", json={"pattern": "plaid"})
    _set(cfg, item["id"], cutout_state="pending")
    assert sv.pattern_worker.drain() == 0 and not m.calls               # measured from the new cutout, not the old
    _set(cfg, item["id"], cutout_state="ready")
    assert sv.pattern_worker.drain() == 1 and len(m.calls) == 1


def test_the_demo_closet_is_not_measured_again(make, cfg):
    sv, c = make(Measurer())
    assert c.post("/api/profile", json={"profile": "demo"}).status_code == 200
    conn = db.connect(cfg.db_path("demo"))
    try:
        jobs_before = conn.execute("SELECT COUNT(*) FROM jobs").fetchone()[0]
        conn.execute("UPDATE items SET pattern_state = 'failed', pattern_error = ? WHERE pattern = 'plaid'", (patjobs.FAILED,))
        sv.worker.is_ready = lambda: True
        sv.worker.drain()
        assert conn.execute("SELECT COUNT(*) FROM jobs").fetchone()[0] == jobs_before
        assert conn.execute("SELECT COUNT(*) FROM items WHERE pattern_state = 'waiting'").fetchone()[0] == 0
    finally:
        conn.close()


def test_the_colour_claude_called_it_comes_first_whatever_an_earlier_measurement_made_it(make, cfg):
    """A photo too dark turns a navy item's colour to black once measured; measured again, the word that says
    how light it should be is still Claude's navy (or the owner's own colour)."""
    m = Measurer()
    sv, c = make(m)
    item = described(sv, c)
    c.patch(f"/api/items/{item['id']}", json={"pattern": "plaid"})
    _set(cfg, item["id"], color="black")                      # as `palette.settle` leaves it; not the owner's choice
    sv.pattern_worker.drain()
    assert m.calls[-1][2][0] == "navy" and "black" in m.calls[-1][2]
    assert c.patch(f"/api/items/{item['id']}", json={"color": "green"}).status_code == 200   # the owner's word wins
    c.patch(f"/api/items/{item['id']}", json={"pattern": "stripe"})
    sv.pattern_worker.drain()
    assert m.calls[-1][2][0] == "green"


def test_described_plaids_not_sized_by_the_fine_reading_are_measured_again_once():
    """Migration 0056: the fine reading now reads a check's lines across the garment first, so a plaid sized from
    the whole garment (or from Claude's size word) before that may have been drawn far too large."""
    import sqlite3
    sql = next(p for v, p in db.migration_files() if v == 56).read_text(encoding="utf-8")
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE items (id TEXT, pattern TEXT, pattern_state TEXT, pattern_error TEXT, pattern_fill TEXT)")
    kept = lambda **kw: json.dumps({"version": stored.VERSION, "kind": "tile", **kw})  # noqa: E731
    rows = [("whole", "plaid", "done", kept(how="described", scale="photo")),
            ("said", "plaid", "done", kept(how="described", scale="said")),
            ("fine", "plaid", "done", kept(how="described", scale="fine")),
            ("measured", "plaid", "done", kept(how="repeat")),
            ("stripe", "stripe", "done", kept(how="described", scale="photo")),
            ("failed", "plaid", "failed", None)]
    conn.executemany("INSERT INTO items VALUES (?, ?, ?, NULL, ?)", rows)
    conn.executescript(sql)
    waiting = {r[0] for r in conn.execute("SELECT id FROM items WHERE pattern_state = 'waiting'")}
    assert waiting == {"whole", "said"}
