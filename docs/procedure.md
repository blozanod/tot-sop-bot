# Operating procedure

How to run the RideControl panel so it serves as many guests as possible. It is
written for a person at the panel. `main.py` follows the same steps with the same
numbers, so a bot run is a run of this document, and the two can be compared.

**How sure is each step?** Everything here comes from the 12 calibration frames
in `assets/screenshots/`, plus one public walkthrough of the game's older
version. The live game has never been reachable from the machine this was
written on. Each rule carries one of three marks:

- **seen**: it happened in the frames, exactly as written
- **inferred**: it follows from the frames but was never directly observed
- **guess**: the best available reading, for the first live run to confirm or rule out

---

## On one card

1. Open the attraction. Switch on both TV rooms and all three elevators.
2. Then repeat until the day ends:
   - **Start Preshow or Unload TV Room turns orange: press it.** An orange
     *door* is only moving, so leave it alone.
   - **Dispatch** when it is bright green, the doors read *Closed* and Track is green. Send one elevator at a time.
   - **Load a TV room** when its Loaded shows 0 and its Waiting shows 21.
   - **Open an elevator's doors** when its Loaded shows 0 and its Waiting shows 21. Press **Load Elevator** once they are open.

The rest of this page explains why, and covers the exceptions.

---

## 1. What the job is

Guests follow one path, and each counter on the panel is a stop along it:

```
arrive ─► Front Waiting ─► TV Room n Waiting ─[Load TV Room]─► TV Room n Loaded
                                                                   │  [Start Preshow]
                                                                   │  [Unload TV Room]
                                                                   ▼
the drop ◄─[Dispatch]─ Elevator n Loaded ◄─[Load Elevator]─ Elevator n Waiting ◄─ Back Waiting
```

- **A counter never holds more than 21.** A TV room takes 21 and so does an
  elevator. *(seen)*
- **Guests arrive at about one per real second** while the attraction is open.
  *(seen: 0.6 to 1.1 per second between frames)*
- **Arrivals stop when Front Waiting reads 21.** The Visitor Counter froze twice
  in the recording, for 13 s and for 28 s, and Front Waiting read 21 both times.
  *(seen)* A guest who cannot join the queue is lost.
- **The Visitor Counter always equals the sum of all the other counters.**
  Guests are never created or dropped on the way. They only wait.
  *(seen: all 12 frames, see [`findings.md`](findings.md) §7)*
- **Only one elevator can be on the track.** Dispatching turns Track red
  (*Track Locked*). *(seen)* No other elevator can go until Track turns green
  again. *(inferred: there is only one Track light)*

In short, **keep guests moving so the front queue never fills, and never leave a
TV room or the track standing idle.**

### Where the recording lost time

The recording ran one TV room and one elevator. Over its last 96 seconds:

| | real seconds | cause |
| --- | --- | --- |
| Visitor Counter frozen, Front Waiting at 21 | at least 41 | arriving guests turned away |
| TV Room 1's **Start Preshow** orange and not pressed | 46 | a full room waiting for one click |

The second row is the lesson. While the elevator was being worked, TV Room 1 sat
full with its cue lit for 46 seconds (frames 06 to 11). The game clock runs at
about one game-minute per real second, so the room was idle for most of a game
hour.

### How fast things have to move

A rough estimate from the frame timestamps *(inferred)*:

- One TV room turns 21 guests around in about a minute: loading takes 15 s or
  less, the preshow 35 s or less, and unloading 15 to 20 s.
- 21 new guests arrive every 20 to 35 seconds.

So **one TV room cannot keep up, and two run perfectly only roughly match
arrivals.** The TV rooms are the bottleneck, unless an elevator ride takes more
than about 30 s, in which case the track is. Either way the rule is the same:
use every unit, and answer every cue as soon as it appears.

---

## 2. Reading the panel

| Colour | On a door button | On any other button |
| --- | --- | --- |
| **orange** | moving | **your cue: press it** |
| green | open | happening now, or switched on |
| white | closed | available, nothing to do yet |
| grey | — | unavailable, or switched off |

- **Dispatch Elevator** uses its own brighter colours: **bright green** means
  ready to send, and bright orange means out on the track.
- **Track** shows green *Track Ready* or red *Track Locked*.
- **Attraction**: read the word, *Closed* or *Active*. The two whites differ
  by only 20% brightness, which is easy to misjudge.
- **A white Load button does not mean the room is empty.** Load TV Room stays
  white while the room is full and waiting for its preshow (frame 02). Always
  check the Loaded number.

---

## 3. Opening, once, at 10:00

| # | Press | Until it reads | |
| --- | --- | --- | --- |
| **O1** | **Attraction Closed** | *Attraction Active* | seen |
| **O2** | **Automatic Doors**, but only if it is grey | green | seen: it was on in every frame, and it opens and closes the TV room doors for you |
| **O3** | **TVR1 Disabled** / **TVR2 Disabled** | *TVRn Enabled*, green | seen for TV Room 1 |
| **O4** | **Elevator 1 / 2 / 3 Disabled** | *Elevator n Enabled*, green | seen for Elevator 1 |

Open the attraction first, because guests arrive only while it is open. The
first 21 guests take about 20 seconds to arrive, which leaves time to switch
everything else on.

Leave **Daytime**, **Show Fullscreen** and the three sound buttons as they are.
Nothing links them to the guests.

---

## 4. The loop

Scan the panel in this order, over and over. Do the **first** step that applies,
then start again from the top. Each step is a single click, so the order only
matters when two cues light up at once. When that happens, the steps that start
the longest timers come first.

| # | When | Press | Then you see | |
| --- | --- | --- | --- | --- |
| **1** | an elevator's **Dispatch is bright green**, its Doors read *Closed*, and Track reads *Ready* | that elevator's **Dispatch Elevator**. One elevator only. | Dispatch turns bright orange, Track turns red | seen (frames 10 → 11) |
| **2** | a room's **Start Preshow is orange** | **Start Preshow** | *Preshow Active* | seen |
| **3** | a room's **Unload TV Room is orange** | **Unload TV Room** | *Unload Active* and *Exit Open*. Loaded counts down while Back Waiting counts up. | seen |
| **4** | a room's **Loaded shows 0** and **Waiting shows 21**, Load TV Room is white, and both doors read *Closed* | **Load TV Room** | Load turns green and *Entrance Moving* appears. Loaded climbs to 21, then Start Preshow turns orange. | seen |
| **5** | an elevator's **Loaded shows 0** and **Waiting shows 21**, its Doors read *Closed*, and it is not out on the track (Dispatch is not bright orange) | that elevator's **Doors** | *Doors Moving*, then *Doors Open* | seen (frames 06 → 08) |
| **6** | an elevator's Doors read *Open*, Load Elevator is white, and **Loaded shows 0** | **Load Elevator** | *Loading Active*. Loaded climbs to 21. | seen |
| **7** | an elevator's **Loaded shows 21**, Load Elevator is white again, and the doors have **still read *Open* after 3 seconds** | **Doors** | *Doors Moving*, then *Doors Closed*. Dispatch is already bright green, so step 1 follows. | guess, see below |

**After step 1, do not press another Dispatch until Track has turned red.** The
track takes only one elevator at a time.

### Why each condition is there

- **Load a TV room only when 21 are waiting (step 4).** A preshow almost
  certainly lasts as long for 5 guests as for 21, and the rooms are the
  bottleneck, so a short load wastes the empty places. Waiting refills to 21
  within seconds whenever Front Waiting has guests, so in practice the wait
  costs nothing. *(inferred)*
- **Open an elevator only when 21 are waiting (step 5).** The reason is the
  same: a part-full elevator still holds the only track for a whole ride.
  *(inferred)*
- **Wait for *Doors Closed* before dispatching (step 1).** Dispatch turns bright
  green as soon as loading finishes, while the doors are still closing (frame
  09). The one dispatch on record was pressed with the doors already shut
  (frame 10). It is unknown whether the game accepts an earlier press, and
  waiting costs only a few seconds. *(seen, and deliberately cautious)*
- **The 3-second wait in step 7.** After loading, the doors closed with no press
  visible in the recording (frame 09), probably because Automatic Doors closed
  them. If so, pressing Doors at the same moment could open them again. Give
  them 3 seconds and press only if they are still open. *(guess)*
- **One Dispatch at a time.** Two elevators can be bright green while the track
  is free. Press one and the track locks. *(inferred)*

---

## 5. When something looks wrong

| You see | Likely cause | Do this |
| --- | --- | --- |
| a button you pressed hasn't changed after 2 s | the click didn't register | press it again, **once** |
| Front Waiting at 21 and nothing orange anywhere | a TV room is idle between steps | check each room for step 4: Loaded 0 and Waiting 21 |
| an elevator shows Loaded 21 and bright green Dispatch, but nothing happens | its doors are still open, or Track is red | step 7, or wait for Track Ready |
| Track red for a long time | an elevator is on its ride | nothing: keep the TV rooms moving |
| the game area goes orange with an error message | the Flash emulator crashed | reload the page (see the [README](../README.md)) |

---

## 6. What is still unknown

These are listed by how much each answer would change this procedure.

1. **How the score is counted.** The score was 0 at 10:01, 148 at 10:35 and 211
   at 10:45, all before any elevator had run. Those readings fit *5 points per
   guest admitted plus 1 per guest loaded into a TV room* exactly (5 × 29 + 3 =
   148, 5 × 38 + 21 = 211). Two equations with two unknowns always have some
   solution, so treat this as a lead, not a rule. Still, whole-number
   coefficients are unlikely by chance. If the rule holds, **admitting guests is
   what scores**, and keeping Front Waiting below 21 is the whole game. Three more
   score readings, each taken with the Visitor Counter in view, would settle it.
2. **How long an elevator ride takes**, from Track turning red to turning green
   again. If it is under about 30 s the TV rooms are the bottleneck. If it is
   longer the track is, and step 1 matters more than anything else.
3. **Whether elevator doors move by themselves** when Automatic Doors is on. If
   they close by themselves, step 7 never fires and can be deleted. If they also
   open by themselves when 21 are waiting, step 5 can go too.
4. **Whether a preshow can start with fewer than 21.** This only matters near
   closing time.
5. **How many Back Waiting holds, and what happens when it fills.** Does Unload
   stall? This only matters if the elevators fall behind.
6. **When the day ends, and whether arrivals stop before then.** The timed game
   is presumed to run 10:00 to 22:00, about 12 real minutes.
7. **What Daytime does.** It was never switched on in the recording.

Everything else in this document was either seen in the frames or follows
directly from them.

---

*Sources: the calibration frames and the analysis in [`findings.md`](findings.md);
a public walkthrough of the older version of the game. That version names the
same steps differently: "Empty Queue" for Load TV Room, "Start TV" for Start
Preshow, "Empty Room" for Unload TV Room, "Board Elevator" for Load Elevator and
"Start Elevator" for Dispatch. It confirms the order: doors, then board, then
start.*
