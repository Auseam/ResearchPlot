"""Shape-preserving interpolation helpers for reference-derived curves."""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np


def _endpoint_slope(h_first: float, h_second: float, d_first: float, d_second: float) -> float:
    slope = ((2.0 * h_first + h_second) * d_first - h_first * d_second) / (h_first + h_second)
    if np.sign(slope) != np.sign(d_first):
        return 0.0
    if np.sign(d_first) != np.sign(d_second) and abs(slope) > abs(3.0 * d_first):
        return 3.0 * d_first
    return float(slope)


def pchip_slopes(x: Sequence[float], y: Sequence[float]) -> np.ndarray:
    """Return Fritsch-Carlson slopes for a monotonicity-preserving cubic."""

    x_values = np.asarray(x, dtype=float)
    y_values = np.asarray(y, dtype=float)
    if x_values.ndim != 1 or y_values.ndim != 1 or len(x_values) != len(y_values):
        raise ValueError("x and y must be one-dimensional arrays of equal length")
    if len(x_values) < 2:
        raise ValueError("At least two points are required")
    if not np.all(np.isfinite(x_values)) or not np.all(np.isfinite(y_values)):
        raise ValueError("Curve points must be finite")

    h = np.diff(x_values)
    if np.any(h <= 0):
        raise ValueError("x values must be strictly increasing")
    delta = np.diff(y_values) / h

    if len(x_values) == 2:
        return np.asarray([delta[0], delta[0]], dtype=float)

    slopes = np.zeros_like(x_values)
    for index in range(1, len(x_values) - 1):
        left_delta = delta[index - 1]
        right_delta = delta[index]
        if left_delta == 0.0 or right_delta == 0.0 or np.sign(left_delta) != np.sign(right_delta):
            slopes[index] = 0.0
            continue
        left_weight = 2.0 * h[index] + h[index - 1]
        right_weight = h[index] + 2.0 * h[index - 1]
        slopes[index] = (left_weight + right_weight) / (
            left_weight / left_delta + right_weight / right_delta
        )

    slopes[0] = _endpoint_slope(h[0], h[1], delta[0], delta[1])
    slopes[-1] = _endpoint_slope(h[-1], h[-2], delta[-1], delta[-2])
    return slopes


def pchip_interpolate(
    x: Sequence[float],
    y: Sequence[float],
    x_new: Sequence[float],
    *,
    left: float | None = None,
    right: float | None = None,
) -> np.ndarray:
    """Evaluate a shape-preserving piecewise cubic through supplied points."""

    x_values = np.asarray(x, dtype=float)
    y_values = np.asarray(y, dtype=float)
    query = np.asarray(x_new, dtype=float)
    slopes = pchip_slopes(x_values, y_values)

    indices = np.searchsorted(x_values, query, side="right") - 1
    indices = np.clip(indices, 0, len(x_values) - 2)
    segment_width = x_values[indices + 1] - x_values[indices]
    t = (query - x_values[indices]) / segment_width

    h00 = 2.0 * t**3 - 3.0 * t**2 + 1.0
    h10 = t**3 - 2.0 * t**2 + t
    h01 = -2.0 * t**3 + 3.0 * t**2
    h11 = t**3 - t**2
    result = (
        h00 * y_values[indices]
        + h10 * segment_width * slopes[indices]
        + h01 * y_values[indices + 1]
        + h11 * segment_width * slopes[indices + 1]
    )

    left_value = y_values[0] if left is None else float(left)
    right_value = y_values[-1] if right is None else float(right)
    result = np.where(query < x_values[0], left_value, result)
    result = np.where(query > x_values[-1], right_value, result)
    return result
