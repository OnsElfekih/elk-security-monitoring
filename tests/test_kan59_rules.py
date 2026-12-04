import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1] / "scripts/detection")
)

from kan59_rules import detect_brute_force

BASE = datetime(2026, 11, 7, 10, 0, tzinfo=timezone.utc)


def event(i, seconds, **changes):
    result = {
        "event_id": f"E{i}",
        "@timestamp": (
            BASE + timedelta(seconds=seconds)
        ).isoformat(),
        "source_ip": "192.0.2.10",
        "username": "admin",
        "service": "ssh",
        "status": "failure",
    }

    result.update(changes)
    return result


class TestR01(unittest.TestCase):

    def test_T01_four_failures(self):
        data = [event(i, i * 20) for i in range(4)]
        self.assertEqual(detect_brute_force(data), set())

    def test_T02_five_failures(self):
        data = [event(i, i * 20) for i in range(5)]
        expected = {f"E{i}" for i in range(5)}
        self.assertEqual(detect_brute_force(data), expected)

    def test_T03_outside_window(self):
        data = [event(i, i * 31) for i in range(5)]
        self.assertEqual(detect_brute_force(data), set())

    def test_exactly_120_seconds(self):
        data = [event(i, i * 30) for i in range(5)]
        self.assertEqual(len(detect_brute_force(data)), 5)

    def test_failed_status_accepted(self):
        data = [event(i, i * 20) for i in range(5)]
        data[0]["status"] = "failed"
        self.assertEqual(len(detect_brute_force(data)), 5)

    def test_success_does_not_count(self):
        data = [event(i, i * 20) for i in range(5)]
        data[0]["status"] = "success"
        self.assertEqual(detect_brute_force(data), set())

    def test_duplicate_event_id_does_not_count(self):
        data = [event(i, i * 20) for i in range(4)]
        data.append(event(0, 80))
        self.assertEqual(detect_brute_force(data), set())

    def test_missing_fields_and_non_ssh_excluded(self):
        data = [event(i, i * 20) for i in range(4)]
        data.append(event(4, 80, source_ip=None))
        data.append(event(5, 90, service="web"))
        self.assertEqual(detect_brute_force(data), set())

    def test_different_ips_are_separate(self):
        data = [event(i, i * 20) for i in range(3)]
        data += [
            event(
                i + 3,
                i * 20,
                source_ip="192.0.2.11"
            )
            for i in range(3)
        ]
        self.assertEqual(detect_brute_force(data), set())

    def test_mixed_sources_same_ip(self):
        data = [
            event(
                i,
                i * 20,
                source_dataset=(
                    "simulated_auth_json"
                    if i % 2
                    else "simulated_auth_txt"
                )
            )
            for i in range(5)
        ]
        self.assertEqual(len(detect_brute_force(data)), 5)


if __name__ == "__main__":
    unittest.main()
