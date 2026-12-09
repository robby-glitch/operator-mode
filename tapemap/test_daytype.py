"""What THE READ (read.py) still uses from daytype.py: `_bars` then `timeline(B)` with no other arguments, exactly as
read.py calls them. The day-type read and its /api/calls band were cut on 23 Nov 2026 on her word; these values were
taken from the code before the cut and must not move.
"""
import collections
import gzip
import json
import os

import daytype

FX = os.path.join(os.path.dirname(__file__), "test", "fixtures", "daytype_NIFTY_2026-10-05.json.gz")


def test_bars_and_timeline_as_read_py_calls_them_are_unchanged_on_2026_10_05():
    with gzip.open(FX, "rt", encoding="utf-8") as f:
        fx = json.load(f)
    B = daytype._bars(fx["bars"])
    raws, labels = daytype.timeline(B)
    assert len(B) == len(raws) == 75 and (B[0]["m"], B[-1]["m"]) == (555, 925) and round(B[-1]["vw"], 2) == 22634.3
    assert raws[0] == ("TWO", 0) and raws[-1] == ("PIN", 0)
    assert collections.Counter(raws) == {("TREND", -1): 41, ("PIN", 0): 18, ("TWO", 0): 9, ("TREND", 1): 7}
    assert labels == [{"type": "EARLY", "dir": 0, "since": 0, "named": 0},
                      {"type": "TREND", "dir": -1, "since": 8, "named": 12},
                      {"type": "TWO", "dir": 0, "since": 35, "named": 53},
                      {"type": "TREND", "dir": 1, "since": 53, "named": 56},
                      {"type": "TWO", "dir": 0, "since": 55, "named": 57},
                      {"type": "PIN", "dir": 0, "since": 56, "named": 60}]
