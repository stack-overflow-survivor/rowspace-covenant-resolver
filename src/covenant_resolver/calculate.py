from __future__ import annotations

import math


def headroom_percent(limit: float, actual: float) -> float:
    """Return covenant headroom as a percent of the limit.

    Arithmetic lives in code. A model never computes this number.
    """
    if not math.isfinite(limit) or not math.isfinite(actual):
        raise ValueError("Covenant limit and actual value must be finite numbers.")
    if limit <= 0:
        raise ValueError("Covenant limit must be positive.")
    return round((limit - actual) / limit * 100, 2)


def breach_distance(limit: float, actual: float) -> float:
    if not math.isfinite(limit) or not math.isfinite(actual):
        raise ValueError("Covenant limit and actual value must be finite numbers.")
    if limit <= 0:
        raise ValueError("Covenant limit must be positive.")
    return round(limit - actual, 4)
