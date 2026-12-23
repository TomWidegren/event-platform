"""
Event Platform - lightweight Live dispatch decision.

Reads local scheduling data and emits GitHub Actions outputs.

This script does not fetch external data, send notifications,
modify state or persist changes.
"""

import json
from pathlib import Path

from live_dispatch import decide_live_dispatch


SCHEDULE_FILE = Path("live_dispatch_schedule.json")
REGISTRY_FILE = Path("match_registry.json")


def _read_json(path):
    with Path(path).open("r", encoding="utf-8") as file:
        return json.load(file)


def main():
    schedule = _read_json(SCHEDULE_FILE)
    registry = _read_json(REGISTRY_FILE)

    decision = decide_live_dispatch(
        schedule,
        registry,
    )

    reasons = ",".join(decision["reasons"]) or "none"

    print(
        "should_dispatch="
        + str(decision["should_dispatch"]).lower()
    )
    print(f"reasons={reasons}")


if __name__ == "__main__":
    main()
