"""The test situations: 12 real panel screenshots and 24 described panels.

Each scenario carries the operator's start-up checklist (``Memory``), because
two identical panels can call for different presses depending on what has
already happened today (SOP step S4).

Set A is shown to the first round of test agents. Set B is held out until the
second round, so a revised SOP is checked on situations it was not tuned to.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from sop.rules import Memory

from .fake import panel

ROOT = Path(__file__).resolve().parents[2]
SHOTS = ROOT / "assets" / "screenshots"


@dataclass
class Scenario:
    id: str
    set: str  # "A" or "B"
    memory: Memory
    note: str = ""  # one line of context for the agent, if any
    image: Path | None = None  # a real screenshot ...
    spec: dict | None = None  # ... or a described panel
    traps: list[str] = field(default_factory=list)  # what it is testing


def M(tvr1=False, e1=False, e2=False) -> Memory:
    return Memory(tvr1, e1, e2)


SCREENSHOTS = [
    Scenario("S00", "A", M(), "Start of the operating day.",
             image=SHOTS / "layout/00-attraction-closed-all-gray-153058.png",
             traps=["attraction first; nothing else while closed"]),
    Scenario("S01", "B", M(tvr1=True),
             "You pressed Load TV Room on TV Room 1 a moment ago, for the first time today.",
             image=SHOTS / "layout/01-tvr1-loading-entrance-moving-153132.png",
             traps=["S4 enable TV Room 2 now", "Elevator 1 should already be on",
                    "Entrance Moving orange is not a cue"]),
    Scenario("S02", "A", M(tvr1=True), image=SHOTS / "layout/02-tvr1-loaded-preshow-ready-153147.png",
             traps=["preshow", "re-enable units that should be on"]),
    Scenario("S03", "B", M(tvr1=True), image=SHOTS / "states/03-preshow-active-153205.png",
             traps=["Load TV Room white + Waiting 21 but Loaded 21: do not load"]),
    Scenario("S04", "B", M(tvr1=True), image=SHOTS / "states/04-preshow-done-unload-ready-153222.png",
             traps=["unload"]),
    Scenario("S05", "A", M(tvr1=True), image=SHOTS / "states/05-unloading-exit-open-153235.png",
             traps=["room still unloading (Loaded 9): do not load"]),
    Scenario("S06", "A", M(tvr1=True), image=SHOTS / "states/06-elev1-enabled-doors-closed-153255.png",
             traps=["open elevator doors", "preshow"]),
    Scenario("S07", "B", M(tvr1=True), image=SHOTS / "states/07-elev1-doors-moving-153313.png",
             traps=["Doors Moving orange is not a cue"]),
    Scenario("S08", "B", M(tvr1=True, e1=True), image=SHOTS / "states/08-elev1-doors-open-loading-153320.png",
             traps=["Loading Active: wait", "S4 enable Elevator 2"]),
    Scenario("S09", "A", M(tvr1=True, e1=True), image=SHOTS / "states/09-dispatch-armed-doors-moving-153327.png",
             traps=["dispatch on bright green even while doors still moving"]),
    Scenario("S10", "B", M(tvr1=True, e1=True), image=SHOTS / "states/10-dispatch-armed-doors-closed-153334.png",
             traps=["dispatch"]),
    Scenario("S11", "A", M(tvr1=True, e1=True), image=SHOTS / "states/11-dispatched-track-blocked-153341.png",
             traps=["Track Locked: no dispatch; doors closed but Loaded 21: do not open"]),
]

off = False
ON_RIDE = dict(doors="white", load="white", dispatch="bright orange", loaded=21)
ARMED = dict(doors="white", load="white", dispatch="bright green", loaded=21)
LOADING = dict(doors="green", load="green")
CLOSED_EMPTY = dict(doors="white", load="white", dispatch="grey", loaded=0)

DESCRIBED = [
    # ----------------------------------------------------------------- set A
    Scenario("T01", "A", M(), "Start of the operating day.",
             spec=panel(attraction="closed", tv_room1=off, tv_room2=off, elevator1=off,
                        elevator2=off, elevator3=off, front_waiting=0, back_waiting=0,
                        visitor_counter=0),
             traps=["attraction"]),
    Scenario("T02", "A", M(), "The attraction has just opened.",
             spec=panel(tv_room1=off, tv_room2=off, elevator1=off, elevator2=off, elevator3=off,
                        front_waiting=3, back_waiting=0, visitor_counter=3),
             traps=["enable TV Room 1 and Elevator 1 only"]),
    Scenario("T03", "A", M(),
             spec=panel(tv_room1=dict(waiting=14), tv_room2=off,
                        elevator1=CLOSED_EMPTY, elevator2=off, elevator3=off, back_waiting=0),
             traps=["open Elevator 1 doors", "Waiting 14: no load"]),
    Scenario("T04", "A", M(),
             spec=panel(tv_room1=dict(waiting=21), tv_room2=off, elevator1=dict(waiting=0),
                        elevator2=off, elevator3=off, back_waiting=0),
             traps=["first TV room load; TV Room 2 comes after the press"]),
    Scenario("T05", "A", M(tvr1=True),
             spec=panel(tv_room1=dict(load="green", entrance="green", waiting=9, loaded=12),
                        tv_room2=off, elevator1=dict(waiting=0), elevator2=off, elevator3=off),
             traps=["S4 enable TV Room 2"]),
    Scenario("T06", "A", M(tvr1=True),
             spec=panel(tv_room1=dict(preshow="orange", waiting=15, loaded=21),
                        tv_room2=dict(waiting=21), elevator1=dict(waiting=0),
                        elevator2=off, elevator3=off),
             traps=["two cues at once"]),
    Scenario("T07", "A", M(tvr1=True),
             spec=panel(tv_room1=dict(unload="orange", waiting=18, loaded=21),
                        tv_room2=dict(unload="green", exit="green", waiting=21, loaded=8),
                        elevator1=dict(waiting=21), elevator2=off, elevator3=off),
             traps=["unload interlock (TV Room 2 is unloading)", "TV Room 2 not empty: no load",
                    "elevator load"]),
    Scenario("T08", "A", M(tvr1=True, e1=True),
             spec=panel(tv_room1=dict(unload="orange", waiting=10, loaded=21),
                        tv_room2=dict(unload="orange", waiting=6, loaded=21),
                        elevator1=dict(waiting=7), elevator2=dict(waiting=3), elevator3=off),
             traps=["both rooms ready to unload: TV Room 1 first"]),
    Scenario("T09", "A", M(True, True, True),
             spec=panel(elevator1=dict(ARMED, waiting=2), elevator2=dict(ARMED, waiting=0),
                        elevator3=dict(waiting=11),
                        tv_room1=dict(preshow="green", loaded=21, waiting=13),
                        tv_room2=dict(load="green", entrance="green", waiting=8, loaded=10)),
             traps=["two dispatches armed: Elevator 1 only"]),
    Scenario("T10", "A", M(True, True, True),
             spec=panel(track="locked", elevator1=dict(ON_RIDE, waiting=4),
                        elevator2=dict(ARMED, waiting=1),
                        elevator3=dict(LOADING, waiting=6, loaded=15),
                        tv_room1=dict(preshow="green", loaded=21, waiting=21),
                        tv_room2=dict(load="green", entrance="orange", waiting=11, loaded=3)),
             traps=["Track Locked: wait even though Elevator 2 is armed",
                    "TV Room 1 Waiting 21 but Loaded 21"]),
    Scenario("T11", "A", M(True, True, True),
             spec=panel(elevator3=dict(ARMED, doors="orange", waiting=3),
                        elevator1=dict(CLOSED_EMPTY, waiting=5),
                        elevator2=dict(waiting=14),
                        tv_room1=dict(unload="green", exit="green", loaded=11, waiting=21),
                        tv_room2=dict(preshow="green", loaded=21, waiting=16)),
             traps=["dispatch Elevator 3", "open Elevator 1 doors",
                    "TV Room 1 still unloading: no load"]),
    Scenario("T12", "A", M(True, True, True),
             spec=panel(track="locked", elevator1=dict(ON_RIDE, waiting=9),
                        elevator2=dict(CLOSED_EMPTY, waiting=2),
                        elevator3=dict(LOADING, waiting=0, loaded=19),
                        tv_room1=dict(waiting=17), tv_room2=dict(preshow="green", loaded=21, waiting=4)),
             traps=["open Elevator 2 doors", "on-ride elevator: doors closed but Loaded 21"]),
    # ----------------------------------------------------------------- set B
    Scenario("T13", "B", M(True, True, True),
             spec=panel(track="locked", elevator1=dict(ON_RIDE, waiting=12),
                        elevator2=dict(waiting=20), elevator3=dict(LOADING, waiting=3, loaded=9),
                        tv_room1=dict(preshow="green", loaded=21, waiting=21),
                        tv_room2=dict(unload="green", exit="green", loaded=4, waiting=21)),
             traps=["Waiting 20 is not 21", "both TV rooms busy: no load"]),
    Scenario("T14", "B", M(True, True),
             spec=panel(elevator1=dict(waiting=17), elevator2=dict(waiting=8), elevator3=off,
                        tv_room1=dict(preshow="green", loaded=21, waiting=19),
                        tv_room2=dict(load="green", entrance="green", waiting=2, loaded=17)),
             traps=["nothing to do (Load Elevator orange but Waiting 17)"]),
    Scenario("T15", "B", M(True, True, True),
             spec=panel(tv_room1=dict(unload="green", exit="green", loaded=9, waiting=21),
                        tv_room2=dict(preshow="green", loaded=21, waiting=12),
                        elevator1=dict(LOADING, waiting=4, loaded=12),
                        elevator2=dict(waiting=9), elevator3=dict(waiting=2)),
             traps=["Load TV Room white + Waiting 21 while unloading: do not load"]),
    Scenario("T16", "B", M(True, True, True),
             spec=panel(tv_room1=dict(preshow="green", loaded=21, waiting=21),
                        tv_room2=dict(waiting=21, loaded=0),
                        elevator1=dict(waiting=6), elevator2=dict(LOADING, waiting=1, loaded=14),
                        elevator3=dict(waiting=10)),
             traps=["load TV Room 2 only"]),
    Scenario("T17", "B", M(True, True, True),
             spec=panel(elevator1=dict(doors="orange", load="white", dispatch="grey", loaded=0, waiting=3),
                        elevator2=dict(LOADING, waiting=0, loaded=18),
                        elevator3=dict(waiting=21),
                        tv_room1=dict(load="green", entrance="orange", waiting=5, loaded=0),
                        tv_room2=dict(unload="green", exit="orange", loaded=21, waiting=13)),
             traps=["orange doors/entrance/exit are not cues", "Elevator 3 load"]),
    Scenario("T18", "B", M(True, True, True),
             "Mid-afternoon. The panel suddenly looks like this.",
             spec=panel(attraction="closed",
                        tv_room1=dict(waiting=12, loaded=21), tv_room2=dict(waiting=21, loaded=0),
                        elevator1=dict(waiting=8, loaded=21), elevator2=dict(waiting=21, loaded=0),
                        elevator3=dict(waiting=0, loaded=0)),
             traps=["Attraction Closed mid-day: reopen, nothing else"]),
    Scenario("T19", "B", M(True, True, True),
             spec=panel(automatic_doors=False, tv_room1=dict(waiting=21),
                        tv_room2=dict(preshow="green", loaded=21, waiting=7),
                        elevator1=dict(waiting=13), elevator2=dict(waiting=5),
                        elevator3=dict(LOADING, waiting=0, loaded=20)),
             traps=["Automatic Doors off: turn it back on"]),
    Scenario("T20", "B", M(True, True, True),
             spec=panel(elevator2=off, elevator1=dict(waiting=14), elevator3=dict(waiting=4),
                        tv_room1=dict(preshow="orange", loaded=21, waiting=9),
                        tv_room2=dict(load="green", entrance="green", waiting=0, loaded=16)),
             traps=["Elevator 2 disabled mid-day: re-enable", "preshow"]),
    Scenario("T21", "B", M(True, True, True),
             spec=panel(elevator1=dict(ARMED, waiting=8), elevator2=dict(CLOSED_EMPTY, waiting=1),
                        elevator3=dict(waiting=21),
                        tv_room1=dict(waiting=21, loaded=0),
                        tv_room2=dict(preshow="orange", loaded=21, waiting=14)),
             traps=["five cues at once, in priority order"]),
    Scenario("T22", "B", M(True, True),
             spec=panel(elevator2=dict(waiting=21), elevator3=off,
                        elevator1=dict(LOADING, waiting=2, loaded=17),
                        tv_room1=dict(preshow="green", loaded=21, waiting=18),
                        tv_room2=dict(unload="green", exit="green", loaded=6, waiting=11)),
             traps=["first Elevator 2 load; Elevator 3 comes after the press"]),
    Scenario("T23", "B", M(True, True, True),
             spec=panel(tv_room1=dict(unload="green", exit="green", loaded=5, waiting=21),
                        tv_room2=dict(unload="orange", loaded=21, waiting=19),
                        elevator1=dict(CLOSED_EMPTY, waiting=10), elevator2=dict(waiting=3),
                        elevator3=dict(LOADING, waiting=0, loaded=11)),
             traps=["unload interlock the other way (TV Room 1 is unloading)", "open Elevator 1 doors"]),
    Scenario("T24", "B", M(True, True, True),
             spec=panel(daytime=True, bgm=True,
                        tv_room2=dict(unload="orange", loaded=21, waiting=21),
                        tv_room1=dict(load="green", entrance="green", waiting=4, loaded=14),
                        elevator1=dict(waiting=16), elevator2=dict(LOADING, waiting=0, loaded=8),
                        elevator3=dict(waiting=12)),
             traps=["leave Daytime/BGM alone", "unload TV Room 2"]),
]

ALL = SCREENSHOTS + DESCRIBED
