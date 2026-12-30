# Status

Where the project stands right now. Update this at the end of every working session. For what was decided and why, see [DECISIONS.md](DECISIONS.md); for the plan, see [PLAN.md](PLAN.md).

**Last updated:** 2026-12-29

## Current focus

**2026-12-29.** Leans by email (`docs/LEANS.md`): Owen's PC task now starts `cbbd-ingest` after its Torvik pull, `leans-export` follows each upload, and the private repo emails new leans through a GitHub issue. Before this, GitHub ran the ingest 5 to 10 hours late and 5 of the first 20 leans had tipped before the brief was saved. `cbbd-ingest` can now refresh games and lines twice in one day (2 more calls). Next: check the first week of emails arrive before tip.

**2026-12-28.** The compute pause came back twice more (12-21, then 12-25 to 12-28), each about 3-4 days after Owen's last workspace login, so the login link now looks real (still undocumented by Databricks). New `compute-alert` workflow (PR #102): when `season-export` or `leans-export` fails it checks compute; if paused it opens one `compute-paused` issue tagging Owen (GitHub emails him the login link), re-checks every 3 hours, and once compute is back runs `shac nightly`, reruns both exports and closes the issue. Recovery path tested live 2026-12-28 (#103); the paused path waits for the next real pause. Only manual step left: Owen logs in (every 2-3 days avoids the pause). Details: `docs/DATABRICKS.md`, "Compute pauses".

**2026-12-17.** Databricks compute stopped 2026-12-11 to 12-16 (no banner; the warehouse refused to start, the nightly trigger stopped evaluating, the watchdog was silent). It came back after Owen logged in to the workspace; the nightly job and `season-export` were run and caught up. Likely cause: Free Edition pauses compute when nobody logs in (unconfirmed). If it recurs, log in first. Roster continuity (`docs/CONTINUITY.md`) was run once on 2026-12-16 as written and failed (error 8.917 vs 8.913, -2.3 standard errors, worse in 2019, flat in 2020 and 2022), so the model stays at two inputs; 2017-18 box scores were pulled for it (PR #99, `--endpoints` option). New: daily leans (`docs/LEANS.md`), private, built 2026-12-17 (gap relative to spread size, revised the same day).

Earlier:

**Databricks phase, D3 (nightly): built 2026-11-23 on Free Edition (moved off a trial workspace the same day), plus a watchdog; 7-night count from 2026-11-24.** D0, D1 and D2 closed 2026-11-23 (D2 signed off by Owen, #85). (`docs/DATABRICKS.md`, approved 2026-11-23). Task 1.10 (ledger), G2 and G3 are on hold.

## Current gate

**G0 closed 2026-11-20 (Owen, #67).** The odds bar was met: 7 of 7 `ok` rows on each of 2026-11-17, 11-18 and 11-19 (UTC), with no `error` or `blocked` rows. Next for G0: the auditor review (task 0.5 re-check), which waited on this. Current gate is **G1, Foundation**.

Earlier gate history, kept for the record:

Gate check, 2026-11-16 (`data/status/odds_snapshot_log.csv`, UTC days):

| Day | `ok` rows | Of 7 slots |
| --- | --- | --- |
| 2026-11-11 | 7 | 7 |
| 2026-11-12 | 6 | 7 |
| 2026-11-13 | 5 | 7 |
| 2026-11-14 | 4 | 7 |
| 2026-11-15 | 4 | 7 |

What it found:

- **The old bar couldn't be met.** It asked for at least 8 `ok` rows a day, but the schedule has 7 slots. Owen set the new bar on 2026-11-16: at least 6 of 7 on 3 straight UTC days, counted from 2026-11-17 (PLAN.md).
- **GitHub's scheduler runs only 2 or 3 slots a day, often hours late.** For example, the 03:17 UTC slot has fired at about 08:00 UTC each day since 2026-11-13. Everything else came from the PC backup.
- **The PC backup stops on battery.** The `shac-sb-index schedule backup` task has "start only on AC power" and "stop if on battery" on, and no wake. It last ran 2026-11-16 03:11 local, and the log has only sparse rows since 2026-11-13. The Torvik task already has both battery options off. Fix: turn them off on the backup task too (Owen's PC).
- No `error` rows. Every run that started succeeded.
- **Fixes, 2026-11-16:** the backup task's battery settings are off. A Cloudflare Worker (`worker/`, PR #49) now starts each job at its slot, with GitHub's schedule and the PC backup kept as extra layers. The 3-day count starts again on 2026-11-17. The gate bar is now 6 of 7 slots a day for 3 days (Owen, 2026-11-16); earliest close is the end of 2026-11-19.
- **News collection:** Google News blocked GitHub runners (429/503) at 2026-11-16 01:26Z and 21:55Z; it worked from Owen's PC. The Worker retries a failed news run 15 minutes later on a fresh runner, up to 2 times (PR #50). If blocks continue, move the job to the PC.

## Running unattended

**Stopped 2026-11-23** (paused, not deleted; DECISIONS.md): odds snapshot, snapshot watch, Polymarket snapshot and history, both news jobs, the PC schedule backup, the daily audit routine. The Cloudflare Worker `shac-scheduler` cron is for Owen to turn off.

| Job | Where | Schedule | Check it |
| --- | --- | --- | --- |
| CBBD games, box scores and lines | GitHub Actions (`cbbd-ingest`) | Daily, 10:07 UTC | Actions tab, `cbbd-ingest` |
| Torvik daily snapshot | Owen's PC, Windows task | 5:00 AM Phoenix | `data/status/torvik_snapshot_log.csv`, and `%LOCALAPPDATA%\shac-sb-index\torvik-task.log` |
| Databricks upload (CBBD + team map) | GitHub Actions (`databricks-sync`) | After each `cbbd-ingest` run | Actions tab |
| Databricks upload (Torvik) | Owen's PC, inside the Torvik task | After each Torvik pull | `torvik-task.log` ("databricks sync") |
| Nightly job `shac nightly` | Databricks (file-arrival trigger) | When new raw files land | Databricks Jobs; failures email Owen |
| `site/season.json` export | GitHub Actions (`season-export`) | 21:40 and 03:40 UTC | `site/season.json` on main |
| Watchdog `shac watchdog` | Databricks (own schedule) | 03:00 UTC (8 PM Phoenix) | Emails Owen if no nightly success in 30 h or data is older than 48 h. Can't run while compute is paused |
| Daily leans brief | GitHub Actions (`leans-export`) | After each `databricks-sync`; 14:30 UTC as backup | `leans/latest.md` in the private data repo |
| Leans email | GitHub Actions in the private repo (`leans-email`) | When the brief changes | Issues labeled `leans` in the private repo |
| Compute-pause alert | GitHub Actions (`compute-alert`) | After a failed export; every 3 h while an alert is open | Open issues labeled `compute-paused` |

## Done

- **G0 build:** odds and Torvik snapshot jobs, status logs, watch alarm, CI (PRs #1–#2, #7).
- **Task 1.1:** CBBD raw backfill, 8 seasons, 496 calls (PRs #3, #5).
- **Task 1.5:** team-name map, 369 teams, 0 unmatched (PR #6). Extended in PR #18 to read the Time Machine files: 11 old Torvik names (for example "North Carolina St.", "IUPUI") mapped with season ranges, plus 9 new Odds API names from this season's snapshots.
- **Clean tables** in the private repo: games, results, player_box, cbbd_lines, odds_snapshots, closing_lines (PR #10), ratings_daily (PR #18), game_history (PR #19). Rebuild with `uv run python -m shac.tables.build --data-dir <private repo>`.
- **Polymarket collection** (PR #8), the G3 second market, with written permission.
- **Task 1.3, Torvik Time Machine backfill:** finished 2026-11-10 with Bart Torvik's OK. 1,185 daily ratings files (the day before each season's first game through its last, 2018-19 to 2025-26) plus 8 `super_sked` files, 0 blocks, 0 missing days. Re-running makes 0 requests. Manifest at `torvik/timemachine/manifest.csv` in the private repo (PRs #14, #15).
- **Task 1.4, Time Machine columns and timing** (PR #18, merged 2026-11-11). All 45 columns named; for two seasons they match the season-end CSV exactly (`docs/TORVIK.md`). The file dated D already counts D's games, late West Coast and Hawaii games included, so it is known at 06:00 Eastern on D+1. A game uses the latest file known before its tip. Rule 3 was tightened: the old Eastern-date reading would have leaked 52 late-night games. One early count remains in 90,423 team-games (an 11 a.m. game against a non-D-I team).
- **Task 1.6, `game_history` and the no-leakage tests** (PR #19, merged 2026-11-11 with Owen's OK). The `auditor` found no blockers; its three fixes are in (daily pulls never mixed, a real-data record-clock test, `status` moved to labels).
- **2026-27 CBBD games, daily** (PR #21, merged 2026-11-11). New `current` mode: settled windows once, plus a live `games`/`lines` window re-fetched daily at 10:07 UTC (also in the PC backup trigger). First run: 3 calls, 1,044 games from Nov 1 to Nov 20. Odds events now match 96% (100 of 104; 3 `swapped`, 1 `no_game`), and `closing_lines` has its first 55 `own_snapshots` and 55 `pinnacle` rows.
- **2026-27 Time Machine files** (PR #23, 2026-11-11): Oct 31 to Nov 10 fetched, so every 2026-27 game so far has ratings. Our daily 5 a.m. pulls match the Time Machine file for the day before to rounding error (`docs/TORVIK.md`). Re-run `uv run python -m shac.ingest.torvik_timemachine --data-dir ../shac-sb-index-data --seasons 2027` before going live to add the days since.
- **Task 1.7, baseline scorecard: built, not yet run on real data** (2026-11-11). The Torvik baseline and all six pre-registered metrics are DuckDB SQL in `sql/scorecard/`, with a runner (`shac.scorecard.run`) and tests on made-up games with hand-worked answers. Seven DECISIONS.md entries settle the gaps in the pre-registration; Owen approved the three that were choices. How to read it: `docs/SCORECARD.md`.
- **Task 1.8, margin model: built and fit; the comparison with the baseline waits for 1.2** (PR #30, merged 2026-11-11 with Owen's OK). Model v1 is the baseline's two parts with learned weights (slope about 1.01, home court about 3.4 points). Four extra inputs were tried on the train-only seasons against final scores; none passed the keep rule. So v1 sits very close to the Torvik baseline. Details: `docs/MODEL.md`.
- **Polymarket 2025-26 history backfill:** finished 2026-11-10. 21,983 calls over 10 runs, 0 errors, 21,906 price-history files. New games are picked up by the daily `polymarket-history` job.

## Design session, 2026-11-12 (the lead's last before Fable access ends 2026-11-16)

Specs written so Opus and Sonnet can build without making choices. Docs only; no real-data scorecard run, no number against a line. Owen approved all of them on 2026-11-12. #38 merged; #39 to #41 were stacked, and deleting their base branches closed #39 and #41, so items 2, 3 and 5 merged together in [#43](https://github.com/ohektner/shac-sb-index/pull/43).

| Work item | PR | What it is | Status |
| --- | --- | --- | --- |
| 1. Task 1.9 calibration gaps | [#38](https://github.com/ohektner/shac-sb-index/pull/38) | `docs/CALIBRATION.md` + DECISIONS entry | Merged (#38) |
| 2. Task 1.2 test and decision tree | [#39](https://github.com/ohektner/shac-sb-index/pull/39) | `docs/BACKTEST_CLOSE.md` + DECISIONS entry, committed before 1.2 has results | Merged (#43) |
| 3. Task 1.10 ledger and pricing spec | [#40](https://github.com/ohektner/shac-sb-index/pull/40) | `docs/LEDGER.md` + DECISIONS entry | Merged (#43) |
| 4. Leakage and soundness review | [#42](https://github.com/ohektner/shac-sb-index/pull/42) | `docs/REVIEW_2026-11-12.md`: 16 findings, nothing fixed | Merged with this update |
| 5a. Continuity candidate, design only | [#41](https://github.com/ohektner/shac-sb-index/pull/41) | `docs/CONTINUITY.md` + DECISIONS entry | Merged (#43); on hold |
| 5b. G2 design (extraction schema, labeling-guide check, task 2.5 method) | [#44](https://github.com/ohektner/shac-sb-index/pull/44) | `docs/EXTRACTION.md`, `docs/LABELING_GUIDE.md` (rewritten), `docs/PLAYER_IMPACT.md`, one new ledger column in `docs/LEDGER.md`, task 2.0 in PLAN.md | Merged (#44) |
| 5c. G3 design (line-movement model and its held-out test) | [#45](https://github.com/ohektner/shac-sb-index/pull/45) | `docs/LINE_MOVEMENT.md` | Merged (#45) |
| 6. Decisions and status for 5b and 5c | [#46](https://github.com/ohektner/shac-sb-index/pull/46) | Five DECISIONS.md entries and this page | Merged (#46) |

**G2 and G3 design (second session, 2026-11-12).** Docs only again; nothing was run and no number was compared with a line. Owen approved all of it on 2026-11-12 (#44, #45, #46). The points that matter for the builders:

- **The first labeling guide was not enough.** The first two days of collected headlines are mostly other sports, other leagues, previews and old stories. The rewrite shows the model and Owen a numbered list of each team's players, lets only a listed player be flagged, and fixes a stratified pick of 240 items (40 for writing the prompt, 200 for the score).
- **Reading accuracy is judged per item:** the model's set of (player, status) must equal the label's.
- **Task 2.5 adjusts for new absences only,** with one learned number (points per full-time player) and sit rates measured from our own flags. `questionable` adjusts nothing until 50 cases exist.
- **One ledger column was added** (`absence_adj`), because the columns can't change after the first row. Task 1.10 builds 23 columns, not 22.
- **News runs must move earlier** when extraction is built (13:07 and 20:17 UTC): today they start a few minutes after each pricing run would.
- **G3's held-out test** freezes its coefficients on or after 2027-02-01 and scores only games that tip after that.

**The `main` ruleset `protect-main` is active as of 2026-11-12** (checked through the GitHub API: enforcement `active`). It closes gap 2 in `docs/LEDGER.md`, section 6 (block force pushes and deletions on `main`). Scheduled jobs can still push straight to `main`.

Main review result: no leak in the backtest path. The one High finding is that the ledger's append-only test doesn't cover direct commits to `main`, which is how the ledger is written; the fix is in `docs/LEDGER.md`, section 6.

## In progress

- **Task 1.11, news collection** (PR #33, merged 2026-11-11). Google News is the primary source by Owen's decision (DECISIONS.md): twice a day, one search per team playing in the next 36 hours, headlines only, private repo. A 3-team test run on GitHub Actions worked (18 items), so it runs there; the first full run is the 14:53 UTC slot. Watch `data/status/news_log.csv` for `blocked` rows. Secondary source added (PR for task 1.11 step 4): team-site feeds for 312 of 365 teams (`data/team_sites.csv`, found 2026-11-11 via Wikidata + robots.txt checks), read daily at 20:13 UTC. 53 teams to review in `data/team_sites_review.csv` (46 with no Wikidata site; 7 with no usable feed, including Little Rock, whose robots.txt blocks feeds). Re-run `shac.news.team_sites` about monthly.

- **Scheduled jobs skip slots:** GitHub still skips some (on 2026-11-11 it missed the 13:17 UTC odds slot). The backup trigger started it at 13:53 UTC, once the PC woke. The backup only works while the PC is awake.

## Waiting on

| What | Waiting for | Blocks | Fallback |
| --- | --- | --- | --- |
| Availability report access | HD Intelligence's reply (email drafted 2026-11-11 to andy@hdintelligence.com, Owen sends) | Official reports for conference games | Google News headlines (task 1.11, running) |

## Next up

1. **G0 is closed and audited (2026-11-20).** The `auditor` review (task 0.5 re-check) found no blockers: no key, token or raw odds in the public repo, its history, PRs or sampled Actions logs; fetch stamps are real UTC and match the private files. One medium finding was fixed: `worker/.wrangler/cache/wrangler-account.json` (Cloudflare account id + Owen's email) was scrubbed from history (force push with Owen's OK, `protect-main` back on) and `.wrangler/` is ignored (#69). Old copies remain in GitHub's read-only PR refs (#49 and later); only GitHub Support can purge those. Left open by choice: the Worker's status page is public (rate-limit use only). PC tasks to watch: Torvik and Google News both failed on 2026-11-19 on a stale `index.lock` in the runner clone, and Google News hung on 2026-11-20.
2. **Task 1.2 is decided (2026-11-21): branch C, no paid month** (DECISIONS.md; issue #65). Draft Kings failed T4(a) at the one 200-game read (4 of 209). The backtest is scored against CBBD's line, labeled as an earlier line, not a close, with a note giving the Draft Kings check numbers; the scorecard run refreshes those numbers each time (`lines_note.md`). Backtest CLV is not reported. Bovada is dropped from the `cbbd` close (13 games in 2025-26 lose their close).
3. **Real-data scorecard, results in `scorecard/backtest/`. Task 1.8's exit check passes:** pooled distance to the close on 2023 to 2026 is margin model 1.989 vs Torvik baseline 2.006 (22,132 games, after the 2026-11-22 line checks; first run 2.014 vs 2.030), with the model ahead in every held-out season. Context: the close itself is about 0.2 points nearer the results than either (metric 3); against the spread both are 50.3% pooled (metric 4), below the 52.4% break-even. Backtest CLV is off (branch C).
4. **Task 1.9 (calibration and tiers): merged (#74, 2026-11-22) and run on real data.** Every stop check passes. The first run found CBBD lines on the wrong team, which made a fake 10–1 Pick record. Two line checks now drop those lines (DECISIONS.md 2026-11-22; 63 of 26,116 scored games). With them, the curve is nearly flat: slopes 0.001 to 0.008, Brier 0.2500, 1 Lean per predictor in four seasons and no Picks. Expect almost no calls live (Lean at about 20 points of edge). Task 1.8 still passes (1.989 vs 2.006). Published in `scorecard/backtest/` (#75, merged 2026-11-23).
4a. **Early line, archive and the G2 ceiling (2026-11-22/23; findings in `docs/FINDINGS.md`).**
   - **The early-line rule** (`docs/EARLY_LINE.md`, #76): a call is a game's first ledger row that reaches a tier, graded at that row's line; CLV is the headline.
   - **The bought Odds API archive:** 1,761 snapshots, 2022-23 to 2025-26 (#78, #79). Archive check 1 (coverage) failed on timing, and Owen proceeded.
   - **Verdict "no" for v1:** CLV from the night-before line is +0.015 (95% CI −0.002 to +0.031), and the curve slope is negative, so there are no calls in the backtest, nor live under the archive curve.
   - **The G2 perfect-knowledge ceiling** (`docs/PLAYER_IMPACT.md` section 9): "the line already prices it" (paired gain +0.014, CI −0.004 to +0.032). G2 is not built as specified.
   - **Write-up:** #80, plus a private case-study page (link in Claude Outputs, 2026-11-23_shac-case-study).
   - **Odds API:** cancel the paid month, then remove the local `ODDS_API_KEY` user variable.
5. **Task 1.10 (ledger and pricing jobs) follows `docs/LEDGER.md` (PR #43; amended by `docs/EARLY_LINE.md`, which adds an evening run and a two-day slate, with the call graded at the first row in a tier). On hold: v1 makes no calls, and Owen chose to write up the findings rather than build the live pipeline now.** It also needs task 1.9's parameters file. The ruleset on `main` that blocks force pushes and deletions is in place (`protect-main`, active 2026-11-12). If #44 is merged, the ledger has 23 columns (`absence_adj` is the last). The fixes from `docs/REVIEW_2026-11-12.md` are assigned to tasks there.
6. **G2 and G3 are specified, not built** (#44, #45, approved 2026-11-12). task 2.0 (daily box scores) is small and can be built any time; tasks 2.1 to 2.5 follow `docs/EXTRACTION.md`, `docs/LABELING_GUIDE.md` and `docs/PLAYER_IMPACT.md` once G1 is closed and about 30 days of news exist; G3 follows `docs/LINE_MOVEMENT.md` after task 1.10, and its coefficients are frozen on or after 2027-02-01. Builders make no choices: anything a spec doesn't cover goes to Owen.
7. **Before the first live pricing run (task 1.10):** top up the 2026-27 Time Machine files with `--seasons 2027` (from Owen's PC), then rebuild the tables. Also in PLAN.md, task 1.10.

## Notes for the next session

- Start Claude Code in `C:\Users\omhek\shac-sb-index` so `CLAUDE.md` loads.
- **The Torvik task missed 5 a.m. on 2026-11-11.** The PC was asleep, and "run when available" didn't catch it. It was run by hand at 7:33 a.m. Owen was given the command to let the task wake the PC (`WakeToRun`, plus wake timers allowed on AC power). If its `LastRunTime` is stale, check that first.
- **Leakage tests on real data:** after `shac.tables.build`, run `SHAC_DATA_DIR=../shac-sb-index-data uv run pytest tests/test_no_leakage.py`. CI runs only the synthetic half.
- **Local folders:**
  - `C:\Users\omhek\shac-sb-index` is the main checkout.
  - `C:\Users\omhek\shac-sb-index-data` is the private repo (raw data and built tables).
  - `C:\Users\omhek\shac-sb-index-runner` is used only by the Torvik task. Don't work in it.
  - `C:\Users\omhek\shac-sb-index-wt-*` folders are task worktrees (`-baseline` is task 1.7, merged; `-margin` is task 1.8). Safe to remove with `git worktree remove` once their branches are merged.
- Merge rules are in DECISIONS.md (2026-11-10): Claude merges docs, plumbing and data PRs when the PR's own check passes; Owen signs off on model, ledger and scorecard PRs.
- Free-tier budgets: The Odds API about 434 of 500 credits a month; CBBD 504 of 1,000 used in November.
