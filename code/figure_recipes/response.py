"""Two synthetic series with shared axes, exported without interpolation."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def render(*, output_stem: Path):
    table = Path(__file__).resolve().parents[2] / "examples" / "response.csv"
    rows = np.genfromtxt(table, delimiter=",", names=True)
    fig, ax = plt.subplots(figsize=(4.2, 3), layout="constrained")
    try:
        for field, marker, color in (("Control", "o", "#22628A"), ("Variant", "s", "#B8542E")):
            ax.plot(rows["Time"], rows[field], label=field, marker=marker,
                    color=color, linewidth=1.4, markersize=5, markerfacecolor="white")
        ax.spines[["top", "right"]].set_visible(False)
        ax.set(xlabel="Time (s)", ylabel="Response (a.u.)", ylim=(0, 1.08))
        ax.legend(frameon=False)
        for fmt in ("pdf", "svg", "png"):
            fig.savefig(output_stem.with_suffix("." + fmt), dpi=300)
    finally:
        plt.close(fig)
