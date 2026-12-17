# Daily leans

A short daily list of the games where the model and the line disagree most, kept for fun and
graded afterward. Owen asked for it on 2026-12-17: he wants the few games with a big gap, not
the whole slate. It is not a recommendation, and no money is involved. The model's published
result is unchanged: it does not beat the market.

## The rule (fixed 2026-12-17, from the size of past gaps only; no results were looked at)

- **Gap** = `abs(pred_margin + home_spread)`, in points. `pred_margin` is the model's home
  margin; `home_spread` is the line (negative = home favored).
- **Lean:** gap from 4.0 to under 6.0. **Pick:** gap 6.0 or more. On winter days in the last
  four seasons that is about 6 games a day at 4 or more, and about 1 at 6 or more, out of 50-plus.
- **Side:** home if `pred_margin + home_spread > 0`, else away.
- **Which games:** not yet tipped, tipping today or tomorrow (Arizona time), with a clean line
  (the checks in DECISIONS 2026-11-22 already empty bad lines).
- **Locked once:** the first night a game reaches a tier it is logged with the line it was
  priced against, in `gold_lean_log` (append-only; a game gets one row). If the gap later
  shrinks or flips, the row stays.
- **Graded** at the locked line, in `gold_lean_results`: win, loss or push. The same games are
  also graded as always-home and always-favorite at that line, and the lean's points against
  the final line (CLV) are kept.

## How it runs

1. The `leans` task in the `shac nightly` job (`databricks/src/leans.py`) runs after `score`.
2. The `leans-export` workflow (7:30 a.m. Arizona, or by hand) runs
   `databricks/scripts/export_leans.py` and saves `leans/latest.md`, `latest.json` and `log.csv`
   into the PRIVATE data repo (`shac-sb-index-data`). The lines are CBBD's, so nothing from this
   ever goes in the public repo or the public site.
3. A phone agent (Claude Duet) reads `leans/latest.md` each morning.

## Limits

- Lines come from the one daily CBBD pull, so a lean uses that line, not a fresher one.
- A day with no 4-point gap has no leans.
- Expect about 50%, as in the backtests. This tracks it live; it is not an edge.
