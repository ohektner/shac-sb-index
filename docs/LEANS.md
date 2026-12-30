# Daily leans

A short daily list of the games where the model and the line disagree most, kept for fun and
graded afterward. Owen asked for it on 2026-12-17: he wants the few games with a big gap, not
the whole slate. It is not a recommendation, and no money is involved. The model's published
result is unchanged: it does not beat the market.

## The rule (revised 2026-12-17, still before any lean had a result; set from the size of past gaps only)

- **Gap** = `abs(pred_margin + home_spread)`, in points. `pred_margin` is the model's home
  margin; `home_spread` is the line (negative = home favored).
- **Relative gap** = gap / `max(abs(home_spread), 10)`. The model's numbers run less extreme than
  the line on blowouts, so a flat 4 points picked mostly 25- to 43-point underdogs. Under a
  spread of 20, the gap is about 1.5 points whatever the spread; it grows only on blowouts. So
  a normal game needs about a 3.5-point gap, and a 40-point spread needs about 14.
- **Lean:** relative gap from 0.35 to under 0.55. **Pick:** 0.55 or more. In 2026 that is about 6
  Leans and 1 Pick a day out of 50-plus games, with a middle game spread of 4.5 points.
- **Side:** home if `pred_margin + home_spread > 0`, else away.
- **Which games:** not yet tipped, tipping today or tomorrow (Arizona time), with a clean line
  (the checks in DECISIONS 2026-11-22 already empty bad lines).
- **Locked once:** the first night a game reaches a tier it is logged with the line it was
  priced against, in `gold_lean_log` (append-only; a game gets one row). If the gap later
  shrinks or flips, the row stays. Four rows logged the same morning under the first rule (a
  flat 4 points) stay in the log; `gold_lean_results` and the brief leave out rows that do not
  meet the current rule.
- **Graded** at the locked line, in `gold_lean_results`: win, loss or push. The same games are
  also graded as always-home and always-favorite at that line, and the lean's points against
  the final line (CLV) are kept.

## How it runs

1. The `leans` task in the `shac nightly` job (`databricks/src/leans.py`) runs after `score`.
2. The `leans-export` workflow (after each data upload, once the nightly job has finished; a
   daily timer is the backup) runs
   `databricks/scripts/export_leans.py` and saves `leans/latest.md`, `latest.json` and `log.csv`
   into the PRIVATE data repo (`shac-sb-index-data`). The lines are CBBD's, so nothing from this
   ever goes in the public repo or the public site.
3. A phone agent (Claude Duet) reads `leans/latest.md` each morning.
4. **Email.** In the private repo, the `leans-email` workflow runs when `leans/latest.json`
   changes. If a lean that tips today hasn't been sent yet, it opens an issue that mentions
   Owen, and GitHub emails it. No new leans, no email. It adds no picks and changes no rule.

**Timing (2026-12-29).** Owen's PC task starts the CBBD ingest as soon as its Torvik pull is
done (5:00 a.m. Arizona, or when the PC wakes), so leans are ready about half an hour later.
GitHub's own schedule still runs the ingest later in the day, which picks up newer lines.

## Limits

- Lines come from the first CBBD pull that shows the gap, so check the current number.
- A day with no big enough gap has no leans, and no email.
- Expect about 50%, as in the backtests. This tracks it live; it is not an edge.
