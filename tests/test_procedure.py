"""The procedure in ``main.py``, played against the calibration frames.

Each frame is a moment in ``docs/procedure.md``. These tests pin which buttons
the bot presses from it, so the code cannot drift away from the document. Some
steps were never captured, such as an elevator standing open and full. For those,
a frame is edited into the missing state: a button is repainted in another
palette fill, or a "0" is copied in from a counter box that shows one.
"""

from __future__ import annotations

from pathlib import Path

import pytest

import main
from main import Procedure
from tot import Color, Game

SHOTS = Path(__file__).resolve().parents[1] / "assets" / "screenshots"


def frame(name: str) -> Game:
    return Game.from_image(next(SHOTS.glob(f"*/{name}-*.png")))


def play(g: Game, procedure: Procedure | None = None) -> list[str]:
    """Run one pass; return what it pressed, leaving out the enable toggles."""
    reg = g.layout.region
    at = {(int(r.cx) + reg.x, int(r.cy) + reg.y): k for k, r in g.layout.buttons.items()}
    before = len(g.backend.clicks)
    (procedure or Procedure()).play(g)
    keys = [at[c] for c in g.backend.clicks[before:]]
    return [k for k in keys if not k.endswith(".enable")]


def repaint(g: Game, key: str, old: Color, new: Color) -> None:
    r, reg = g.layout.buttons[key], g.layout.region
    patch = g.backend._full[reg.y + r.y : reg.y + r.bottom, reg.x + r.x : reg.x + r.right]
    patch[(patch == old.value).all(-1)] = new.value
    assert g.refresh()


def copy_counter(g: Game, src: str, dst: str) -> None:
    a, b, reg = g.layout.counters[src], g.layout.counters[dst], g.layout.region
    h, w = min(a.h, b.h), min(a.w, b.w)
    full = g.backend._full
    full[reg.y + b.y : reg.y + b.y + h, reg.x + b.x : reg.x + b.x + w] = full[
        reg.y + a.y : reg.y + a.y + h, reg.x + a.x : reg.x + a.x + w
    ].copy()
    assert g.refresh()


# -- the recording, frame by frame -------------------------------------------

@pytest.mark.parametrize(
    "name, expected",
    [
        ("00", ["control.attraction"]),  # O1
        ("01", []),                      # TV Room 1 loading: nothing to do
        ("02", ["tv_room1.preshow"]),    # 2
        ("03", []),                      # preshow running
        ("04", ["tv_room1.unload"]),     # 3
        ("05", []),                      # unloading
        ("06", ["tv_room1.preshow"]),    # 2; Elevator 1 has only 5 waiting
        ("07", ["tv_room1.preshow"]),    # doors already opening
        ("08", ["tv_room1.preshow"]),    # elevator loading
        ("09", ["tv_room1.preshow"]),    # armed, but the doors are still closing
        ("10", ["elevator1.dispatch", "tv_room1.preshow"]),  # 1
        ("11", ["tv_room1.preshow"]),    # dispatched: the track is locked
    ],
)
def test_each_frame_gets_the_press_the_procedure_names(name: str, expected: list[str]) -> None:
    assert play(frame(name)) == expected


def test_opening_puts_every_unit_in_service() -> None:
    g = frame("01")
    Procedure().play(g)
    reg = g.layout.region
    at = {(int(r.cx) + reg.x, int(r.cy) + reg.y): k for k, r in g.layout.buttons.items()}
    assert [at[c] for c in g.backend.clicks] == [
        "tv_room2.enable", "elevator1.enable", "elevator2.enable", "elevator3.enable",
    ]


# -- the steps the recording never caught -----------------------------------

def test_step_4_loads_an_empty_room_with_21_waiting() -> None:
    g = frame("04")                   # 21 waiting, 21 loaded, Unload orange
    repaint(g, "tv_room1.unload", Color.ORANGE, Color.WHITE)
    copy_counter(g, "tv_room2.loaded", "tv_room1.loaded")
    assert g.tv_room1.loaded_is_zero and g.tv_room1.waiting_is_full
    assert play(g) == ["tv_room1.load"]


def test_step_4_waits_for_a_full_queue() -> None:
    g = frame("04")
    repaint(g, "tv_room1.unload", Color.ORANGE, Color.WHITE)
    copy_counter(g, "tv_room2.loaded", "tv_room1.loaded")
    copy_counter(g, "tv_room2.waiting", "tv_room1.waiting")
    assert play(g) == []


def test_step_5_opens_the_doors_on_a_full_queue() -> None:
    g = frame("07")                   # 21 waiting, 0 loaded, doors moving
    repaint(g, "elevator1.doors", Color.ORANGE, Color.WHITE)
    assert "elevator1.doors" in play(g)


def test_step_6_loads_once_the_doors_are_open() -> None:
    g = frame("08")                   # doors open, Loading Active, 3 aboard
    repaint(g, "elevator1.load", Color.GREEN, Color.WHITE)
    copy_counter(g, "elevator2.loaded", "elevator1.loaded")
    assert "elevator1.load" in play(g)


def test_step_7_closes_the_doors_only_if_they_stay_open(monkeypatch) -> None:
    g = frame("09")                   # 21 aboard, loading done, doors moving
    repaint(g, "elevator1.doors", Color.ORANGE, Color.GREEN)
    procedure = Procedure()
    assert play(g, procedure) == ["tv_room1.preshow"]   # give Automatic Doors a chance
    assert play(g, procedure) == []
    monkeypatch.setattr(main, "DOOR_GRACE", 0.0)
    assert play(g, procedure) == ["elevator1.doors"]


def test_step_1_sends_one_elevator_and_waits_for_the_track() -> None:
    g = frame("10")                   # Elevator 1 armed, doors closed, track ready
    repaint(g, "elevator2.doors", Color.GRAY, Color.WHITE)
    repaint(g, "elevator2.dispatch", Color.GRAY, Color.BRIGHT_GREEN)
    procedure = Procedure()
    assert "elevator1.dispatch" in play(g, procedure)

    # Elevator 1 has gone, but this frame still shows the track as ready.
    repaint(g, "elevator1.dispatch", Color.BRIGHT_GREEN, Color.BRIGHT_ORANGE)
    assert "elevator2.dispatch" not in play(g, procedure)

    repaint(g, "control.track", Color.GREEN, Color.RED)
    assert "elevator2.dispatch" not in play(g, procedure)

    repaint(g, "control.track", Color.RED, Color.GREEN)
    assert "elevator2.dispatch" in play(g, procedure)
