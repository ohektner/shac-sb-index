"""Daily leans: where the model and the line disagree by a lot (docs/LEANS.md).

A lean is the side of a game the model likes against the line, for games where the gap is
big. Owen asked for a short daily list instead of the whole slate. It is a record-keeping
and curiosity tool, not a recommendation, and it is never published: the lines are CBBD's.

Rules, fixed 2026-12-17 from the size of past gaps alone (no results were looked at):

- gap = abs(pred_margin + home_spread), in points. Relative gap = gap / max(abs(spread), 10).
  So a normal game needs about a 3.5-point gap, and a blowout needs a proportionally bigger
  one (the first rule, a flat 4 points, picked mostly 25- to 43-point underdogs).
  Lean: relative gap 0.35 to under 0.55. Pick: 0.55 or more.
- Only games tipping today or tomorrow (Arizona time), not tipped yet, with a clean line.
- The first night a game reaches a tier, it is logged with the line it was priced against
  and never edited. A game gets one row, ever, even if the gap later shrinks.
- Graded against that locked line. The record sits next to "always home" and "always
  favorite" on the same games, and CLV against the final line is kept.

Writes gold_lean_log (append-only) and rebuilds gold_lean_results. Arguments: catalog, schema.
"""

import sys

LEAN_REL = 0.35
PICK_REL = 0.55
REL_FLOOR = 10.0  # spreads smaller than this count as this big, so pick'em games aren't extreme

# New leans: not tipped, tips today or tomorrow in Arizona, clean line, gap big enough.
CANDIDATES = """
SELECT p.game_id, p.tip_at, p.home_team_id, p.away_team_id,
       p.pred_margin, g.cbbd_close_home_spread AS line_home_spread,
       pl.line_fetched_at, p.scored_at,
       p.pred_margin + g.cbbd_close_home_spread AS edge,
       CASE WHEN p.pred_margin + g.cbbd_close_home_spread > 0 THEN 'home' ELSE 'away' END AS side,
       CASE WHEN abs(p.pred_margin + g.cbbd_close_home_spread)
                 / greatest(abs(g.cbbd_close_home_spread), {floor}) >= {pick} THEN 'Pick'
            ELSE 'Lean' END AS tier,
       p.model_version
FROM {ns}.gold_live_predictions p
JOIN {ns}.gold_game_history g USING (game_id)
LEFT JOIN (SELECT game_id, max(fetched_at) AS line_fetched_at
           FROM {ns}.silver_cbbd_lines GROUP BY game_id) pl USING (game_id)
WHERE g.status = 'scheduled'
  AND p.tip_at > p.scored_at
  AND g.cbbd_close_home_spread IS NOT NULL
  AND abs(p.pred_margin + g.cbbd_close_home_spread)
      / greatest(abs(g.cbbd_close_home_spread), {floor}) >= {lean}
  AND to_date(from_utc_timestamp(p.tip_at, 'America/Phoenix'))
      <= to_date(from_utc_timestamp(p.scored_at, 'America/Phoenix')) + INTERVAL 1 DAY
"""

# One row per logged lean that meets the CURRENT rule (relative gap), graded. Rows logged
# under the first rule (a flat 4 points) stay in gold_lean_log but are left out here.
# Margin to cover is measured at the LOCKED line.
#   cover_margin > 0: the home side covers. A lean on the away side wins when it is < 0.
#   favorite: the side the line favors (none at pick'em).
#   clv: points the locked line beat the final line by, for the side taken.
RESULTS = """
SELECT * FROM (
  SELECT l.game_id, l.tip_at,
         CASE WHEN abs(l.edge) / greatest(abs(l.line_home_spread), {floor}) >= {pick}
              THEN 'Pick' ELSE 'Lean' END AS tier,
         abs(l.edge) / greatest(abs(l.line_home_spread), {floor}) AS gap_rel,
         l.side, l.pred_margin, l.line_home_spread, l.edge,
         g.home_margin, g.cbbd_close_home_spread AS final_home_spread,
         CASE WHEN g.home_margin IS NULL THEN NULL
              WHEN g.home_margin + l.line_home_spread = 0 THEN 'push'
              WHEN (g.home_margin + l.line_home_spread > 0) = (l.side = 'home') THEN 'win'
              ELSE 'loss' END AS lean_result,
         CASE WHEN g.home_margin IS NULL THEN NULL
              WHEN g.home_margin + l.line_home_spread = 0 THEN 'push'
              WHEN g.home_margin + l.line_home_spread > 0 THEN 'win' ELSE 'loss' END AS home_result,
         CASE WHEN g.home_margin IS NULL OR l.line_home_spread = 0 THEN NULL
              WHEN g.home_margin + l.line_home_spread = 0 THEN 'push'
              WHEN (g.home_margin + l.line_home_spread > 0) = (l.line_home_spread < 0) THEN 'win'
              ELSE 'loss' END AS favorite_result,
         CASE WHEN g.cbbd_close_home_spread IS NULL OR g.home_margin IS NULL THEN NULL
              WHEN l.side = 'home' THEN l.line_home_spread - g.cbbd_close_home_spread
              ELSE g.cbbd_close_home_spread - l.line_home_spread END AS clv
  FROM {ns}.gold_lean_log l
  JOIN {ns}.gold_game_history g USING (game_id)
) WHERE gap_rel >= {lean}
"""


def main(catalog: str, schema: str) -> None:
    from pyspark.sql import SparkSession

    spark = SparkSession.builder.getOrCreate()
    ns = f"{catalog}.{schema}"
    spark.sql(
        f"""
        CREATE TABLE IF NOT EXISTS {ns}.gold_lean_log (
          game_id BIGINT, tip_at TIMESTAMP, home_team_id INT, away_team_id INT,
          pred_margin DOUBLE, line_home_spread DOUBLE, line_fetched_at TIMESTAMP,
          scored_at TIMESTAMP, edge DOUBLE, side STRING, tier STRING, model_version INT
        ) COMMENT 'Append-only daily leans: first night a game reached a tier, with its line.'
        """
    )
    spark.sql(
        CANDIDATES.format(ns=ns, lean=LEAN_REL, pick=PICK_REL, floor=REL_FLOOR)
    ).createOrReplaceTempView("new_leans")
    spark.sql(
        f"""
        MERGE INTO {ns}.gold_lean_log AS log
        USING new_leans AS n ON log.game_id = n.game_id
        WHEN NOT MATCHED THEN INSERT *
        """
    )
    results = RESULTS.format(ns=ns, lean=LEAN_REL, pick=PICK_REL, floor=REL_FLOOR)
    spark.sql(f"CREATE OR REPLACE TABLE {ns}.gold_lean_results AS {results}")
    total = spark.table(f"{ns}.gold_lean_log").count()
    print(f"{spark.table('new_leans').count()} candidates tonight, {total} leans logged in all")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
