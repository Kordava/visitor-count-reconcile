"""Reconcile two museum visitor feeds with explicit per-hour provenance."""

import argparse
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

HOUR = timedelta(hours=1)


def timestamp(text):
    """Normalize an offset-aware ISO timestamp to UTC."""
    value = datetime.fromisoformat(text)
    if value.tzinfo is None:
        raise ValueError(f"UTC offset required: {text}")
    return value.astimezone(UTC)


def source_values(rows, start, hours):
    """Choose one current reading per hour within a single source."""
    if not isinstance(rows, list):
        raise ValueError("source readings must be arrays")
    seen = {}
    latest = {}
    for row in rows:
        hour = timestamp(row["hour"])
        elapsed = hour - start
        index, remainder = divmod(elapsed, HOUR)
        if remainder or not 0 <= index < hours:
            raise ValueError(f"timestamp outside the requested hourly grid: {hour.isoformat()}")
        reported = timestamp(row["reported_at"])
        visitors = row["visitors"]
        if visitors is not None and (type(visitors) is not int or visitors < 0):
            raise ValueError("visitors must be a nonnegative integer or null")
        if seen.setdefault((hour, reported), visitors) != visitors:
            raise ValueError(f"conflicting readings for {hour.isoformat()} at the same report time")
        if hour not in latest or reported > latest[hour][0]:
            latest[hour] = (reported, visitors)
    return {hour: report[1] for hour, report in latest.items()}


def reconcile(data):
    """Apply primary-first selection independently at every hour."""
    start = timestamp(data["start"])
    hours = data["hours"]
    if start.minute or start.second or start.microsecond or type(hours) is not int or not 1 <= hours <= 8760:
        raise ValueError("expected a UTC-aligned start and between 1 and 8760 hours")
    primary = source_values(data["primary"], start, hours)
    fallback = source_values(data["fallback"], start, hours)

    result = []
    for index in range(hours):
        hour = start + index * HOUR
        visitors = primary.get(hour)
        source = "primary"
        if visitors is None:
            visitors = fallback.get(hour)
            source = "fallback" if visitors is not None else None
        result.append(dict(hour=hour.isoformat(), visitors=visitors, source=source,
                           missing=visitors is None))
    return result


def main():
    """Print reconciled readings and provenance for a single museum."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data", type=Path)
    args = parser.parse_args()
    try:
        rows = reconcile(json.loads(args.data.read_text(encoding="utf-8")))
    except (OSError, ValueError, TypeError, KeyError, OverflowError) as error:
        parser.error(str(error))
    print(json.dumps(rows, indent=2))
