"""A panel described in words, readable through the same API as the real game.

``FakeGame(spec)`` answers every property ``tot.Game`` answers, so both the SOP
rules and ``main.play()`` can be run on a situation no screenshot shows: three
elevators in service, two dispatch buttons armed at once, Automatic Doors off.

``describe(spec)`` renders the same spec as the panel a cast member would see —
the words on each button and its colour — which is what the test agents get.
"""

from __future__ import annotations

from copy import deepcopy

from tot.components import Elevator, RideControl, Track, TVRoom
from tot.counters import Count
from tot.states import (
    AttractionState,
    DispatchState,
    DoorState,
    EnableState,
    LoadState,
    PreshowState,
    ToggleState,
    TrackState,
    UnloadState,
)

# colour word -> state, per button family
_LOAD = {"grey": LoadState.UNAVAILABLE, "white": LoadState.READY,
         "orange": LoadState.PROMPTED, "green": LoadState.LOADING}
_UNLOAD = {"grey": UnloadState.UNAVAILABLE, "white": UnloadState.IDLE,
           "orange": UnloadState.READY, "green": UnloadState.UNLOADING}
_DOOR = {"grey": DoorState.UNAVAILABLE, "white": DoorState.CLOSED,
         "orange": DoorState.MOVING, "green": DoorState.OPEN}
_PRESHOW = {"grey": PreshowState.UNAVAILABLE, "white": PreshowState.IDLE,
            "orange": PreshowState.READY, "green": PreshowState.RUNNING}
_DISPATCH = {"grey": DispatchState.UNAVAILABLE, "white": DispatchState.IDLE,
             "bright green": DispatchState.ARMED, "bright orange": DispatchState.IN_MOTION}

TV_IDLE = dict(load="white", unload="white", entrance="white", exit="white",
               preshow="white", waiting=0, loaded=0)
LIFT_IDLE = dict(doors="green", load="orange", dispatch="grey", waiting=0, loaded=0)
TOGGLES = dict(automatic_doors=True, daytime=False, show_fullscreen=False,
               ride_sfx=True, tv_room_sound=True, bgm=False)


def panel(**over) -> dict:
    """A full panel spec: every unit in service and idle, then ``over`` applied.

    A unit given as ``False`` is disabled (everything grey, counters at 0). A
    unit given as a dict is enabled with those fields overriding the idle ones.
    """
    spec = {
        "attraction": "active", "track": "ready",
        "front_waiting": 9, "back_waiting": 4, "visitor_counter": 312,
        **TOGGLES,
    }
    for i in (1, 2):
        spec[f"tv_room{i}"] = dict(TV_IDLE)
    for i in (1, 2, 3):
        spec[f"elevator{i}"] = dict(LIFT_IDLE)
    for k, v in over.items():
        if k.startswith(("tv_room", "elevator")):
            if v is False:
                spec[k] = False
            else:
                base = dict(TV_IDLE if k.startswith("tv") else LIFT_IDLE)
                base.update(v)
                spec[k] = base
        else:
            spec[k] = v
    return deepcopy(spec)


def _count(n: int) -> Count:
    return Count.ZERO if n == 0 else Count.FULL if n == 21 else Count.OTHER


class FakeGame:
    """Reads a spec through the real component classes. Clicks are recorded."""

    def __init__(self, spec: dict):
        self.spec = spec
        self.clicks: list[str] = []
        self._states: dict[str, object] = {}
        self._counts: dict[str, Count] = {}
        self._build()
        self.tv_rooms = {i: TVRoom(self, i) for i in (1, 2)}
        self.elevators = {i: Elevator(self, i) for i in (1, 2, 3)}
        self.tv_room1, self.tv_room2 = self.tv_rooms[1], self.tv_rooms[2]
        self.elevator1, self.elevator2, self.elevator3 = (self.elevators[i] for i in (1, 2, 3))
        self.control = RideControl(self)
        self.track = Track(self)

    def _build(self) -> None:
        s, st, ct = self.spec, self._states, self._counts
        closed = s["attraction"] == "closed"
        st["control.attraction"] = AttractionState.CLOSED if closed else AttractionState.ACTIVE
        st["control.track"] = TrackState.READY if s["track"] == "ready" else TrackState.LOCKED
        for t in TOGGLES:
            st[f"control.{t}"] = ToggleState.ON if s[t] else ToggleState.OFF
        for k in ("front_waiting", "back_waiting"):
            ct[f"control.{k}"] = _count(s[k])
        for i in (1, 2):
            p, u = f"tv_room{i}", s[f"tv_room{i}"]
            if u is False or closed:
                for b in ("load", "unload", "entrance", "exit", "preshow"):
                    st[f"{p}.{b}"] = {"load": LoadState, "unload": UnloadState,
                                      "entrance": DoorState, "exit": DoorState,
                                      "preshow": PreshowState}[b].UNAVAILABLE
                st[f"{p}.enable"] = EnableState.DISABLED
                ct[f"{p}.waiting"] = Count.ZERO if u is False else _count(u["waiting"])
                ct[f"{p}.loaded"] = Count.ZERO if u is False else _count(u["loaded"])
                continue
            st[f"{p}.load"] = _LOAD[u["load"]]
            st[f"{p}.unload"] = _UNLOAD[u["unload"]]
            st[f"{p}.entrance"] = _DOOR[u["entrance"]]
            st[f"{p}.exit"] = _DOOR[u["exit"]]
            st[f"{p}.preshow"] = _PRESHOW[u["preshow"]]
            st[f"{p}.enable"] = EnableState.ENABLED
            ct[f"{p}.waiting"], ct[f"{p}.loaded"] = _count(u["waiting"]), _count(u["loaded"])
        for i in (1, 2, 3):
            p, u = f"elevator{i}", s[f"elevator{i}"]
            if u is False or closed:
                st[f"{p}.enable"] = EnableState.DISABLED
                st[f"{p}.doors"] = DoorState.UNAVAILABLE
                st[f"{p}.load"] = LoadState.UNAVAILABLE
                st[f"{p}.dispatch"] = DispatchState.UNAVAILABLE
                ct[f"{p}.waiting"] = Count.ZERO if u is False else _count(u["waiting"])
                ct[f"{p}.loaded"] = Count.ZERO if u is False else _count(u["loaded"])
                continue
            st[f"{p}.enable"] = EnableState.ENABLED
            st[f"{p}.doors"] = _DOOR[u["doors"]]
            st[f"{p}.load"] = _LOAD[u["load"]]
            st[f"{p}.dispatch"] = _DISPATCH[u["dispatch"]]
            ct[f"{p}.waiting"], ct[f"{p}.loaded"] = _count(u["waiting"]), _count(u["loaded"])

    # the three methods the component classes call
    def _state(self, key: str):
        return self._states[key]

    def _count(self, key: str) -> Count:
        return self._counts[key]

    def _click(self, key: str) -> bool:
        self.clicks.append(key)
        return True


# ---------------------------------------------------------------------------
# What a cast member sees
# ---------------------------------------------------------------------------
def _btn(text: str, colour: str) -> str:
    return f"[{text}] {colour}"


def describe(spec: dict) -> list[str]:
    s = spec
    closed = s["attraction"] == "closed"
    on = lambda b: "green" if b else "grey"  # noqa: E731
    out = ["RideControl:"]
    out.append("  " + " | ".join([
        _btn("Attraction Closed", "light grey") if closed else _btn("Attraction Active", "white"),
        _btn("Track Ready", "green") if s["track"] == "ready" else _btn("Track Locked", "red"),
    ]))
    out.append("  " + " | ".join([
        _btn("Automatic Doors", on(s["automatic_doors"])),
        _btn("Daytime", on(s["daytime"])),
        _btn("Show Fullscreen", on(s["show_fullscreen"])),
    ]))
    out.append("  " + " | ".join([
        _btn("Ride SFX", on(s["ride_sfx"])),
        _btn("TV Room Sound", on(s["tv_room_sound"])),
        _btn("BGM Enabled", "green") if s["bgm"] else _btn("BGM Disabled", "grey"),
    ]))
    out.append(f"  Front Waiting {s['front_waiting']} · Back Waiting {s['back_waiting']}"
               f" · Visitor Counter {s['visitor_counter']}")

    for i in (1, 2):
        u = s[f"tv_room{i}"]
        off = u is False or closed
        w, l = (0, 0) if u is False else (u["waiting"], u["loaded"])
        out.append(f"TV Room {i} — Waiting {w}, Loaded {l}")
        if off:
            out.append(f"  {_btn('Load TV Room', 'grey')} | {_btn('Unload TV Room', 'grey')}")
            out.append(f"  {_btn('Entrance Closed', 'grey')} | {_btn('Exit Closed', 'grey')}")
            out.append(f"  {_btn(f'TVR{i} Disabled', 'grey')} | {_btn('Start Preshow', 'grey')}")
            continue
        unload = "Unload Active" if u["unload"] == "green" else "Unload TV Room"
        door = {"grey": "Closed", "white": "Closed", "orange": "Moving", "green": "Open"}
        preshow = "Preshow Active" if u["preshow"] == "green" else "Start Preshow"
        out.append(f"  {_btn('Load TV Room', u['load'])} | {_btn(unload, u['unload'])}")
        out.append(f"  {_btn('Entrance ' + door[u['entrance']], u['entrance'])} | "
                   f"{_btn('Exit ' + door[u['exit']], u['exit'])}")
        out.append(f"  {_btn(f'TVR{i} Enabled', 'green')} | {_btn(preshow, u['preshow'])}")

    for i in (1, 2, 3):
        u = s[f"elevator{i}"]
        off = u is False or closed
        w, l = (0, 0) if u is False else (u["waiting"], u["loaded"])
        out.append(f"Elevator {i} — Waiting {w}, Loaded {l}")
        if off:
            out.append(f"  {_btn(f'Elevator {i} Disabled', 'grey')} | {_btn('Doors Closed', 'grey')}")
            out.append(f"  {_btn('Load Elevator', 'grey')} | {_btn('Dispatch Elevator', 'grey')}")
            continue
        door = {"white": "Doors Closed", "orange": "Doors Moving", "green": "Doors Open"}[u["doors"]]
        load = "Loading Active" if u["load"] == "green" else "Load Elevator"
        out.append(f"  {_btn(f'Elevator {i} Enabled', 'green')} | {_btn(door, u['doors'])}")
        out.append(f"  {_btn(load, u['load'])} | {_btn('Dispatch Elevator', u['dispatch'])}")
    return out
