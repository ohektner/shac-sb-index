# Shac SB Index

*A college basketball forecasting model.*

Shac SB Index prices every D-I men's basketball game against the point spread and scores itself against the market, wins and losses. It's a portfolio project in data and AI. Research, not betting advice.

**Status (December 2026):** the research is done, and the answer is that v1 has no edge. This season runs as a live data platform on Databricks: a nightly job prices every game with the frozen model and keeps an out-of-sample scorecard. No picks are published.

## Findings

v1 (Torvik's ratings, rebuilt point-in-time with fitted weights) does not beat the market:
- **Against the closing line:** 50.3% against the spread over 22,132 backtest games, below the 52.4% break-even.
- **Against the night-before line, over four seasons of timed odds:** the line moved toward v1 by +0.015 points, about what a coin flip gets.
- **With perfect hindsight about which players would sit:** the planned availability adjustment adds +0.014 points, which is not measurable.

Each test's method and reading was committed before it ran. Details and limits: [docs/FINDINGS.md](docs/FINDINGS.md).

## The live season on Databricks

```mermaid
flowchart LR
    subgraph Sources
        CBBD[CollegeBasketballData<br/>games, scores, lines]
        TRK[Bart Torvik<br/>daily ratings]
    end

    PRIV[(Private data repo<br/>raw files, timestamped)]

    subgraph DBX[Databricks Free Edition]
        direction LR
        VOL[Landing volume] --> PIPE[Lakeflow pipeline<br/>bronze → silver → gold<br/>+ data checks]
        PIPE --> SCORE[Score<br/>v1 champion<br/>from MLflow]
        SCORE --> SEASON[Season scorecard<br/>vs. the close]
        WATCH[Watchdog<br/>8 PM daily]
    end

    CBBD -->|GitHub Action, daily| PRIV
    TRK -->|PC task, 5 AM| PRIV
    PRIV -->|sync new files| VOL
    SEASON --> DASH[Dashboard<br/>+ Genie space]
    SEASON -->|season.json| SITE[ohektner.github.io/shac]
    WATCH -.->|email if stale| OWNER((Owner))
```

- **Collection stays outside Databricks.** Free Edition limits outbound internet, so a GitHub Action pulls CBBD and a scheduled task pulls Torvik. Both save raw copies to a private repo, then upload only the new files.
- **A new file starts the nightly job.** The pipeline refreshes the bronze, silver and gold tables. Its expectations drop lines on the wrong team, catch unmapped team names and reject any rating dated after tip-off.
- **The model is frozen.** v1 and the four inputs that were tried and rejected are logged in MLflow. v1 is registered in Unity Catalog as `champion`, and every live call is logged before tip in an append-only table.
- **Two checks catch failures.** The nightly job fails if the data is more than 48 hours old. A separate watchdog on its own schedule emails if the nightly job hasn't passed in 30 hours, which covers the case where nothing arrives at all.
- **Everything is code.** A Databricks Asset Bundle in [`databricks/`](databricks/) defines the pipeline, jobs, model and dashboard, and `bundle deploy` rebuilds the workspace from scratch. If Databricks and the repo disagree, the repo wins.
- **Only derived numbers go public.** Free Edition dashboards need a login, so [`site/season.json`](site/season.json) is committed twice a day and charted at [ohektner.github.io/shac](https://ohektner.github.io/shac/).

Design, phases and exit checks: [docs/DATABRICKS.md](docs/DATABRICKS.md).

## How the model works

1. Scheduled jobs save raw copies of the lines and team ratings, each stamped with the time it was fetched.
2. A model predicts each game's margin from ratings as they stood before tip-off.
3. That number is compared with the line. Each game gets a Pick, a Lean or no call, based on how often edges of that size have actually covered. v1's calibration curve is nearly flat, so it makes almost no calls.
4. A scorecard compares the predictions with the closing line and the results.

## Docs

- [Findings](docs/FINDINGS.md): what v1 showed against the market, and how it was tested
- [Databricks](docs/DATABRICKS.md): the live-season platform, its data flow and limits
- [Architecture](docs/ARCHITECTURE.md): the research data flow, table schemas and the no-leakage rule
- [Status](docs/STATUS.md): where things stand right now
- [Plan](docs/PLAN.md): gates and tasks
- [Pre-registration](docs/PREREGISTRATION.md): how the model is judged, fixed before any results
- [Decision log](docs/DECISIONS.md): what was decided and why
- [Source verification](docs/VERIFIED.md): what was checked about each data source and its terms

## Data and credit

Lines come from The Odds API and CollegeBasketballData.com. Games and box scores come from CollegeBasketballData.com. Ratings come from Bart Torvik's T-Rank. Raw data from these sources is kept in a private repo and is not republished here.
