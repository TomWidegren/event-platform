"""
Tests for lightweight Live dispatch decisions.

All tests use in-memory data and simulated timestamps.

No API calls, file writes, Git operations or notifications.
"""

import copy
import unittest
from datetime import datetime
from zoneinfo import ZoneInfo

from live_dispatch import decide_live_dispatch


STOCKHOLM = ZoneInfo("Europe/Stockholm")


class TestFloorballLiveDispatch(unittest.TestCase):

    def setUp(self):
        self.schedule = {
            "schema_version": 1,
            "floorball": {
                "enabled": True,
                "activation_minutes_before": 15,
                "active_minutes_after_start": 180,
            },
            "golf": {
                "enabled": False,
                "event_windows": [],
            },
        }

        self.registry = {
            "schema_version": 1,
            "matches": {
                "1750707": {
                    "match_id": 1750707,
                    "scheduled_start": "2026-10-23T19:45:00",
                    "cancelled": False,
                    "postponed": False,
                    "monitoring_status": "scheduled",
                },
            },
        }

    def at(self, year, month, day, hour, minute):
        return datetime(
            year,
            month,
            day,
            hour,
            minute,
            tzinfo=STOCKHOLM,
        )

    def decision(self, now, schedule=None, registry=None):
        return decide_live_dispatch(
            schedule or self.schedule,
            registry or self.registry,
            now=now,
        )

    def test_floorball_dispatches_at_activation_time(self):
        decision = self.decision(
            self.at(2026, 10, 23, 19, 30)
        )

        self.assertTrue(decision["should_dispatch"])
        self.assertEqual(
            decision["reasons"],
            ["floorball:1750707"],
        )

    def test_floorball_does_not_dispatch_before_window(self):
        decision = self.decision(
            self.at(2026, 10, 23, 19, 29)
        )

        self.assertFalse(decision["should_dispatch"])
        self.assertEqual(decision["reasons"], [])

    def test_floorball_dispatches_until_window_end(self):
        decision = self.decision(
            self.at(2026, 10, 23, 22, 45)
        )

        self.assertTrue(decision["should_dispatch"])

    def test_floorball_does_not_dispatch_after_window_end(self):
        decision = self.decision(
            self.at(2026, 10, 23, 22, 46)
        )

        self.assertFalse(decision["should_dispatch"])

    def test_completed_cancelled_and_postponed_excluded(self):
        for field, value in (
            ("monitoring_status", "completed"),
            ("cancelled", True),
            ("postponed", True),
        ):
            registry = copy.deepcopy(self.registry)
            registry["matches"]["1750707"][field] = value

            decision = self.decision(
                self.at(2026, 10, 23, 19, 45),
                registry=registry,
            )

            self.assertFalse(
                decision["should_dispatch"],
                field,
            )

    def test_overdue_unresolved_match_does_not_dispatch(self):
        decision = self.decision(
            self.at(2026, 10, 24, 12, 0)
        )

        self.assertFalse(decision["should_dispatch"])

    def test_multiple_active_matches_listed(self):
        registry = copy.deepcopy(self.registry)
        registry["matches"]["1703577"] = {
            "match_id": 1703577,
            "scheduled_start": "2026-10-23T19:45:00",
            "cancelled": False,
            "postponed": False,
            "monitoring_status": "scheduled",
        }

        decision = self.decision(
            self.at(2026, 10, 23, 19, 45),
            registry=registry,
        )

        self.assertEqual(
            decision["reasons"],
            [
                "floorball:1703577",
                "floorball:1750707",
            ],
        )

    def test_golf_is_paused_when_disabled(self):
        schedule = copy.deepcopy(self.schedule)
        schedule["floorball"]["enabled"] = False
        schedule["golf"]["event_windows"] = [
            {
                "id": "winter-test",
                "starts_at": "2026-10-23T19:00:00",
                "ends_at": "2026-10-23T21:00:00",
            },
        ]

        decision = self.decision(
            self.at(2026, 10, 23, 20, 0),
            schedule=schedule,
        )

        self.assertFalse(decision["should_dispatch"])

    def test_golf_dispatches_inside_enabled_window(self):
        schedule = copy.deepcopy(self.schedule)
        schedule["floorball"]["enabled"] = False
        schedule["golf"] = {
            "enabled": True,
            "event_windows": [
                {
                    "id": "winter-test",
                    "starts_at": "2026-10-23T19:00:00",
                    "ends_at": "2026-10-23T21:00:00",
                },
            ],
        }

        decision = self.decision(
            self.at(2026, 10, 23, 20, 0),
            schedule=schedule,
        )

        self.assertTrue(decision["should_dispatch"])
        self.assertEqual(
            decision["reasons"],
            ["golf:winter-test"],
        )

    def test_original_inputs_not_modified(self):
        schedule = copy.deepcopy(self.schedule)
        registry = copy.deepcopy(self.registry)

        self.decision(
            self.at(2026, 10, 23, 19, 45),
            schedule=schedule,
            registry=registry,
        )

        self.assertEqual(schedule, self.schedule)
        self.assertEqual(registry, self.registry)


if __name__ == "__main__":
    unittest.main()
