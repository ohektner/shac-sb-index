"""Check whether Databricks compute will run a query (the compute-alert workflow).

Free Edition stops serving compute after a few days with no one logged in to the
workspace UI (seen 12-11, 12-21 and 12-25; not documented by Databricks). API calls
from GitHub don't count as activity. This runs `SELECT 1` on the SQL warehouse and
says which of three states it found:

    exit 0  compute OK
    exit 3  compute paused (the "log in to the workspace" case)
    exit 1  some other error

    python databricks/scripts/compute_check.py

Standard library only.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from export_season import query, warehouse_id  # noqa: E402

PAUSED_SIGNS = (
    "could not be processed by the warehouse",
    "cannot create the resource",
)


def main() -> int:
    try:
        query(warehouse_id(), "SELECT 1 AS ok")
    except (RuntimeError, SystemExit) as err:
        msg = str(err)
        print(msg)
        if any(sign in msg.lower() for sign in PAUSED_SIGNS):
            print("PAUSED")
            return 3
        return 1
    print("OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
