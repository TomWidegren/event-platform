"""
Decide whether Event Platform Live monitoring should run.

The decision is based on the persistent Floorball match registry
and explicitly configured Golf event windows.

This module does not fetch external data, send notifications,
modify state or dispatch workflows.
"""

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo


STOCKHOLM = ZoneInfo("Europe/Stockholm")


def _as_stockholm(value, context):
    if not isinstance(value, str) or not value:
        raise ValueError(f"Missing timestamp: {context}")

    try:
        parsed = datetime.fromisoformat(
            value.replace("Z", "+00:00")
        )
    except ValueError as error:
        raise ValueError(
            f"Invalid timestamp for {context}: {value}"
        ) from error

    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=STOCKHOLM)

    return parsed.astimezone(STOCKHOLM)


def _now(now):
    if now is None:
        return datetime.now(STOCKHOLM)

    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("now must be timezone-aware")

    return now.astimezone(STOCKHOLM)


def _require_minutes(settings, name):
    value = settings.get(name)

    if type(value) is not int or value < 0:
        raise ValueError(
            f"{name} must be a non-negative integer"
        )

    return value


def _floorball_reasons(schedule, registry, now):
    floorball = schedule.get("floorball")

    if not isinstance(floorball, dict):
        raise ValueError("Missing Floorball dispatch settings")

    if floorball.get("enabled") is not True:
        return []

    activation_minutes = _require_minutes(
        floorball,
        "activation_minutes_before",
    )
    active_minutes = _require_minutes(
        floorball,
        "active_minutes_after_start",
    )

    if not isinstance(registry, dict):
        raise TypeError("Registry must be a dictionary")

    if registry.get("schema_version") != 1:
        raise ValueError("Unsupported registry schema version")

    matches = registry.get("matches")

    if not isinstance(matches, dict):
        raise ValueError("Registry matches must be a dictionary")

    active = []

    for match_key, match in matches.items():
        if not isinstance(match, dict):
            raise ValueError(
                f"Invalid registry match: {match_key}"
            )

        if match.get("monitoring_status") == "completed":
            continue

        if match.get("cancelled") is True:
            continue

        if match.get("postponed") is True:
            continue

        scheduled_value = match.get("scheduled_start")

        if not scheduled_value:
            continue

        scheduled_start = _as_stockholm(
            scheduled_value,
            f"Floorball match {match_key}",
        )

        active_from = scheduled_start - timedelta(
            minutes=activation_minutes
        )
        active_until = scheduled_start + timedelta(
            minutes=active_minutes
        )

        if active_from <= now <= active_until:
            active.append(
                (
                    scheduled_start,
                    str(match["match_id"]),
                )
            )

    active.sort()

    return [
        f"floorball:{match_id}"
        for _, match_id in active
    ]


def _golf_reasons(schedule, now):
    golf = schedule.get("golf")

    if not isinstance(golf, dict):
        raise ValueError("Missing Golf dispatch settings")

    if golf.get("enabled") is not True:
        return []

    windows = golf.get("event_windows")

    if not isinstance(windows, list):
        raise ValueError(
            "Golf event_windows must be a list"
        )

    active = []

    for index, window in enumerate(windows):
        if not isinstance(window, dict):
            raise ValueError(
                f"Invalid Golf event window: {index}"
            )

        window_id = window.get("id")

        if not isinstance(window_id, str) or not window_id:
            raise ValueError(
                f"Missing Golf event window id: {index}"
            )

        starts_at = _as_stockholm(
            window.get("starts_at"),
            f"Golf event window {window_id} start",
        )
        ends_at = _as_stockholm(
            window.get("ends_at"),
            f"Golf event window {window_id} end",
        )

        if ends_at < starts_at:
            raise ValueError(
                f"Golf event window ends before start: "
                f"{window_id}"
            )

        if starts_at <= now <= ends_at:
            active.append(window_id)

    return [
        f"golf:{window_id}"
        for window_id in sorted(active)
    ]


def decide_live_dispatch(schedule, registry, now=None):
    """
    Return whether the heavy Live workflow should be dispatched.

    Returns a dictionary with:
    - should_dispatch: bool
    - reasons: sorted list of active event-window identifiers
    """

    if not isinstance(schedule, dict):
        raise TypeError("Schedule must be a dictionary")

    if schedule.get("schema_version") != 1:
        raise ValueError("Unsupported dispatch schedule version")

    current_time = _now(now)

    reasons = _floorball_reasons(
        schedule,
        registry,
        current_time,
    )
    reasons.extend(
        _golf_reasons(
            schedule,
            current_time,
        )
    )

    return {
        "should_dispatch": bool(reasons),
        "reasons": reasons,
    }
