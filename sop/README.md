# Standard Operating Procedure: deliverable and evidence

| File | What it is |
| --- | --- |
| [`ToT-SOP.pdf`](ToT-SOP.pdf) | **The SOP**, as submitted. |
| [`ToT-SOP.docx`](ToT-SOP.docx) | The same document, editable in Word. **This is the master copy**: the team edits it by hand. |
| [`figures/`](figures) | The flowchart and the annotated panel (Figure 1, regenerate with `python -m sop.build.make_panel_overview`), as PNGs. |
| [`rules.py`](rules.py) | The SOP's steps as code, line for line. The answer key and the live test both come from here. |
| [`run_sop.py`](run_sop.py) | Plays the real game **by the SOP alone**, one press at a time, at a human pace. |
| [`verification/`](verification) | How the SOP was checked, and the results. See [`verification/RESULTS.md`](verification/RESULTS.md). |

## Rebuild the document

> The Word file has since been edited by hand, so `build.sh` no longer reproduces it.
> Use it to regenerate the figures (`node sop/build/render.js`), then paste them in.

```bash
sop/build.sh
```

Renders the two figures with Chromium (`sop/build/*.html`), builds the Word file
with docx-js (`sop/build/build_docx.js`, which holds all the wording), and converts
it to PDF with LibreOffice.

## Check the SOP still matches the 7822-point strategy

```bash
python -m sop.verification.crosscheck
```

Runs `main.play()` and the SOP rules on 36 situations (12 real screenshots, 24
described panels) and explains every difference. It exits non-zero if any
difference is not one of the six documented decisions (SOP Appendix A, D1–D6).

## Measure the SOP's own score on the real game

The game is not reachable from the cloud machine this was built on, so run this
on your own computer:

```bash
python -m sop.run_sop --pace 0.6
```

It waits for you to load the game, just like `main.py`, then presses only what
the SOP says, never faster than one press every `--pace` seconds. Compare its
final score with `python main.py`. If it scores close to 7822, the procedure
**as written** delivers the result, not just the bot.

## Test the SOP on independent readers

```bash
python -m sop.verification.make_testpack /some/empty/dir --sets A B
```

Writes what a cast member would get (the PDF, panel images, a scenario sheet)
into the folder, and the answer key into `verification/`. Give the folder to a
reader, collect their answers as JSON, and score them:

```bash
python -m sop.verification.score sop/verification/answer_key_AB.json sop/verification/results/<round>
```
