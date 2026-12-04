"""Score the readers' answers against the SOP answer key.

    python -m sop.verification.score KEY.json ROUND_DIR [--md OUT.md]

ROUND_DIR holds one ``<reader>.json`` per reader, each ``{"answers": {...}}``
exactly as the reader returned it. A situation counts as correct only if the
reader chose exactly the buttons the key does: nothing missed, nothing extra.
Order is reported but not scored, except that the first press must match when
the key has a Dispatch in it (L1 comes first).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def norm(xs: list[str]) -> list[str]:
    xs = [x.strip().upper() for x in xs]
    return [] if xs in ([], ["WAIT"]) else xs


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("key", type=Path)
    ap.add_argument("round_dir", type=Path)
    ap.add_argument("--md", type=Path)
    a = ap.parse_args()

    key = json.loads(a.key.read_text())
    readers = sorted(a.round_dir.glob("*.json"))
    rows, totals = [], {}
    misses: dict[str, list[str]] = {}
    for r in readers:
        ans = json.loads(r.read_text())["answers"]
        ok = 0
        for sid, k in key.items():
            want = norm(k["answer"])
            got = norm(ans.get(sid, ["(no answer)"]))
            missing = [x for x in want if x not in got]
            extra = [x for x in got if x not in want]
            order_bad = bool(want) and want[0].endswith("DISPATCH") and got[:1] != want[:1] and not missing
            good = not missing and not extra and not order_bad
            ok += good
            if not good:
                detail = []
                if missing:
                    detail.append("missed " + ", ".join(missing))
                if extra:
                    detail.append("extra " + ", ".join(extra))
                if order_bad:
                    detail.append("dispatch not first")
                misses.setdefault(sid, []).append(f"{r.stem}: {'; '.join(detail)}")
        totals[r.stem] = ok

    n = len(key)
    out = [f"# Results: {a.round_dir.name}", "",
           f"{len(readers)} readers × {n} situations. Correct = exactly the key's buttons.", "",
           "| Reader | Correct | Score |", "|---|---|---|"]
    for name, ok in totals.items():
        out.append(f"| {name} | {ok}/{n} | {100 * ok / n:.0f}% |")
    allok = sum(totals.values())
    out.append(f"| **All** | **{allok}/{n * len(readers)}** | **{100 * allok / (n * len(readers)):.0f}%** |")
    out += ["", "## Situations any reader got wrong", ""]
    if not misses:
        out.append("None.")
    for sid, lines in sorted(misses.items()):
        out.append(f"* **{sid}** (key: {', '.join(key[sid]['answer'])}; tests: {'; '.join(key[sid]['traps'])})")
        out += [f"  * {line}" for line in lines]
    text = "\n".join(out)
    print(text)
    if a.md:
        a.md.write_text(text + "\n")


if __name__ == "__main__":
    main()
