"""Write panel_overview.html for Figure 1, with outlines placed from the panel itself.

    python -m sop.build.make_panel_overview [sop/build/panel.png]

The outlines are not typed in by hand. ``build_layout`` finds every button and
counter in the screenshot, and each outline is the union of the rectangles that
belong to its group, plus a margin for the group's title and labels. Swap the
screenshot and the outlines follow it.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image

from tot.geometry import build_layout

HERE = Path(__file__).resolve().parent

YELLOW, BLUE, RED, GREY = "#ffd400", "#4fc3f7", "#ff5c5c", "#bbbbbb"


#: The outline is drawn inside its box: 3 px of border, then at least 3 px of
#: clear space before any lettering or button.
BORDER, CLEAR = 3, 3


def boxes(png: Path) -> tuple[int, int, list[dict]]:
    img = np.array(Image.open(png).convert("RGB"))
    h, w = img.shape[:2]
    lay = build_layout(img)
    ox, oy = lay.region.x, lay.region.y
    rect = {k: (r.x + ox, r.y + oy, r.x + ox + r.w, r.y + oy + r.h)
            for k, r in {**lay.buttons, **lay.counters}.items()}
    # White and light-grey lettering: titles, "Waiting"/"Loaded", digits, frames.
    px = img.astype(int)
    ink = (px.min(2) > 165) & (px.max(2) - px.min(2) < 40)

    def ink_extent(x0, y0, x1, y1):
        """Bounding box of the lettering inside a search window, or None."""
        x0, y0 = max(x0, 0), max(y0, 0)
        ys, xs = np.nonzero(ink[y0:y1, x0:x1])
        if not len(xs):
            return None
        return x0 + xs.min(), y0 + ys.min(), x0 + xs.max() + 1, y0 + ys.max() + 1

    def grow(box, other):
        if other is None:
            return box
        return (min(box[0], other[0]), min(box[1], other[1]), max(box[2], other[2]), max(box[3], other[3]))

    def unit(prefix):
        """A TV room or elevator: its buttons, its counters, the labels beside the
        counters, and the title above the buttons."""
        keys = [k for k in rect if k.startswith(prefix + ".")]
        xs0, ys0, xs1, ys1 = zip(*(rect[k] for k in keys))
        box = (min(xs0), min(ys0), max(xs1), max(ys1))
        btn = [rect[k] for k in keys if k in lay.buttons]
        bx0 = min(r[0] for r in btn)
        # labels: the column left of the buttons, down to just below the group
        box = grow(box, ink_extent(box[0] - 14, box[1], bx0 - 2, box[3] + 20))
        # title: the strip above the first row of buttons
        top = min(r[1] for r in btn)
        box = grow(box, ink_extent(bx0, top - 30, max(r[2] for r in btn), top - 2))
        return box

    def pad(box, n=BORDER + CLEAR):
        return (box[0] - n, box[1] - n, box[2] + n, box[3] + n)

    def row(units):
        """Boxes for units side by side, sharing one top and one bottom edge."""
        bs = [pad(unit(u)) for u in units]
        y0, y1 = min(b[1] for b in bs), min(max(b[3] for b in bs), h + 1)
        return [(b[0], y0, b[2], y1) for b in bs]

    out = []
    for b in row(["tv_room1", "tv_room2"]):
        out.append(dict(n=1, c=YELLOW, b=b))
    for b in row(["elevator1", "elevator2", "elevator3"]):
        out.append(dict(n=2, c=YELLOW, b=b))
    # 3: the two counter boxes of TV Room 1 themselves, outlined tightly, so the
    #    outline never meets box 1 or the "Waiting" label between them.
    for k in ("tv_room1.waiting", "tv_room1.loaded"):
        out.append(dict(n=3, c=BLUE, dashed=True, badge=(k == "tv_room1.waiting"),
                        badge_at="right", b=pad(rect[k], 2)))
    # 4: Attraction and Track, with the frame the game draws around each.
    at = grow(rect["control.attraction"], rect["control.track"])
    out.append(dict(n=4, c=YELLOW, b=pad(grow(at, ink_extent(at[0] - 14, at[1] - 14, at[2] + 14, at[3] + 10)), BORDER + 1)))
    # 5: the six toggles.
    tg = [rect[k] for k in ("control.automatic_doors", "control.daytime", "control.show_fullscreen",
                            "control.ride_sfx", "control.tv_room_sound", "control.bgm")]
    out.append(dict(n=5, c=RED, b=pad((min(r[0] for r in tg), min(r[1] for r in tg),
                                       max(r[2] for r in tg), max(r[3] for r in tg)), BORDER + 6)))
    # 6: the queue counters, their labels, and the frame around them.
    q = [rect[k] for k in ("control.front_waiting", "control.back_waiting", "control.visitor_counter")]
    qb = (min(r[0] for r in q), min(r[1] for r in q), max(r[2] for r in q), max(r[3] for r in q))
    out.append(dict(n=6, c=GREY, b=pad(grow(qb, ink_extent(qb[0] - 14, qb[1] - 14, w, qb[3] + 14)), BORDER + 1)))
    return w, h, out


def html(png: Path, w: int, h: int, regions: list[dict]) -> str:
    divs = []
    for r in regions:
        x0, y0, x1, y1 = r["b"]
        style = "dashed" if r.get("dashed") else "solid"
        divs.append(f'<div class="r" style="left:{x0}px;top:{y0}px;width:{x1 - x0}px;'
                    f'height:{y1 - y0}px;border-color:{r["c"]};border-style:{style}"></div>')
        if not r.get("badge", True):
            continue
        bx = (x1 - 12) if r.get("badge_at") == "right" else (x0 - 12)
        divs.append(f'<div class="n" style="left:{bx}px;top:{y0 - 12}px;'
                    f'background:{r["c"]}">{r["n"]}</div>')
    return f"""<!DOCTYPE html>
<html><head><meta charset="utf-8">
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ font-family: Inter, "DejaVu Sans", sans-serif; background: #fff; width: {w + 88}px;
         padding: 16px 44px 10px; color: #1b1b1b; }}
  .wrap {{ position: relative; width: {w}px; height: {h}px; }}
  .wrap img {{ display: block; width: {w}px; height: {h}px; border-radius: 4px; }}
  .r {{ position: absolute; border-width: 3px; border-radius: 6px; }}
  .n {{ position: absolute; width: 24px; height: 24px; border-radius: 50%; color: #111;
        font: 800 14px/24px Inter, sans-serif; text-align: center; box-shadow: 0 0 0 2px #111; }}
  .key {{ display: grid; grid-template-columns: 1fr 1fr; gap: 7px 26px; margin-top: 16px;
          font-size: 14.5px; line-height: 1.35; }}
  .key div {{ display: flex; gap: 9px; align-items: flex-start; }}
  .key b.k {{ flex: none; width: 22px; height: 22px; border-radius: 50%; color: #111;
              font: 800 13px/22px Inter; text-align: center; box-shadow: 0 0 0 1.5px #111; margin-top: 1px; }}
</style></head>
<body>
<div class="wrap">
  <img src="{png.name}">
  {chr(10).join("  " + d for d in divs)}
</div>
<div class="key">
  <div><b class="k" style="background:{YELLOW}">1</b><span><b>TV Room 1 and TV Room 2.</b> Six buttons each: Load, Unload, Entrance, Exit, the TVR Enabled/Disabled switch, and Start Preshow.</span></div>
  <div><b class="k" style="background:{BLUE}">3</b><span><b>Waiting and Loaded counters</b>, beside every TV room and elevator. Guests queued for the unit, and guests inside it. Only <b>0</b> and <b>21</b> matter.</span></div>
  <div><b class="k" style="background:{YELLOW}">2</b><span><b>Elevator 1, 2 and 3.</b> Four buttons each: the Elevator Enabled/Disabled switch, Doors, Load Elevator, Dispatch Elevator.</span></div>
  <div><b class="k" style="background:{YELLOW}">4</b><span><b>Attraction</b> (opens the ride) and <b>Track</b> (Track Ready / Track Locked, an indicator).</span></div>
  <div><b class="k" style="background:{RED}">5</b><span><b>Six RideControl toggles. Leave them as found.</b> Automatic Doors must stay green.</span></div>
  <div><b class="k" style="background:{GREY}">6</b><span><b>Front Waiting, Back Waiting, Visitor Counter.</b> Information only; no step uses them.</span></div>
</div>
</body></html>
"""


def main() -> None:
    png = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "panel.png"
    w, h, regions = boxes(png)
    (HERE / "panel_overview.html").write_text(html(png, w, h, regions))
    for r in regions:
        print(r["n"], tuple(int(v) for v in r["b"]))
    print("lettering pixels under outlines:", check(png, regions))



def check(png: Path, regions: list[dict]) -> int:
    """Lettering pixels lying under any outline. Should be 0."""
    img = np.array(Image.open(png).convert("RGB")).astype(int)
    h, w = img.shape[:2]
    ink = (img.min(2) > 165) & (img.max(2) - img.min(2) < 40)
    bad = 0
    for r in regions:
        x0, y0, x1, y1 = (int(v) for v in r["b"])
        band = np.zeros_like(ink)
        band[max(y0, 0):min(y1, h), max(x0, 0):min(x1, w)] = True
        band[max(y0 + BORDER, 0):min(y1 - BORDER, h), max(x0 + BORDER, 0):min(x1 - BORDER, w)] = False
        n = int((band & ink).sum())
        bad += n
        if n:
            print(f"  box {r['n']} {(x0, y0, x1, y1)}: {n} lettering pixels under the outline")
    return bad


if __name__ == "__main__":
    main()
