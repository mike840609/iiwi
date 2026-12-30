import time
from collections.abc import Callable, Iterator
from datetime import datetime, timedelta

import pytest
import tzlocal

from iiwi import cli
from iiwi.config import system_zone

pytestmark = pytest.mark.skipif(
    not hasattr(time, "tzset"), reason="changing TZ in-process needs time.tzset"
)


@pytest.fixture
def set_tz(monkeypatch: pytest.MonkeyPatch) -> Iterator[Callable[[str], None]]:
    """Switch the process timezone, dropping tzlocal's per-process cache."""

    def apply(name: str) -> None:
        monkeypatch.setenv("TZ", name)
        time.tzset()
        monkeypatch.setattr(tzlocal.unix, "_cache_tz", None)

    yield apply
    monkeypatch.undo()
    time.tzset()


@pytest.mark.parametrize(
    "name",
    ["Asia/Taipei", "Asia/Tokyo", "Europe/Berlin", "America/New_York", "America/Los_Angeles"],
)
def test_system_zone_keeps_the_iana_name(name: str, set_tz: Callable[[str], None]) -> None:
    set_tz(name)

    assert str(system_zone()) == name


def test_system_zone_keeps_the_local_offset_when_tz_has_no_iana_name(
    set_tz: Callable[[str], None],
) -> None:
    set_tz("CST-8")

    assert datetime.now(system_zone()).utcoffset() == timedelta(hours=8)


@pytest.mark.parametrize(
    ("name", "value", "expected"),
    [
        ("Asia/Taipei", "2026-07-01T00:00:00", "2026-07-01T00:00:00+08:00"),
        ("America/New_York", "2026-01-01T00:00:00", "2026-01-01T00:00:00-05:00"),
        ("America/New_York", "2026-07-01T00:00:00", "2026-07-01T00:00:00-04:00"),
    ],
)
def test_naive_timestamps_use_the_offset_in_force_on_their_date(
    name: str, value: str, expected: str, set_tz: Callable[[str], None]
) -> None:
    set_tz(name)

    assert cli._parse_iso_datetime(value).isoformat() == expected
