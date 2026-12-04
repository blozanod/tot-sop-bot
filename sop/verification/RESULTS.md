# Verification of SOP VESL-ToT-001

Two questions, checked separately:

1. **Is the SOP the strategy that scored 7822?** Checked by running the SOP's rules
   beside `main.play()` on the same panels.
2. **Can someone holding only the SOP follow it?** Checked by giving the PDF to
   independent readers (smaller AI models) and scoring their decisions.

The live game was not reachable from the machine this was built on, so neither
check plays the real simulator. That is the one check still to run; see
[What is not verified](#what-is-not-verified).

---

## 1. The SOP matches the 7822-point strategy

```bash
python -m sop.verification.crosscheck
```

`sop/rules.py` encodes every step of the SOP. The cross-check runs it and
`main.play()` on 36 situations: the 12 calibration screenshots and 24 described
panels covering all three elevators, both TV rooms and the unusual cases.

**12 of 36 are identical. The other 24 differ only by one of these documented
decisions, and 0 differences are unexplained:**

| | The SOP does this instead of what `main.py` does | Why |
|---|---|---|
| D1 | Load TV Room only when Loaded reads 0 | The game ignores the press while the room is busy (confirmed by the team). The bot re-pressed every second; a person can't. |
| D2 | Neither TV room unloads while the other is unloading; TV Room 1 first | Both rooms cannot unload at once (confirmed). `main.py` only checks it for TV Room 2. |
| D3 | One dispatch per Track Ready, lowest number first | The track locks after the first dispatch. |
| D4 | Attraction first; nothing else until it reads Active | Until then the TV room and elevator buttons are grey and cannot be used. |
| D5 | Automatic Doors switched back on if ever grey | `main.py` never touches it and depends on it being on. |
| D6 | One door rule for all three elevators | `main.py`'s Elevator 2 rule differs slightly from 1 and 3. |
| F | The next unit is switched on straight after its predecessor's first load | Not a real difference: `main.py` does it one frame (40 ms) later. |

## 2. Independent readers can follow it

Each reader was a fresh Claude Haiku agent (a smaller, less capable model) that
had read none of this work. It got only the PDF, a scenario sheet with button
codes, and panel images, in a folder outside the repository, and was told to read
nothing else. For each situation it listed the buttons the SOP says to press at
that moment. A situation is **correct only if the reader picked exactly the
key's buttons**: nothing missed, nothing extra.

The key comes from `sop/rules.py` (`answer_key_*.json`), so it is the SOP applied
mechanically, and section 1 ties it to the 7822 strategy.

| Round | Document | Readers | Situations | Correct | Score |
|---|---|---|---|---|---|
| 1 | first draft | 3 | 18 (set A) | 51 / 54 | 94% |
| 2 | revised after round 1 | 3 new | 36 (A + held-out B) | 104 / 108 | 96% |
| | *held-out set B only* | | 18 | 53 / 54 | 98% |
| 3 | near-final text | 3 new | 36 | 103 / 108 | 95% |

Per-reader answers are in [`results/`](results); per-round breakdowns in
[`results/round1.md`](results/round1.md), [`results/round2.md`](results/round2.md) and [`results/round3.md`](results/round3.md).

### What each round changed

**After round 1.** The three misses, and the readers' notes, found real faults:

* One reader pressed Automatic Doors at the start of the day, believing it grey
  (in the screenshot it is green). Had it been on, that press would have switched it
  **off**. Start-up now opens the attraction first (S1), presses nothing else until
  it reads Active, and only then checks Automatic Doors (S2).
* Re-enabling a unit lived only in Unusual situations, so one reader applied it in
  some panels and not others. It is now step **L0** at the top of every scan.
* "Only 0 and 21 matter" contradicted "Loaded below 21"; "grey = do not press"
  contradicted pressing grey Disabled switches; opening an empty elevator's doors
  read like a part-load. All reworded.
* The answer key itself was corrected: the SOP already said to switch on the next
  unit straight after a first load, and all three readers did. The key had not.

**After round 2.** No step changed. The notes were about wording: the checklist
now ticks the *load* ("TV Room 1 loaded") and L0 names which unit each tick
releases; "make every due press in one scan, units in number order"; "dispatch on
bright green even while the doors still read Doors Moving"; U4 carries the
"while Active" condition; U1 says how long to wait.

### The remaining misses in round 2

| Situation | Reader | What happened |
|---|---|---|
| S06 | D | Missed opening Elevator 1's doors (L5) alongside two other presses. |
| T07 | D | Loaded Elevator 1 for the first time but did not switch on Elevator 2 straight after. The round-2 checklist rewording targets this. |
| S10, S11 | E | Answered S10 as if Elevator 1 were on its ride and S11 as if it were ready, which is the two images swapped. The rule was applied correctly to the wrong picture. Round 3's prompt asks readers to double-check the image name. |

**After round 3.** Two readers scored 36/36. The third (H) read start-up step
S3 as a one-time step and so left a disabled Elevator 1 alone in five related
screenshots (S01–S05); everything else it got right. L0 now says TV Room 1 and
Elevator 1 stay in service "always, all day, not only at start-up", and defines
"has had its first load" as the ticked checklist box. The remaining round-3 notes
were wording: "Dispatch sits near the top" instead of "comes early", the toggles
row now mentions U12's undo, and 5.1 no longer claims every button is grey at
start of day.

Every situation was answered correctly by at least two of three readers in
every round. The final wording changes after round 3 have not been read by a
new reader.

---

## What is not verified

* **The SOP on the live simulator.** Run `python -m sop.run_sop --pace 0.6` on a
  machine that can reach the game and compare its score with `python main.py`.
  It presses only what the SOP says, one at a time, at a human pace. This is the
  strongest remaining check, and the only one that measures throughput.
* **Untested unusual situations.** U1–U4 and U8–U12 are engineering judgement,
  marked *Untested* in the SOP.
* **Mechanics the SOP relies on but no screenshot shows**: that Load Elevator turns
  orange when the doors are open (inferred from the change to `can_load` in the
  7822 commit), that elevator doors close by themselves when full (the bot never
  closes them and still scored 7822), and what Loaded reads once an elevator is
  back from its ride (the bot reopens doors whenever Loaded is not 21, and that
  worked).
* **Readers are AI models, not cast members.** They test whether the text is
  unambiguous enough to follow cold, not whether a person can keep up at one
  game-minute per second.
