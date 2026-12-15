# -----------------------------------------------------------------------------
# Predbat Home Battery System
# Copyright Trefor Southwell 2026 - All Rights Reserved
# This application maybe used for personal use only and not for commercial use
# -----------------------------------------------------------------------------
# fmt off
# pylint: disable=consider-using-f-string
# pylint: disable=line-too-long
# pylint: disable=attribute-defined-outside-init

"""Tests for the Metrics Dashboard current/previous month cost summaries."""

from datetime import datetime, timezone

from predbat_metrics import metrics
from web_metrics_dashboard import get_metrics_dashboard_body


def _history_record(timestamp, value):
    """Return one Home Assistant history record."""
    return {"last_updated": timestamp.isoformat(), "state": str(value)}


def test_metrics_dashboard_monthly_cost_savings(my_predbat):
    """Monthly totals must use calendar-month boundaries and expose all four daily metrics."""
    print("**** test_metrics_dashboard_monthly_cost_savings ****")

    now_utc = datetime(2026, 12, 15, 12, 0, tzinfo=timezone.utc)
    my_predbat.now_utc = now_utc
    my_predbat.local_tz = timezone.utc
    my_predbat.cost_today_sofar = 30.0
    my_predbat.savings_today_pvbat = 3.0
    my_predbat.savings_today_predbat = 4.0
    my_predbat.savings_today_actual = 30.0
    my_predbat.monthly_metrics_cache_date = None
    my_predbat.monthly_metrics_cache = {}

    histories = {
        my_predbat.prefix
        + ".savings_yesterday_pvbat": [
            _history_record(datetime(2026, 12, 15, 0, 5, tzinfo=timezone.utc), 50.0),
            _history_record(datetime(2026, 12, 1, 0, 5, tzinfo=timezone.utc), 70.0),
        ],
        my_predbat.prefix
        + ".savings_yesterday_predbat": [
            _history_record(datetime(2026, 12, 15, 0, 5, tzinfo=timezone.utc), 60.0),
            _history_record(datetime(2026, 12, 1, 0, 5, tzinfo=timezone.utc), 80.0),
        ],
        my_predbat.prefix
        + ".cost_yesterday": [
            _history_record(datetime(2026, 12, 15, 0, 5, tzinfo=timezone.utc), 20.0),
            _history_record(datetime(2026, 12, 1, 0, 5, tzinfo=timezone.utc), 40.0),
        ],
    }

    saved_history = my_predbat.get_history_wrapper
    try:
        my_predbat.get_history_wrapper = lambda entity_id, **kwargs: [histories[entity_id]] if entity_id in histories else None
        monthly = my_predbat.calculate_monthly_cost_savings()
        my_predbat._emit_snapshot_metrics()
    finally:
        my_predbat.get_history_wrapper = saved_history

    assert monthly["current"] == {
        "cost": 50.0,
        "cost_available": True,
        "savings_pvbat": 50.0,
        "savings_pvbat_available": True,
        "savings_predbat": 60.0,
        "savings_predbat_available": True,
        "actual_cost": 50.0,
        "actual_cost_available": True,
    }
    assert monthly["previous"] == {
        "cost": 40.0,
        "cost_available": True,
        "savings_pvbat": 70.0,
        "savings_pvbat_available": True,
        "savings_predbat": 80.0,
        "savings_predbat_available": True,
        "actual_cost": 40.0,
        "actual_cost_available": True,
    }

    assert metrics().to_dict()["cost_savings_monthly"] == monthly

    body = get_metrics_dashboard_body("{}")
    for needle in (
        "mdCostCurrentMonthCards",
        "mdCostPreviousMonthCards",
        "mdRenderCost(d)",
        "period && period.savings_pvbat",
        "period && period.savings_predbat",
        "period && period.actual_cost",
    ):
        assert needle in body, "Monthly cost dashboard is missing {}".format(needle)

    print("✓ Monthly cost and savings totals round-trip through metrics and dashboard")
    print("✓ Test passed")
    return False
