"""Two synthetic linear chirps and a spectrogram of their sum."""
from pathlib import Path

import matplotlib as mpl
import numpy as np
from scipy.signal import stft

import sci_plot_framework as fw
from matplotlib import pyplot as plt

RATE = 256
DURATION = 4
START, END = 2, 18


def signals():
    t = np.arange(RATE * DURATION) / RATE
    slope = (END - START) / DURATION
    up = np.sin(2 * np.pi * (START * t + 0.5 * slope * t**2))
    down = np.sin(2 * np.pi * (END * t - 0.5 * slope * t**2))
    return t, up, down


def spectrogram(values):
    f, t, z = stft(values, fs=RATE, window="hann", nperseg=160,
                   noverlap=159, nfft=4096, boundary="zeros", padded=True)
    amplitude = np.abs(z)
    # Peak-relative amplitude with a display floor of -40 dB.
    db = 20 * np.log10(np.maximum(amplitude / amplitude.max(), 0.01))
    return f, t, db


def render(*, output_stem: Path):
    """Use Research Plot's export settings with a custom Matplotlib layout."""
    t, up, down = signals()
    f, centers, db = spectrogram(up + down)
    ink, muted = "#1A2E43", "#42596E"
    with mpl.rc_context():
        fw.set_publication_style(fw.FigureStyle(
            font_family="DejaVu Sans", font_fallbacks=(), font_size=10,
            line_width=0.85, dpi=160, foreground=ink))
        mpl.rcParams.update({"savefig.pad_inches": 0.18, "savefig.bbox": "tight"})
        fig = plt.figure(figsize=(11.1, 4.25), facecolor="white")
        try:
            grid = fig.add_gridspec(2, 2, left=0.072, right=0.898, bottom=0.16,
                                    top=0.875, wspace=0.235, hspace=0.72,
                                    width_ratios=[1, 1.03])
            for i, (y, label, color) in enumerate([
                (up, "a    Rising frequency", "#1169A3"),
                (down, "b    Falling frequency", "#D45336"),
            ]):
                ax = fig.add_subplot(grid[i, 0])
                ax.spines[["top", "right"]].set_visible(False)
                ax.spines[["left", "bottom"]].set_color("#8196A6")
                ax.tick_params(direction="out", length=3, pad=4, colors=muted)
                ax.axhline(0, color="#DFE7EC", lw=0.7)
                ax.plot(t, y, lw=1.15, color=color)
                ax.set(xlim=(0, DURATION), ylim=(-1.19, 1.19),
                       xticks=range(DURATION + 1), yticks=[-1, 0, 1])
                ax.set_ylabel("Amplitude", color=ink)
                ax.set_title(label, loc="left", pad=10, fontsize=12, color=ink, weight="bold")
                if i == 1:
                    ax.set_xlabel("Time (s)", color=ink)
            ax = fig.add_subplot(grid[:, 1])
            ax.set_title("c    Spectrogram of the sum", loc="left", pad=10,
                         fontsize=12, weight="bold", color=ink)
            shown = f <= 20
            image = ax.pcolormesh(centers, f[shown], db[shown], shading="nearest",
                                  cmap="magma", vmin=-40, vmax=0, rasterized=True)
            ax.set(xlim=(0, DURATION), ylim=(0, 20), xticks=range(DURATION + 1),
                   yticks=np.arange(0, 21, 5))
            ax.set_xlabel("Time (s)", color=ink)
            ax.set_ylabel("Frequency (Hz)", color=ink)
            ax.tick_params(direction="out", colors=muted, pad=4, length=3)
            ax.spines[:].set_visible(False)
            scale = fig.add_axes([0.915, 0.16, 0.013, 0.715])
            bar = fig.colorbar(image, cax=scale, ticks=[-40, -30, -20, -10, 0])
            bar.outline.set_visible(False)
            bar.ax.tick_params(length=0, pad=4, colors=muted, labelsize=9)
            bar.set_label("Relative amplitude (dB)", color=ink)
            return fw.save_figure(fig, output_stem, formats=("pdf", "svg", "png"), dpi=180)
        finally:
            plt.close(fig)
