"""Create or update the Shac Genie space from databricks/genie/shac_space.json (D4).

Bundles can't hold Genie spaces yet, so this keeps the space rebuildable from the repo.
Uses the local Databricks CLI login. Run from the repo root:
    python databricks/scripts/genie_space.py [--profile free]
"""

import argparse
import json
import subprocess
import sys
import uuid
from pathlib import Path

CONFIG = Path(__file__).resolve().parents[1] / "genie" / "shac_space.json"
WAREHOUSE = "Serverless Starter Warehouse"


def cli(args, profile, body=None):
    cmd = ["databricks", *args, "-o", "json"]
    if profile:
        cmd += ["-p", profile]
    if body is not None:
        cmd += ["--json", json.dumps(body)]
    done = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
    if done.returncode != 0:
        raise RuntimeError(f"databricks {' '.join(args[:2])} failed: {done.stderr.strip()[:500]}")
    return json.loads(done.stdout) if done.stdout.strip() else {}


def new_id():
    return uuid.uuid4().hex


def lines(text):
    return text.splitlines(keepends=True)


def by_id(items):
    # The API rejects lists that aren't sorted by id.
    return sorted(items, key=lambda x: x["id"])


def serialized(cfg):
    samples = by_id([{"id": new_id(), "question": [q]} for q in cfg["sample_questions"]])
    return {
        "version": 2,
        "config": {"sample_questions": samples},
        "data_sources": {"tables": [{"identifier": t} for t in sorted(cfg["tables"])]},
        "instructions": {
            "text_instructions": [{"id": new_id(), "content": cfg["instructions"]}],
            "example_question_sqls": by_id(
                [
                    {"id": new_id(), "question": [e["question"]], "sql": lines(e["sql"])}
                    for e in cfg["example_sqls"]
                ]
            ),
        },
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--profile", default=None)
    a = ap.parse_args()
    cfg = json.loads(CONFIG.read_text(encoding="utf-8"))

    warehouses = cli(["warehouses", "list"], a.profile)
    warehouse_id = next(w["id"] for w in warehouses if w["name"] == WAREHOUSE)

    spaces = cli(["genie", "list-spaces"], a.profile).get("spaces", [])
    existing = next((s for s in spaces if s["title"] == cfg["title"]), None)
    body = {
        "warehouse_id": warehouse_id,
        "title": cfg["title"],
        "description": cfg["description"],
        "serialized_space": json.dumps(serialized(cfg)),
    }
    if existing:
        cli(["genie", "update-space", existing["space_id"]], a.profile, body)
        print(f"updated Genie space {existing['space_id']}")
    else:
        made = cli(["genie", "create-space"], a.profile, body)
        print(f"created Genie space {made.get('space_id')}")


if __name__ == "__main__":
    sys.exit(main())
