"""Write the daily leans brief from Databricks (docs/LEANS.md).

Run by the `leans-export` workflow into a checkout of the PRIVATE data repo. CBBD's terms
don't allow republishing its lines, so this never goes in the public repo.

    python databricks/scripts/export_leans.py --out-dir <data repo>/leans

Writes latest.md (what Owen's phone agent reads), latest.json and log.csv (every lean, in
the order logged). Standard library only.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from export_season import NS, query, warehouse_id  # noqa: E402

ARIZONA = timezone(timedelta(hours=-7))  # no daylight saving time
BREAK_EVEN = 0.524
NOTE = "Model leans, not recommendations. Research only; no money is involved."

SQL = f"""
SELECT r.game_id, r.tip_at, r.tier, r.side, r.pred_margin, r.line_home_spread, r.edge,
       r.gap_rel, l.line_fetched_at, l.scored_at, h.name AS home_name, a.name AS away_name,
       r.home_margin, r.lean_result, r.home_result, r.favorite_result, r.clv
FROM {NS}.gold_lean_results r
JOIN {NS}.gold_lean_log l USING (game_id)
JOIN {NS}.ref_teams h ON h.team_id = l.home_team_id
JOIN {NS}.ref_teams a ON a.team_id = l.away_team_id
ORDER BY r.tip_at, r.game_id
"""


def when(text: str | None) -> datetime | None:
    if not text:
        return None
    return datetime.fromisoformat(text.replace("Z", "+00:00")).astimezone(ARIZONA)


def clock(t: datetime) -> str:
    """7:05 PM (no leading zero, works on Windows and Linux)."""
    return f"{t.hour % 12 or 12}:{t:%M %p}"


def day_name(d) -> str:
    """Wed Dec 17."""
    return f"{d:%a %b} {d.day}"


def signed(x: float) -> str:
    return f"+{x:.1f}" if x > 0 else f"{x:.1f}"


def describe(row: dict) -> str:
    """One line: tip time, matchup, the side, its line, the model's number, the gap."""
    home, away = row["home_name"], row["away_name"]
    line, pred = float(row["line_home_spread"]), float(row["pred_margin"])
    if row["side"] == "home":
        team, team_line, team_model = home, line, -pred
    else:
        team, team_line, team_model = away, -line, pred
    tip = when(row["tip_at"])
    text = (
        f"- {clock(tip)} {row['tier']}: **{team} {signed(team_line)}** "
        f"({away} at {home}). Model has {team} {signed(team_model)}, "
        f"gap {abs(float(row['edge'])):.1f} points."
    )
    if row["lean_result"]:
        margin = float(row["home_margin"])
        winner = home if margin > 0 else away
        text += f" Final: {winner} by {abs(margin):.0f}. **{row['lean_result']}**."
    return text


def record(rows: list[dict], key: str) -> str:
    graded = [r[key] for r in rows if r.get(key)]
    wins, losses, pushes = (graded.count(x) for x in ("win", "loss", "push"))
    if wins + losses == 0:
        return "none graded yet"
    return (
        f"{wins}-{losses}" + (f"-{pushes}" if pushes else "") + f" ({wins / (wins + losses):.1%})"
    )


def brief(rows: list[dict], now: datetime) -> str:
    today = now.astimezone(ARIZONA).date()
    by_day = {}
    for r in rows:
        by_day.setdefault(when(r["tip_at"]).date(), []).append(r)
    lines = [
        "# Shac SB Index, a college basketball forecasting model: daily leans",
        "",
        f"Updated {day_name(now.astimezone(ARIZONA))}, {clock(now.astimezone(ARIZONA))} "
        f"Arizona time. {NOTE}",
        "The gap is how far the model is from the line, scaled to the size of the spread. "
        "Lean = a clear gap, Pick = a big one. Each game is logged once, the first night it "
        "reaches a tier, and graded against that line.",
        "",
    ]
    for label, day in (("Today", today), ("Tomorrow", today + timedelta(days=1))):
        todays = by_day.get(day, [])
        lines.append(f"## {label} ({day_name(day)})")
        lines += [describe(r) for r in todays] or ["- No game has a big enough gap yet."]
        lines.append("")
    yesterday = by_day.get(today - timedelta(days=1), [])
    lines.append(f"## Yesterday ({day_name(today - timedelta(days=1))})")
    lines += [describe(r) for r in yesterday] or ["- No leans."]
    lines += ["", "## Record against the line each lean was logged at (break-even 52.4%)", ""]
    lines += ["| Set | Record |", "| --- | --- |"]
    for name, subset in (
        ("All leans", rows),
        ("Picks", [r for r in rows if r["tier"] == "Pick"]),
        ("Leans", [r for r in rows if r["tier"] == "Lean"]),
    ):
        lines.append(f"| {name} | {record(subset, 'lean_result')} |")
    lines.append(f"| Always home, same games | {record(rows, 'home_result')} |")
    lines.append(f"| Always favorite, same games | {record(rows, 'favorite_result')} |")
    clvs = [float(r["clv"]) for r in rows if r.get("clv") not in (None, "")]
    if clvs:
        lines.append(f"| Average points vs the final line | {sum(clvs) / len(clvs):+.2f} |")
    lines += [
        "",
        f"Graded leans: {sum(1 for r in rows if r['lean_result'])} of {len(rows)} logged.",
    ]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out-dir", type=Path, required=True)
    args = parser.parse_args(argv)
    rows = query(warehouse_id(), SQL)
    now = datetime.now(UTC)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    (args.out_dir / "latest.md").write_text(brief(rows, now), encoding="utf-8")
    (args.out_dir / "latest.json").write_text(json.dumps(rows, indent=1) + "\n", encoding="utf-8")
    with (args.out_dir / "log.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]) if rows else ["game_id"])
        writer.writeheader()
        writer.writerows(rows)
    print(f"wrote {args.out_dir}: {len(rows)} leans logged")
    return 0


if __name__ == "__main__":
    sys.exit(main())
