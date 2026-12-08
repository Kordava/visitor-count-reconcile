"""Check hourly visitor reconciliation and provenance through the installed CLI."""

import json
import subprocess
import tempfile
import unittest
from pathlib import Path

FIXTURE = Path(__file__).resolve().parents[1] / "examples/museum.json"


def report(path):
    """Run the installed reconciliation command for one museum file."""
    return subprocess.run(
        ["visitor-count-reconcile", str(path)], capture_output=True, text=True, timeout=5,
    )


class VisitorTests(unittest.TestCase):
    """Exercise priority, source-wide fallback, and within-source revisions."""

    def test_primary_zero_and_newer_fallback(self):
        """Use a valid primary reading even if the backup reported later."""
        result = report(FIXTURE)
        self.assertEqual(result.returncode, 0, result.stderr)
        rows = json.loads(result.stdout)
        self.assertEqual([(r["visitors"], r["source"], r["missing"]) for r in rows], [
            (0, "primary", False), (12, "fallback", False), (18, "primary", False), (None, None, True),
        ])
        self.assertEqual(rows[0]["hour"], "2026-04-01T10:00:00+00:00")

    def test_absent_primary_and_newer_reading_within_backup(self):
        """Choose the latest fallback revision while preserving the explicit grid."""
        data = json.loads(FIXTURE.read_text())
        data["primary"] = []
        data["fallback"].insert(0, dict(hour="2026-04-01T12:00Z",
                                        reported_at="2026-04-01T14:00Z", visitors=22))
        with tempfile.TemporaryDirectory() as work:
            source = Path(work) / "backup.json"
            source.write_text(json.dumps(data))
            result = report(source)
        self.assertEqual(result.returncode, 0, result.stderr)
        rows = json.loads(result.stdout)
        self.assertEqual([(r["visitors"], r["source"]) for r in rows], [
            (4, "fallback"), (12, "fallback"), (22, "fallback"), (None, None),
        ])
