import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1] / "scripts/detection")
)

from kan59_rules import detect_password_spraying

BASE = datetime(2026, 11, 7, 10, 0, tzinfo=timezone.utc)


def event(i, seconds, **changes):
    result = {
        "event_id": f"S{i}",
        "@timestamp": (
            BASE + timedelta(seconds=seconds)
        ).isoformat(),
        "source_ip": "192.0.2.20",
        "username": f"user{i:02d}",
        "service": "ssh",
        "status": "failure",
    }

    result.update(changes)
    return result


class TestR02(unittest.TestCase):

    def test_T04_four_accounts(self):
        data = [event(i, i * 30) for i in range(4)]
        self.assertEqual(detect_password_spraying(data), set())

    def test_T05_five_accounts(self):
        data = [event(i, i * 30) for i in range(5)]
        expected = {f"S{i}" for i in range(5)}
        self.assertEqual(detect_password_spraying(data), expected)

    def test_T06_outside_window(self):
        data = [event(i, i * 76) for i in range(5)]
        self.assertEqual(detect_password_spraying(data), set())

    def test_T07_same_account(self):
        data = [
            event(i, i * 20, username="admin")
            for i in range(5)
        ]
        self.assertEqual(detect_password_spraying(data), set())

    def test_T08_success_events(self):
        data = [
            event(i, i * 20, status="success")
            for i in range(5)
        ]
        self.assertEqual(detect_password_spraying(data), set())

    def test_T09_missing_fields(self):
        data = [event(i, i * 20) for i in range(4)]
        data.append(event(4, 80, source_ip=None))
        data.append(event(5, 90, username=None))
        self.assertEqual(detect_password_spraying(data), set())

    def test_T10_duplicate_event_id(self):
        data = [event(i, i * 20) for i in range(4)]
        data.append(event(0, 80, username="user04"))
        self.assertEqual(detect_password_spraying(data), set())

    def test_T11_multiple_ips(self):
        data = [event(i, i * 20) for i in range(4)]

        data += [
            event(i + 4, i * 20, source_ip="192.0.2.21")
            for i in range(4)
        ]

        self.assertEqual(detect_password_spraying(data), set())

    def test_T12_json_and_txt(self):
        data = [
            event(
                i, i * 20,
                source_dataset=(
                    "simulated_auth_json"
                    if i % 2
                    else "simulated_auth_txt"
                )
            )
            for i in range(5)
        ]

        self.assertEqual(len(detect_password_spraying(data)), 5)

    def test_T13_non_ssh(self):
        data = [event(i, i * 20) for i in range(4)]
        data.append(event(4, 80, service="web"))
        self.assertEqual(detect_password_spraying(data), set())

    def test_exactly_300_seconds(self):
        data = [event(i, i * 75) for i in range(5)]
        self.assertEqual(len(detect_password_spraying(data)), 5)

    def test_failed_status(self):
        data = [event(i, i * 20) for i in range(5)]
        data[-1]["status"] = "failed"
        self.assertEqual(len(detect_password_spraying(data)), 5)


if __name__ == "__main__":
    unittest.main()
