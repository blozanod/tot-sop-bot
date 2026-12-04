"""The written SOP, as code.

Every branch below is one numbered step of ``ToT-SOP.docx``, in the same order and
with the same conditions, so the document and this file can be checked against
each other line by line. It exists for three reasons:

1. **Answer key.** ``sop_actions()`` says which buttons the SOP calls for on any
   panel. The verification agents are scored against it.
2. **Cross-check.** ``sop/verification/crosscheck.py`` runs it beside the
   7822-point strategy in ``main.py`` on the same panels and lists every place
   the two differ, so each difference is a decision rather than an accident.
3. **Live test.** ``python -m sop.run_sop`` plays the game by these rules alone,
   one press at a time and at a human pace, so the score of the procedure *as
   written* can be measured on the real simulator.

Where the SOP differs from ``main.py`` it is because a person cannot do what the
bot does — press a button every 40 ms and let the game ignore the presses that
do not apply. The differences, all confirmed with the team:

* **Load TV Room** only when that room's Loaded reads 0. The game ignores the
  press while the room is busy; the bot simply pressed again every second.
* **Unload TV Room** never while the *other* room reads Unload Active. Both rooms
  cannot unload at once. ``main.py`` checks this for TV Room 2 only; the SOP
  applies it both ways, and TV Room 1 goes first if both are ready.
* **Dispatch** one elevator per Track Ready, lowest number first. The bot could
  press two in the same frame; the track locks after the first.
* **Attraction Closed** is dealt with before anything else.
* **Automatic Doors** is switched back on if it is ever off. ``main.py`` never
  touches it, so the whole strategy assumes it is on.
"""

from __future__ import annotations

from dataclasses import dataclass, field

#: How each button is named in the SOP: the unit, then the words on the button.
LABELS = {
    "control.attraction": "Attraction",
    "control.automatic_doors": "Automatic Doors",
    "tv_room1.enable": "TV Room 1 › TVR1 Disabled (enable)",
    "tv_room2.enable": "TV Room 2 › TVR2 Disabled (enable)",
    "elevator1.enable": "Elevator 1 › Elevator 1 Disabled (enable)",
    "elevator2.enable": "Elevator 2 › Elevator 2 Disabled (enable)",
    "elevator3.enable": "Elevator 3 › Elevator 3 Disabled (enable)",
}
for _i in (1, 2):
    LABELS[f"tv_room{_i}.load"] = f"TV Room {_i} › Load TV Room"
    LABELS[f"tv_room{_i}.unload"] = f"TV Room {_i} › Unload TV Room"
    LABELS[f"tv_room{_i}.preshow"] = f"TV Room {_i} › Start Preshow"
for _i in (1, 2, 3):
    LABELS[f"elevator{_i}.doors"] = f"Elevator {_i} › Doors"
    LABELS[f"elevator{_i}.load"] = f"Elevator {_i} › Load Elevator"
    LABELS[f"elevator{_i}.dispatch"] = f"Elevator {_i} › Dispatch Elevator"


@dataclass
class Memory:
    """The only things the operator has to remember: the start-up checklist.

    Each box is ticked the first time that unit is loaded, and stays ticked for
    the rest of the day. It decides when the next unit is switched on (SOP step S4).
    """

    tv_room1_loaded_once: bool = False
    elevator1_loaded_once: bool = False
    elevator2_loaded_once: bool = False

    def should_be_enabled(self) -> dict[str, bool]:
        return {
            "tv_room1": True,
            "elevator1": True,
            "tv_room2": self.tv_room1_loaded_once,
            "elevator2": self.elevator1_loaded_once,
            "elevator3": self.elevator2_loaded_once,
        }

    def record(self, key: str) -> None:
        """Tick the checklist after a press."""
        if key == "tv_room1.load":
            self.tv_room1_loaded_once = True
        elif key == "elevator1.load":
            self.elevator1_loaded_once = True
        elif key == "elevator2.load":
            self.elevator2_loaded_once = True


@dataclass(frozen=True)
class Action:
    key: str  #: the bot's name for the button, e.g. ``elevator2.dispatch``
    step: str  #: the SOP step that calls for it, e.g. ``L1``

    @property
    def label(self) -> str:
        return LABELS[self.key]


#: The order of the operating loop (SOP steps L0-L6). When several cues are live
#: at once, the operator handles them top to bottom.
PRIORITY = ("L0", "L1", "L2", "L3", "L4", "L5", "L6")


def sop_actions(game, memory: Memory) -> list[Action]:
    """Every press the SOP calls for on this panel, in the order to make them.

    ``game`` is anything with the ``tot.Game`` reading surface: a live game, a
    screenshot, or ``verification.fake.FakeGame``.
    """
    c = game.control

    # S1 / U2 — Attraction Closed: open it, and do nothing else until it reads
    # Attraction Active.
    if c.attraction_is_closed:
        return [Action("control.attraction", "S1")]

    acts: list[Action] = []

    # S2 / U4 — Automatic Doors must be green, checked once the attraction is
    # Active (while it is closed every button is grey, this one included). The
    # procedure never operates the TV-room Entrance and Exit doors itself.
    if not c.automatic_doors_on:
        acts.append(Action("control.automatic_doors", "S2"))

    # S3 / L0 — every unit that should be in service is switched on.
    units = {
        "tv_room1": game.tv_room1,
        "tv_room2": game.tv_room2,
        "elevator1": game.elevator1,
        "elevator2": game.elevator2,
        "elevator3": game.elevator3,
    }
    for name, wanted in memory.should_be_enabled().items():
        if wanted and not units[name].enabled:
            acts.append(Action(f"{name}.enable", "S3" if name.endswith("1") else "L0"))

    lifts = [game.elevator1, game.elevator2, game.elevator3]
    rooms = [game.tv_room1, game.tv_room2]

    # L1 — Dispatch: bright green Dispatch Elevator and Track Ready. One per
    # Track Ready, lowest number first.
    if game.track.is_ready:
        for lift in lifts:
            if lift.can_dispatch:
                acts.append(Action(f"{lift.prefix}.dispatch", "L1"))
                break

    # L2 — Start Preshow is orange.
    for room in rooms:
        if room.preshow_ready:
            acts.append(Action(f"{room.prefix}.preshow", "L2"))

    # L3 — Unload TV Room is orange, and the other room is not Unload Active.
    # If both are orange, TV Room 1 only.
    unloading_now = any(r.is_unloading for r in rooms)
    if not unloading_now:
        for room in rooms:
            if room.unload_ready:
                acts.append(Action(f"{room.prefix}.unload", "L3"))
                break

    # L4 — Load Elevator is orange and that elevator's Waiting reads 21. The
    # first press on Elevator 1 (2) is followed at once by switching on
    # Elevator 2 (3): the start-up checklist.
    for lift in lifts:
        if lift.can_load and lift.waiting_is_full:
            acts.append(Action(f"{lift.prefix}.load", "L4"))
            acts += _follow_on(game, memory, f"{lift.prefix}.load")

    # L5 — Doors Closed (white) and that elevator's Loaded is below 21.
    for lift in lifts:
        if lift.doors_are_closed and not lift.loaded_is_full:
            acts.append(Action(f"{lift.prefix}.doors", "L5"))

    # L6 — Load TV Room is white, Waiting reads 21 and Loaded reads 0.
    for room in rooms:
        if room.can_load and room.waiting_is_full and room.loaded_is_zero:
            acts.append(Action(f"{room.prefix}.load", "L6"))
            acts += _follow_on(game, memory, f"{room.prefix}.load")

    return acts


#: The start-up checklist: the first press of this load switches on that unit.
FOLLOW_ON = {"tv_room1.load": "tv_room2", "elevator1.load": "elevator2", "elevator2.load": "elevator3"}


def _follow_on(game, memory: Memory, load_key: str) -> list[Action]:
    unit = FOLLOW_ON.get(load_key)
    if unit is None or memory.should_be_enabled()[unit] or getattr(game, unit).enabled:
        return []
    return [Action(f"{unit}.enable", load_key.split(".")[0].startswith("tv") and "L6" or "L4")]


@dataclass
class Operator:
    """Plays by the SOP the way a person would: one press per look at the panel.

    A press the panel has not answered yet is skipped (``Game._click`` returns
    False), and the operator moves on to the next live cue rather than pressing
    the same button again.
    """

    memory: Memory = field(default_factory=Memory)
    log: list[Action] = field(default_factory=list)

    def step(self, game) -> Action | None:
        for act in sop_actions(game, self.memory):
            unit, _, button = act.key.partition(".")
            if _press(game, unit, button):
                self.memory.record(act.key)
                self.log.append(act)
                return act
        return None


def _press(game, unit: str, button: str) -> bool:
    if unit == "control":
        return {
            "attraction": game.control.toggle_attraction,
            "automatic_doors": game.control.toggle_automatic_doors,
        }[button]()
    obj = getattr(game, unit)
    return {
        "enable": obj.toggle_enabled,
        "load": obj.load,
        "unload": getattr(obj, "unload", None),
        "preshow": getattr(obj, "start_preshow", None),
        "doors": getattr(obj, "toggle_doors", None),
        "dispatch": getattr(obj, "dispatch", None),
    }[button]()
