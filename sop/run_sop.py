"""Play the real game by the written SOP alone, at a human pace.

    python -m sop.run_sop                 # one press every 0.6 s at most
    python -m sop.run_sop --pace 1.0      # a slower operator

This is not the 7822-point bot. It makes exactly the presses the SOP calls for,
one at a time, in the SOP's priority order, and never faster than ``--pace``
seconds apart. Its score is the score of the procedure as a cast member would
follow it. Compare it with ``python main.py``.

Like ``main.py`` it opens the page and waits: load the game and pick the mode
yourself, and it starts the moment the RideControl panel appears.
"""

from __future__ import annotations

import argparse
import time

from tot import DEFAULT_URL, Game, RuffleCrashed

from .rules import Operator


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--url", default=DEFAULT_URL)
    ap.add_argument(
        "--pace", type=float, default=0.6,
        help="minimum seconds between presses (a person: 0.5-1.0)",
    )
    args = ap.parse_args()

    op = Operator()
    game = Game.launch(
        url=args.url,
        headless=False,
        on_unknown="raise",
        min_click_interval=args.pace,
        reclick_after=2.0,
    )
    with game:
        print("Load the game and pick your mode. I start when I can see the panel.")
        if not game.wait_for_panel(timeout=600):
            print("No RideControl panel after 10 minutes - giving up.")
            return
        t0 = time.monotonic()
        try:
            while game.refresh():
                act = op.step(game)
                if act:
                    print(f"{time.monotonic() - t0:7.1f}s  SOP {act.step}  {act.label}")
        except RuffleCrashed as exc:
            print(f"\n{exc}\nReload the page and run again.")
        except KeyboardInterrupt:
            pass
        print(f"\n{len(op.log)} presses. Read the final score off the game screen.")


if __name__ == "__main__":
    main()
