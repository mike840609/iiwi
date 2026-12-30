"""Report boundaries must follow the local zone's calendar and DST rules."""

from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from iiwi import cli, config
from iiwi.config import system_zone


@pytest.mark.parametrize(
    ("name", "winter", "summer"),
    [
        ("Asia/Taipei", 8, 8),
        ("Asia/Tokyo", 9, 9),
        ("America/Los_Angeles", -8, -7),
        ("America/New_York", -5, -4),
    ],
)
def test_system_zone_uses_iana_rules(
    monkeypatch: pytest.MonkeyPatch, name: str, winter: int, summer: int
) -> None:
    monkeypatch.setenv("TZ", name)
    zone = system_zone()
    assert zone.key == name
    assert datetime(2026, 1, 1, tzinfo=zone).utcoffset() == timedelta(hours=winter)
    assert datetime(2026, 7, 1, tzinfo=zone).utcoffset() == timedelta(hours=summer)


def test_taipei_report_boundaries(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TZ", "Asia/Taipei")
    start = cli._parse_iso_datetime("2026-07-01T00:00:00")
    assert start.astimezone(UTC) == datetime(2026, 6, 30, 16, tzinfo=UTC)
    explicit = cli._parse_iso_datetime("2026-07-01T00:00:00-04:00")
    assert explicit.isoformat() == "2026-07-01T00:00:00-04:00"

    now = datetime(2026, 7, 1, 12, tzinfo=cli._now_in_timezone().tzinfo)
    week = cli._resolve_period(days=None, period="last-week", since=None, until=None, now=now)
    assert week.since.isoformat() == "2026-06-22T00:00:00+08:00"
    assert week.until.isoformat() == "2026-06-29T00:00:00+08:00"


def test_last_week_spans_dst_change(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TZ", "America/New_York")
    now = datetime(2026, 3, 10, 12, tzinfo=cli._now_in_timezone().tzinfo)
    week = cli._resolve_period(days=None, period="last-week", since=None, until=None, now=now)
    assert week.since.isoformat() == "2026-03-02T00:00:00-05:00"
    assert week.until.isoformat() == "2026-03-09T00:00:00-04:00"


def test_tz_override_takes_precedence_over_host(monkeypatch: pytest.MonkeyPatch) -> None:
    host = ZoneInfo("Asia/Tokyo")
    monkeypatch.setattr(config, "get_localzone", lambda: host)
    monkeypatch.delenv("TZ", raising=False)
    assert system_zone() is host
    monkeypatch.setenv("TZ", ":Asia/Taipei")
    assert system_zone().key == "Asia/Taipei"
    monkeypatch.delenv("TZ")
    assert system_zone() is host


def test_unknown_timezone_falls_back_to_utc(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TZ", "Unknown/Zone")
    assert system_zone().key == "UTC"
