"""Run the SOP and the 7822-point bot side by side, on every scenario.

    python -m sop.verification.crosscheck

For each situation it prints what ``main.play()`` presses, what the SOP calls
for, and — for every difference — which documented decision explains it. A
difference that no decision explains is printed as UNEXPLAINED and the script
exits non-zero: that would mean the written procedure has drifted from the
strategy that scored 7822.
"""

from __future__ import annotations

import sys

import main as bot
from sop.rules import Memory, sop_actions
from tot import Game

from .fake import FakeGame
from .scenarios import ALL, Scenario

#: Why the SOP may differ from the bot. Each one was confirmed with the team or
#: follows from a person pressing once instead of every 40 ms.
REASONS = {
    "D1": "Load TV Room only when Loaded reads 0 (game ignores it while the room is busy)",
    "D2": "only one TV room unloads at a time; TV Room 1 first if both are ready",
    "D3": "one dispatch per Track Ready, lowest-numbered elevator first",
    "D4": "Attraction Closed: reopen it before anything else",
    "D5": "Automatic Doors off: switch it back on (the bot never touches it)",
    "D6": "Elevator 2 uses the same door rule as Elevators 1 and 3 (Loaded below 21)",
    "F": "not a difference: after a unit's first load the SOP switches the next unit on at once; main.py does it one frame (40 ms) later",
}


def load(sc: Scenario):
    if sc.image is not None:
        g = Game.from_image(str(sc.image), reclick_after=0)
        pressed: list[str] = []
        real = g._click
        g._click = lambda key: (pressed.append(key), real(key))[1]  # type: ignore[method-assign]
        return g, pressed
    g = FakeGame(sc.spec)
    return g, g.clicks


def bot_presses(sc: Scenario) -> list[str]:
    g, pressed = load(sc)
    bot.START_TVRM_2 = sc.memory.tv_room1_loaded_once
    bot.START_ELEVATOR_2 = sc.memory.elevator1_loaded_once
    bot.START_ELEVATOR_3 = sc.memory.elevator2_loaded_once
    bot.play(g)
    return list(dict.fromkeys(pressed))


def sop_presses(sc: Scenario) -> list[str]:
    g, _ = load(sc)
    return [a.key for a in sop_actions(g, Memory(**vars(sc.memory)))]


def explain(key: str, extra: bool, g, sop: list[str], bot_keys: list[str]) -> str | None:
    """Which decision accounts for ``key`` being pressed by only one side."""
    unit, _, button = key.partition(".")
    if g.control.attraction_is_closed:
        return "D4"
    if key == "control.automatic_doors" and not extra:
        return "D5"
    if not extra and button == "enable":
        firsts = {"tv_room2": "tv_room1.load", "elevator2": "elevator1.load", "elevator3": "elevator2.load"}
        if firsts.get(unit) in sop:
            return "F"
    if extra and unit.startswith("tv_room") and button == "load":
        if not getattr(g, unit).loaded_is_zero:
            return "D1"
    if extra and unit.startswith("tv_room") and button == "unload":
        return "D2"
    if extra and button == "dispatch":
        if sum(k.endswith(".dispatch") for k in bot_keys) > 1:
            return "D3"
    if unit == "elevator2" and button == "doors":
        return "D6"
    return None


def run() -> list[dict]:
    rows = []
    for sc in ALL:
        b, s = bot_presses(sc), sop_presses(sc)
        g, _ = load(sc)
        diffs = []
        for k in b:
            if k not in s:
                diffs.append(("bot only", k, explain(k, True, g, s, b)))
        for k in s:
            if k not in b:
                diffs.append(("SOP only", k, explain(k, False, g, s, b)))
        rows.append(dict(id=sc.id, set=sc.set, bot=b, sop=s, diffs=diffs))
    return rows


def main() -> int:
    rows = run()
    bad = 0
    for r in rows:
        print(f"{r['id']} [{r['set']}]  SOP: {', '.join(r['sop']) or 'WAIT'}")
        for side, k, why in r["diffs"]:
            tag = why or "UNEXPLAINED"
            bad += why is None
            print(f"       {side:8s} {k:26s} {tag}")
    same = sum(not r["diffs"] for r in rows)
    print(f"\n{same}/{len(rows)} scenarios identical to main.py; "
          f"{len(rows) - same} differ, {bad} difference(s) unexplained.")
    for k, v in REASONS.items():
        print(f"  {k}: {v}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
