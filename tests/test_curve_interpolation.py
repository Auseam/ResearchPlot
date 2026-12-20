from __future__ import annotations

import numpy as np
import pytest

from research_plot.curves import pchip_interpolate, pchip_slopes


def test_pchip_passes_through_control_points():
    x = np.asarray([0.0, 0.4, 1.0, 1.8, 2.0])
    y = np.asarray([0.0, 0.7, 1.0, 0.2, 0.0])

    result = pchip_interpolate(x, y, x)

    np.testing.assert_allclose(result, y, atol=1e-12)


def test_pchip_does_not_overshoot_monotone_segments():
    x = np.asarray([0.0, 1.0, 2.0, 3.0])
    y = np.asarray([0.0, 0.2, 0.8, 1.0])
    query = np.linspace(0.0, 3.0, 301)

    result = pchip_interpolate(x, y, query)

    assert np.all(np.diff(result) >= -1e-12)
    assert float(np.min(result)) >= 0.0
    assert float(np.max(result)) <= 1.0


def test_pchip_supports_explicit_outside_values():
    result = pchip_interpolate([0.0, 1.0], [0.2, 0.8], [-1.0, 0.5, 2.0], left=0.0, right=1.0)

    np.testing.assert_allclose(result, [0.0, 0.5, 1.0])


def test_pchip_rejects_duplicate_x_values():
    with pytest.raises(ValueError, match="strictly increasing"):
        pchip_slopes([0.0, 1.0, 1.0], [0.0, 0.5, 1.0])
