"""Write the test pack the independent readers get, and the answer key they don't.

    python -m sop.verification.make_testpack OUTDIR --sets A [--sets B]

OUTDIR receives only what a cast member would have: ``SOP.pdf``, panel images,
and ``scenarios.md``. The answer key is written next to this file, never into
OUTDIR.
"""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import numpy as np
from PIL import Image

from sop.rules import Memory, sop_actions
from tot.geometry import build_layout

from .fake import FakeGame, describe
from .scenarios import ALL, Scenario

HERE = Path(__file__).resolve().parent
SOP_PDF = HERE.parent / "ToT-SOP.pdf"

#: How a reader names each button. Every button on the panel has a code, so the
#: list gives nothing away about which ones the SOP uses.
CODES = {
    "control.attraction": "ATTRACTION", "control.track": "TRACK",
    "control.automatic_doors": "AUTOMATIC-DOORS", "control.daytime": "DAYTIME",
    "control.show_fullscreen": "SHOW-FULLSCREEN", "control.ride_sfx": "RIDE-SFX",
    "control.tv_room_sound": "TV-ROOM-SOUND", "control.bgm": "BGM",
}
for i in (1, 2):
    for b, c in (("load", "LOAD"), ("unload", "UNLOAD"), ("entrance", "ENTRANCE"),
                 ("exit", "EXIT"), ("enable", "SWITCH"), ("preshow", "PRESHOW")):
        CODES[f"tv_room{i}.{b}"] = f"TVR{i}-{c}"
for i in (1, 2, 3):
    for b, c in (("enable", "SWITCH"), ("doors", "DOORS"), ("load", "LOAD"), ("dispatch", "DISPATCH")):
        CODES[f"elevator{i}.{b}"] = f"E{i}-{c}"

CODE_SHEET = """\
## Button codes

Answer with these codes. Every button on the panel has one.

| Code | Button |
|---|---|
| ATTRACTION | Attraction (reads Attraction Closed / Attraction Active) |
| TRACK | Track (reads Track Ready / Track Locked) |
| AUTOMATIC-DOORS, DAYTIME, SHOW-FULLSCREEN, RIDE-SFX, TV-ROOM-SOUND, BGM | the six RideControl toggles |
| TVR1-LOAD, TVR2-LOAD | Load TV Room |
| TVR1-UNLOAD, TVR2-UNLOAD | Unload TV Room |
| TVR1-ENTRANCE, TVR2-ENTRANCE | Entrance |
| TVR1-EXIT, TVR2-EXIT | Exit |
| TVR1-SWITCH, TVR2-SWITCH | the TVR1 / TVR2 Enabled-Disabled switch |
| TVR1-PRESHOW, TVR2-PRESHOW | Start Preshow |
| E1-SWITCH, E2-SWITCH, E3-SWITCH | the Elevator 1 / 2 / 3 Enabled-Disabled switch |
| E1-DOORS, E2-DOORS, E3-DOORS | Doors |
| E1-LOAD, E2-LOAD, E3-LOAD | Load Elevator |
| E1-DISPATCH, E2-DISPATCH, E3-DISPATCH | Dispatch Elevator |
"""


def panel_crop(src: Path, dst: Path) -> None:
    """Crop a full-window frame to the RideControl panel, framed like the others."""
    img = np.array(Image.open(src).convert("RGB"))
    if img.shape[:2] == (331, 962):
        shutil.copy(src, dst)
        return
    r = build_layout(img).region
    x0, y0 = max(r.x - 11, 0), max(r.y - 29, 0)
    Image.fromarray(img[y0 : y0 + 331, x0 : x0 + 962]).save(dst)


def checklist(m: Memory) -> str:
    tick = lambda b: "[x]" if b else "[ ]"  # noqa: E731
    return (f"{tick(m.tv_room1_loaded_once)} pressed Load TV Room on TV Room 1 at least once · "
            f"{tick(m.elevator1_loaded_once)} pressed Load Elevator on Elevator 1 at least once · "
            f"{tick(m.elevator2_loaded_once)} pressed Load Elevator on Elevator 2 at least once")


def answer(sc: Scenario) -> list[str]:
    if sc.image is not None:
        from tot import Game
        g = Game.from_image(str(sc.image))
    else:
        g = FakeGame(sc.spec)
    acts = sop_actions(g, Memory(**vars(sc.memory)))
    return [CODES[a.key] for a in acts] or ["WAIT"]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("outdir", type=Path)
    ap.add_argument("--sets", nargs="+", default=["A"])
    ap.add_argument("--key", type=Path, default=None)
    a = ap.parse_args()

    out: Path = a.outdir
    if out.exists():
        shutil.rmtree(out)
    (out / "images").mkdir(parents=True)
    shutil.copy(SOP_PDF, out / "SOP.pdf")

    chosen = [s for s in ALL if s.set in a.sets]
    lines = [
        "# Operating test",
        "",
        "You are a newly trained RideControl operator. You have the operating procedure, `SOP.pdf`,",
        "and nothing else. For each situation below, decide which buttons the SOP tells you to",
        "press **right now**, at this moment, on this panel.",
        "",
        "* List the buttons in the order you would press them, using the codes below.",
        "* If the SOP says to press nothing at this moment, answer `WAIT`.",
        "* The start-up checklist line says what you have already done earlier today.",
        "* Each situation is separate; nothing carries over from one to the next.",
        "* Include presses the SOP says to make straight after another press (for example a",
        "  checklist step). Do not include presses that would only become due once the panel",
        "  changes in response to your presses.",
        "",
        CODE_SHEET,
    ]
    key = {}
    for sc in chosen:
        lines += [f"## {sc.id}", "", f"Start-up checklist: {checklist(sc.memory)}"]
        if sc.note:
            lines.append(f"Note: {sc.note}")
        if sc.image is not None:
            dst = out / "images" / f"{sc.id}.png"
            panel_crop(sc.image, dst)
            lines += ["", f"Panel: see the image `images/{sc.id}.png`.", ""]
        else:
            lines += ["", "Panel (each button: [words on the button] colour):", "", "```", *describe(sc.spec), "```", ""]
        key[sc.id] = {"answer": answer(sc), "traps": sc.traps}
    (out / "scenarios.md").write_text("\n".join(lines))

    key_path = a.key or HERE / f"answer_key_{''.join(a.sets)}.json"
    key_path.write_text(json.dumps(key, indent=1))
    print(f"{len(chosen)} scenarios -> {out}\nanswer key -> {key_path}")


if __name__ == "__main__":
    main()
