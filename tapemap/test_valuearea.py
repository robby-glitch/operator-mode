"""valuearea.py: the binned volume profile (A547 / spec 2026-12-01 A2). Synthetic levels, plus one saved day read-only."""
import os

import pytest

import valuearea


def test_one_fat_print_does_not_decide_the_poc():
    lv = [(100.0, 50), (100.5, 5)] + [(120.0 + k, 30) for k in range(10)]    # one fat price vs a busy 10-pt bin
    va = valuearea.profile(lv, 10)
    assert va["poc"] == 120.0


def test_value_area_grows_one_bin_at_a_time_to_70_percent():
    lv = [(100.0, 10), (110.0, 40), (120.0, 30), (130.0, 15), (140.0, 5)]
    va = valuearea.profile(lv, 10)
    assert (va["poc"], va["val"], va["vah"]) == (110.0, 110.0, 130.0)        # 40 + 30 = 70 of 100


def test_no_volume_is_none_and_where_says_which_side():
    assert valuearea.profile([], 10) is None
    va = {"poc": 110.0, "val": 100.0, "vah": 130.0}
    assert [valuearea.where(p, va) for p in (95, 100, 129.9, 131)] == ["below", "inside", "inside", "above"]
    assert valuearea.where(100, None) is None


def test_a_day_without_dext_rows_could_not_be_checked():
    valuearea.of_day.cache_clear()
    assert valuearea.of_day("1999-01-04") == (None, "no Dext rows for 1999-01-04")


def test_the_saved_30_nov_value_area(monkeypatch):
    """[M, measured 1 Dec] 10-pt bins on Dext's total_volume, the last row per t. The real record, read-only (conftest points
    every record at a temp dir); skips where the day's record is absent."""
    for mod, sub in (("tape_log", "tape"), ("dext_log", "dext")):
        monkeypatch.setattr(mod + ".DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", sub))
    valuearea.of_day.cache_clear()
    va, why = valuearea.of_day("2026-11-30")
    valuearea.of_day.cache_clear()                   # nothing read from the real record outlives this test
    if va is None:
        pytest.skip(why)
    assert (va["poc"], va["val"], va["vah"]) == (26150.0, 25910.0, 26170.0)
