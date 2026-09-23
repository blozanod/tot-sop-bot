"""The operating procedure, played by the bot.

    python main.py

The bot opens the page and then waits. **You** load the game and pick the mode —
it will not touch anything. The moment the RideControl panel appears on screen the
game has begun, ``wait_for_panel()`` returns, and the loop below starts.

``Procedure.play`` is ``docs/procedure.md`` in code. Every block is labelled with
the step it carries out (O1–O4, then 1–7), so the bot plays the document, and a
change to one should change the other.
"""

from __future__ import annotations

import time

from tot import DEFAULT_URL, Game, RuffleCrashed

# The Simulation Page only offers the Unlimited game. Point this at the TM Arcade
# URL when you want the timed, scored run.
URL = DEFAULT_URL

# --------------------------------------------------------------------------
# What is readable, in full.
#
# game.tv_room1 / game.tv_room2
#   States:  load_button unload_button entrance exit enable_button preshow
#   Booleans: can_load is_loading unload_ready is_unloading
#             entrance_is_closed/_moving/_open  exit_is_closed/_moving/_open
#             enabled preshow_ready preshow_running
#   Counters: waiting loaded                       -> Count.ZERO / FULL / OTHER
#             waiting_is_zero waiting_is_full loaded_is_zero loaded_is_full
#   Clicks:   load() unload() start_preshow() toggle_enabled()
#
# game.elevator1 / elevator2 / elevator3
#   States:   enable_button doors load_button dispatch_button
#   Booleans: enabled doors_are_closed/_moving/_open
#             can_load is_loading can_dispatch is_dispatched
#   Counters: waiting loaded (+ the four booleans, as above)
#   Clicks:   load() dispatch() toggle_enabled() toggle_doors()
#
# game.track       state is_ready is_locked           (read-only)
# game.control     attraction attraction_is_active/_closed
#                  front_waiting back_waiting front_queue_is_full back_queue_is_full
#                  automatic_doors daytime ride_sfx tv_room_sound bgm
#                  toggle_attraction() toggle_automatic_doors() toggle_daytime()
#                  toggle_show_fullscreen() toggle_ride_sfx()
#                  toggle_tv_room_sound() toggle_bgm()
# game             refresh() wait_until(pred, timeout) describe() panel_visible
#
# A counter only ever says ZERO, FULL (21) or OTHER. Those are the two numbers a
# decision turns on; every other value means "wait", and the bot does not spend a
# frame working out which one it is.
#
# All 27 clickable buttons: 8 across the TV rooms, 12 across the elevators,
# 7 on RideControl. Track and every counter are read-only.
# --------------------------------------------------------------------------


#: Step 7. How long an elevator's doors may stay open after loading before we
#: close them ourselves. Automatic Doors appears to close them on its own (frame
#: 09); this is long enough for that to start, so our press never lands on top of
#: it and reopens them.
DOOR_GRACE = 3.0

#: Step 1. After a dispatch, how long to wait for Track Locked before deciding
#: the press never reached the game.
TRACK_SETTLE = 2.0


class Procedure:
    """``docs/procedure.md``, step for step.

    Called once per frame. ``game`` has already been refreshed, so every property
    describes the same instant. Do not refresh in here.

    A step here may press on several frames running, because a frame is a picture
    of the past. The library stops that from being a problem: a button is not
    pressed again until its colour has changed in response (see ``Game._click``).
    The two timers below cover what that guard cannot, a press on a *different*
    button that the last one should have ruled out.
    """

    def __init__(self) -> None:
        self.dispatched_at: float | None = None
        self.doors_open_since: dict[int, float] = {}

    def play(self, game: Game) -> None:
        now = time.monotonic()
        control = game.control

        # -- Opening --------------------------------------------------------
        # O1: open first. Guests only arrive while it is open, and every TV room
        # and elevator button is grey until it is.
        if not control.attraction_is_active:
            control.toggle_attraction()
            return
        # O2: Automatic Doors on. Steps 3 and 4 rely on it to work the TV room doors.
        if not control.automatic_doors_on:
            control.toggle_automatic_doors()
        # O3, O4: every TV room and every elevator in service.
        for unit in (*game.tv_rooms.values(), *game.elevators.values()):
            if not unit.enabled:
                unit.toggle_enabled()

        # -- 1. Dispatch, one elevator at a time -----------------------------
        # Two elevators can both be armed while the track is free. Once one is
        # sent, the next frames may still show Track Ready, so hold off until
        # the track has locked, or TRACK_SETTLE says the press was lost.
        if self.dispatched_at is not None and (
            game.track.is_locked or now - self.dispatched_at > TRACK_SETTLE
        ):
            self.dispatched_at = None
        if self.dispatched_at is None and game.track.is_ready:
            for lift in game.elevators.values():
                if lift.can_dispatch and lift.doors_are_closed:
                    if lift.dispatch():
                        self.dispatched_at = now
                    break

        # -- 2, 3, 4. The TV rooms -------------------------------------------
        for room in game.tv_rooms.values():
            if room.preshow_ready:                                   # 2
                room.start_preshow()
            elif room.unload_ready:                                  # 3
                room.unload()
            elif (                                                   # 4
                room.can_load
                and room.entrance_is_closed
                and room.exit_is_closed
                and room.loaded_is_zero
                and room.waiting_is_full
            ):
                room.load()

        # -- 5, 6, 7. The elevators ------------------------------------------
        for lift in game.elevators.values():
            if (                                                     # 5
                lift.doors_are_closed
                and not lift.is_dispatched
                and lift.loaded_is_zero
                and lift.waiting_is_full
            ):
                lift.toggle_doors()
            elif lift.doors_are_open and lift.can_load:
                if lift.loaded_is_zero:                              # 6
                    lift.load()
                elif lift.loaded_is_full:                            # 7
                    since = self.doors_open_since.setdefault(lift.index, now)
                    if now - since >= DOOR_GRACE:
                        lift.toggle_doors()
                    continue
            self.doors_open_since.pop(lift.index, None)


def main() -> None:
    game = Game.launch(
        url=URL,
        headless=False,
        # "raise" stops the run on a fill we have not seen before. There is no
        # "guess" mode on purpose: a misread colour is a wrong decision.
        on_unknown="raise",
        # 0.0 lets the bot play as fast as it can. Set a floor (say 0.4) to find
        # out what the same strategy scores at human speed.
        min_click_interval=0.0,
        # How long a button may go unanswered before the bot tries pressing it
        # again. Set to 0 to press whenever your rules say to, and own the
        # consequences — see Game._click.
        reclick_after=1.0,
    )

    with game:
        print("Load the game and pick your mode. I start when I can see the panel.")
        if not game.wait_for_panel(timeout=600):
            print("No RideControl panel after 10 minutes — giving up.")
            print(game.backend.describe_page())
            return

        print(f"Panel found ({game.layout.region.w}x{game.layout.region.h} crop). Playing.")
        procedure = Procedure()
        try:
            while game.refresh():
                procedure.play(game)
        except RuffleCrashed as exc:
            print(f"\n{exc}\nReload the page and run again.")
        except KeyboardInterrupt:
            pass

        if not game.panel_visible:
            print("The panel went away — the game is over, or the emulator dropped it.")


if __name__ == "__main__":
    main()
