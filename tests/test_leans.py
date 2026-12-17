"""Daily leans: the SQL (run in DuckDB on made-up games) and the brief text."""

import importlib.util
from datetime import UTC, datetime
from pathlib import Path

import duckdb
import pytest

ROOT = Path(__file__).resolve().parents[1] / "databricks"


def load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


leans = load("leans_job", ROOT / "src" / "leans.py")
export = load("export_leans_script", ROOT / "scripts" / "export_leans.py")


def spark_functions(con):
    """The Spark functions the SQL uses, as DuckDB macros, plus the shac schema."""
    con.execute("SET TimeZone='UTC'")
    con.execute("CREATE MACRO from_utc_timestamp(t, z) AS timezone(z, t)")
    con.execute("CREATE MACRO to_date(t) AS CAST(t AS DATE)")
    con.execute("ATTACH ':memory:' AS workspace")
    con.execute("CREATE SCHEMA workspace.shac")


def con_with(preds, games, lines):
    """DuckDB stand-in for the Databricks tables, same names (workspace.shac.*)."""
    con = duckdb.connect()
    spark_functions(con)
    con.execute(
        "CREATE TABLE workspace.shac.gold_live_predictions(game_id BIGINT, tip_at TIMESTAMPTZ,"
        " home_team_id INT, away_team_id INT, pred_margin DOUBLE, scored_at TIMESTAMPTZ,"
        " model_version INT)"
    )
    con.execute(
        "CREATE TABLE workspace.shac.gold_game_history(game_id BIGINT, status VARCHAR,"
        " cbbd_close_home_spread DOUBLE, home_margin DOUBLE)"
    )
    con.execute(
        "CREATE TABLE workspace.shac.silver_cbbd_lines(game_id BIGINT, fetched_at TIMESTAMPTZ)"
    )
    for row in preds:
        con.execute("INSERT INTO workspace.shac.gold_live_predictions VALUES (?,?,?,?,?,?,?)", row)
    for row in games:
        con.execute("INSERT INTO workspace.shac.gold_game_history VALUES (?,?,?,?)", row)
    for row in lines:
        con.execute("INSERT INTO workspace.shac.silver_cbbd_lines VALUES (?,?)", row)
    return con


NIGHT = datetime(2026, 12, 17, 12, 0, tzinfo=UTC)  # 5:00 a.m. Arizona on Dec 17


def tip(day, hour):
    return datetime(2026, 12, day, hour, 0, tzinfo=UTC)


def candidates(preds, games):
    lines = [(g[0], NIGHT) for g in games]
    con = con_with(preds, games, lines)
    sql = leans.CANDIDATES.format(
        ns="workspace.shac", lean=leans.LEAN_REL, pick=leans.PICK_REL, floor=leans.REL_FLOOR
    )
    return con.execute(sql).df().set_index("game_id")


def test_relative_gap_sides_and_tiers():
    # pred_margin is the home margin; the line is the home spread (negative = home favored).
    # Relative gap = abs(pred + line) / max(abs(line), 10). Lean from 0.35, Pick from 0.55.
    preds = [
        (1, tip(17, 23), 1, 2, 5.0, NIGHT, 1),  # edge +4, line -1: 0.40 (Lean home)
        (2, tip(17, 23), 3, 4, -3.0, NIGHT, 1),  # edge -12, line -9: 1.20 (Pick away)
        (3, tip(17, 23), 5, 6, 2.0, NIGHT, 1),  # edge 0.5: 0.05, too small
        (4, tip(17, 23), 7, 8, 10.0, NIGHT, 1),  # edge +11, line +1: 1.10 (Pick home)
        (5, tip(17, 23), 9, 10, 0.0, NIGHT, 1),  # edge -4.5, line -4.5: 0.45 (Lean away)
        (6, tip(17, 23), 1, 2, 30.0, NIGHT, 1),  # blowout: edge -10, line -40: 0.25, no
        (7, tip(17, 23), 1, 2, 25.0, NIGHT, 1),  # blowout: edge -15, line -40: 0.375 (Lean away)
        (8, tip(17, 23), 1, 2, 3.5, NIGHT, 1),  # edge +3.5, line 0: exactly 0.35 counts
        (9, tip(17, 23), 1, 2, 22.0, NIGHT, 1),  # edge -22, line -44: 0.5 (Lean away)
    ]
    games = [
        (1, "scheduled", -1.0, None),
        (2, "scheduled", -9.0, None),
        (3, "scheduled", -1.5, None),
        (4, "scheduled", 1.0, None),
        (5, "scheduled", -4.5, None),
        (6, "scheduled", -40.0, None),
        (7, "scheduled", -40.0, None),
        (8, "scheduled", 0.0, None),
        (9, "scheduled", -44.0, None),
    ]
    got = candidates(preds, games)
    assert sorted(got.index) == [1, 2, 4, 5, 7, 8, 9]
    assert got.loc[1, "side"] == "home" and got.loc[1, "tier"] == "Lean"
    assert got.loc[2, "side"] == "away" and got.loc[2, "tier"] == "Pick"
    assert got.loc[4, "side"] == "home" and got.loc[4, "tier"] == "Pick"
    assert got.loc[5, "side"] == "away" and got.loc[5, "tier"] == "Lean"
    assert got.loc[7, "side"] == "away" and got.loc[7, "tier"] == "Lean"
    assert got.loc[8, "side"] == "home" and got.loc[8, "tier"] == "Lean"
    assert got.loc[9, "tier"] == "Lean"


def test_filters_tipped_far_out_and_unlined_games():
    preds = [
        (1, tip(17, 23), 1, 2, 9.0, NIGHT, 1),  # fine
        (2, tip(17, 3), 1, 2, 9.0, tip(17, 12), 1),  # already tipped when scored
        (3, tip(19, 23), 1, 2, 9.0, NIGHT, 1),  # tips the day after tomorrow
        (4, tip(18, 23), 1, 2, 9.0, NIGHT, 1),  # tomorrow: fine
        (5, tip(17, 23), 1, 2, 9.0, NIGHT, 1),  # no line
        (6, tip(17, 23), 1, 2, 9.0, NIGHT, 1),  # not scheduled
    ]
    games = [
        (1, "scheduled", 0.0, None),
        (2, "scheduled", 0.0, None),
        (3, "scheduled", 0.0, None),
        (4, "scheduled", 0.0, None),
        (5, "scheduled", None, None),
        (6, "postponed", 0.0, None),
    ]
    assert sorted(candidates(preds, games).index) == [1, 4]


def graded(side, line, home_margin, final_line=None, edge=10.0, whole=False):
    con = duckdb.connect()
    spark_functions(con)
    con.execute(
        "CREATE TABLE workspace.shac.gold_lean_log(game_id BIGINT, tip_at TIMESTAMPTZ,"
        " tier VARCHAR, side VARCHAR, pred_margin DOUBLE, line_home_spread DOUBLE, edge DOUBLE)"
    )
    con.execute(
        "CREATE TABLE workspace.shac.gold_game_history(game_id BIGINT, home_margin DOUBLE,"
        " cbbd_close_home_spread DOUBLE)"
    )
    con.execute(
        "INSERT INTO workspace.shac.gold_lean_log VALUES (1, NULL, 'Lean', ?, 0, ?, ?)",
        [side, line, edge],
    )
    final = line if final_line is None else final_line
    con.execute(
        "INSERT INTO workspace.shac.gold_game_history VALUES (1, ?, ?)", [home_margin, final]
    )
    sql = leans.RESULTS.format(
        ns="workspace.shac", lean=leans.LEAN_REL, pick=leans.PICK_REL, floor=leans.REL_FLOOR
    )
    df = con.execute(sql).df()
    return df if whole else df.iloc[0]


def test_rows_logged_under_the_first_rule_are_left_out_of_results():
    # Logged 2026-12-17 under the flat 4-point rule: edge 4.3 on a 43.5-point line (0.10).
    assert graded("away", -43.5, 40, edge=-4.3, whole=True).empty
    # The same edge on a normal line qualifies and is a Lean (0.43).
    kept = graded("away", -3.5, 3, edge=-4.3, whole=True)
    assert list(kept["tier"]) == ["Lean"]
    # A big enough relative gap on a blowout line is a Pick: 25 / 40 = 0.625.
    assert list(graded("away", -40.0, 30, edge=-25.0, whole=True)["tier"]) == ["Pick"]


@pytest.mark.parametrize(
    ("side", "line", "margin", "lean", "home", "fav"),
    [
        ("home", -3.5, 4, "win", "win", "win"),  # home favored by 3.5, wins by 4: covers
        ("home", -3.5, 3, "loss", "loss", "loss"),
        ("away", -3.5, 3, "win", "loss", "loss"),  # away +3.5 covers a 3-point loss
        ("away", 2.0, -1, "loss", "win", "loss"),  # home dog +2 loses by 1: home covers
        ("home", -3.0, 3, "push", "push", "push"),
        ("home", 0.0, 5, "win", "win", None),  # pick'em: no favorite
    ],
)
def test_grading_at_the_locked_line(side, line, margin, lean, home, fav):
    row = graded(side, line, margin)
    assert row["lean_result"] == lean
    assert row["home_result"] == home
    assert (row["favorite_result"] if isinstance(row["favorite_result"], str) else None) == fav


def test_ungraded_until_played_and_clv_sign():
    assert graded("home", -3.5, None)["lean_result"] is None
    # Took home at -3.5; the line closed at -5: the locked line was 1.5 points better.
    assert graded("home", -3.5, 1, final_line=-5.0)["clv"] == pytest.approx(1.5)
    # Took away +3.5 (home -3.5); the line closed home -2 (away +2): 1.5 points better.
    assert graded("away", -3.5, 1, final_line=-2.0)["clv"] == pytest.approx(1.5)
    # Same pick, but the line closed home -5 (away +5): the locked number was 1.5 worse.
    assert graded("away", -3.5, 1, final_line=-5.0)["clv"] == pytest.approx(-1.5)


def row(**kw):
    base = {
        "game_id": "1",
        "tip_at": "2026-12-18T02:00:00.000Z",
        "tier": "Lean",
        "side": "away",
        "pred_margin": "1.0",
        "line_home_spread": "-4.0",
        "edge": "-3.0",
        "home_name": "Home U",
        "away_name": "Away U",
        "home_margin": None,
        "lean_result": None,
        "home_result": None,
        "favorite_result": None,
        "clv": None,
    }
    return base | kw


def test_brief_lists_by_arizona_day_and_grades():
    now = datetime(2026, 12, 17, 14, 30, tzinfo=UTC)  # 7:30 a.m. Arizona, Dec 17
    rows = [
        row(game_id="1"),  # Dec 17, 7:00 p.m. Arizona
        row(
            game_id="2",
            tip_at="2026-12-17T02:00:00.000Z",
            tier="Pick",
            edge="-7.0",
            home_margin="6",
            lean_result="loss",
            home_result="win",
            favorite_result="win",
            clv="0.5",
        ),  # Dec 16, 7:00 p.m. Arizona: yesterday
    ]
    text = export.brief(rows, now)
    assert "## Today (Thu Dec 17)" in text and "## Yesterday (Wed Dec 16)" in text
    today_block = text.split("## Tomorrow")[0].split("## Today")[1]
    assert "7:00 PM Lean: **Away U +4.0**" in today_block
    assert "Final: Home U by 6. **loss**." in text.split("## Yesterday")[1]
    assert "| Picks | 0-1 (0.0%) |" in text
    assert "| Always home, same games | 1-0 (100.0%) |" in text
    assert "Graded leans: 1 of 2 logged." in text
    assert "not recommendations" in text


def test_brief_with_no_leans_says_so():
    text = export.brief([], datetime(2026, 12, 17, 14, 30, tzinfo=UTC))
    assert text.count("No game has a big enough gap yet.") == 2
    assert "none graded yet" in text
