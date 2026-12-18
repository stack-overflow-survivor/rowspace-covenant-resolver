from __future__ import annotations


def headroom_percent(limit: float, actual: float) -> float:
    """Return covenant headroom as a percent of the limit.

    Arithmetic lives in code. A model never computes this number.
    """
    if limit <= 0:
        raise ValueError("Covenant limit must be positive.")
    return round((limit - actual) / limit * 100, 2)


def breach_distance(limit: float, actual: float) -> float:
    return round(limit - actual, 4)
