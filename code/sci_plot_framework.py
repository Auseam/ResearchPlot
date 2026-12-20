"""
Reusable utilities for publication-quality scientific illustrations.

The functions in this module are intentionally small and composable, so a
reference sketch can be translated into clean matplotlib drawing commands.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

import matplotlib as mpl

mpl.use("Agg")

import matplotlib.image as mpimg
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.axes import Axes
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.path import Path as MplPath
from matplotlib.patches import Arc, Circle, Ellipse, FancyArrowPatch, FancyBboxPatch, PathPatch, Polygon, Rectangle
from matplotlib.text import Text
from matplotlib.transforms import Bbox


__version__ = "0.1.0"

__all__ = [
    "DEFAULT_PALETTE",
    "EXPORT_PROFILES",
    "FIGURE_PRESETS",
    "ExportCheck",
    "ExportProfile",
    "FigurePreset",
    "PanelLayoutSpec",
    "PanelRegion",
    "FigureSpec",
    "FigureStyle",
    "SUPPORTED_EXPORT_FORMATS",
    "TextLayoutCheck",
    "TextOverlap",
    "add_panel_label",
    "add_reference_image",
    "add_trace_grid",
    "annotate_significance",
    "annotate_spectrum_peaks",
    "assert_exported_files",
    "build_panel_layout",
    "create_canvas",
    "create_figure_from_spec",
    "create_panel_axes",
    "create_plot_figure_from_spec",
    "describe_figure_spec",
    "figure_export_paths",
    "draw_arrow",
    "draw_axis_break",
    "draw_box",
    "draw_callout",
    "draw_charge_carriers",
    "draw_colorbar",
    "draw_core_shell_particle",
    "draw_cross_section",
    "draw_crystal_unit_cell",
    "draw_curly_brace",
    "draw_curved_arrow",
    "draw_dimension_arrow",
    "draw_energy_levels",
    "draw_energy_profile",
    "draw_flow_channel",
    "draw_freeform_path",
    "draw_gradient_region",
    "draw_group_bracket",
    "draw_highlight_marker",
    "draw_image_panel",
    "draw_inset_connector",
    "draw_interface_transport",
    "draw_layer_stack",
    "draw_liquid_droplet",
    "draw_legend_key",
    "draw_material_flake",
    "draw_color_swatches",
    "draw_molecule_like_structure",
    "draw_mechanism_cycle",
    "draw_network_diagram",
    "draw_networkx_graph",
    "draw_numbered_markers",
    "draw_panel_grid",
    "draw_panel_layout",
    "draw_particle_cluster",
    "draw_particle_lattice",
    "draw_phase_regions",
    "draw_porous_layer",
    "draw_process_diagram",
    "draw_reference_rect_guides",
    "draw_region_label",
    "draw_reaction_scheme",
    "draw_reaction_vessel",
    "draw_rough_surface",
    "draw_sample_series",
    "draw_scale_bar",
    "draw_span_annotations",
    "draw_text_label",
    "draw_timeline",
    "draw_vector_field",
    "draw_wavy_arrow",
    "draw_zoom_inset",
    "get_figure_preset",
    "get_export_profile",
    "get_panel_region",
    "get_palette_color",
    "hex_to_rgb",
    "inspect_text_layout",
    "list_export_profiles",
    "list_figure_presets",
    "relative_luminance",
    "contrast_ratio",
    "contrast_passes",
    "choose_text_color",
    "curate_palette",
    "make_figure_spec",
    "normalize_export_formats",
    "panel_region_to_figure_bounds",
    "plot_bar_series",
    "plot_box_series",
    "plot_confidence_band",
    "plot_errorbar_series",
    "plot_grouped_bar_series",
    "plot_heatmap_matrix",
    "plot_histogram_series",
    "plot_line_series",
    "plot_radar_series",
    "plot_scatter_series",
    "plot_stacked_bar_series",
    "plot_violin_series",
    "save_figure",
    "save_figure_from_spec",
    "set_publication_style",
    "style_data_axes",
    "verify_exported_files",
]


@dataclass(frozen=True)
class FigureStyle:
    """Central style settings used across a figure or an entire paper."""

    font_family: str = "Arial"
    font_fallbacks: tuple[str, ...] = (
        "Arial",
        "DejaVu Sans",
        "Microsoft YaHei",
        "SimHei",
        "Noto Sans CJK SC",
        "Noto Sans CJK",
        "Source Han Sans SC",
        "PingFang SC",
        "WenQuanYi Micro Hei",
    )
    font_size: float = 8.0
    line_width: float = 1.2
    arrow_width: float = 1.1
    dpi: int = 600
    foreground: str = "#202124"
    muted_text: str = "#5f6368"
    panel_edge: str = "#2f3a45"
    background: str = "#ffffff"


@dataclass(frozen=True)
class FigureSpec:
    """Editable metadata for translating a reference image into code."""

    title: str
    output_stem: str = "figure_output"
    width: float = 7.0
    height: float = 4.2
    xlim: tuple[float, float] = (0.0, 10.0)
    ylim: tuple[float, float] = (0.0, 6.0)
    dpi: int = 600
    formats: tuple[str, ...] = ("pdf", "svg", "png")
    notes: tuple[str, ...] = ()


@dataclass(frozen=True)
class FigurePreset:
    """Reusable physical-size preset for common publication contexts."""

    name: str
    width: float
    height: float
    dpi: int = 600
    description: str = ""


@dataclass(frozen=True)
class ExportProfile:
    """Reusable export settings for manuscript, review, and slide workflows."""

    name: str
    formats: tuple[str, ...]
    dpi: int = 600
    description: str = ""


@dataclass(frozen=True)
class ExportCheck:
    """Result of checking one exported figure file."""

    path: Path
    exists: bool
    size_bytes: int
    ok: bool
    message: str


@dataclass(frozen=True)
class TextOverlap:
    """One pair of visible text labels whose rendered boxes overlap."""

    first: str
    second: str
    overlap_area_px2: float


@dataclass(frozen=True)
class TextLayoutCheck:
    """Result of checking rendered text labels for overlap or clipping."""

    text_count: int
    overlap_count: int
    clipped_text_count: int
    overlaps: tuple[TextOverlap, ...]
    clipped_texts: tuple[str, ...]

    @property
    def ok(self) -> bool:
        """Return whether no text overlaps or clipped labels were detected."""

        return self.overlap_count == 0 and self.clipped_text_count == 0


@dataclass(frozen=True)
class PanelLayoutSpec:
    """Reusable geometry settings for a manuscript multi-panel layout."""

    origin: tuple[float, float]
    rows: int
    cols: int
    panel_size: tuple[float, float]
    gap: tuple[float, float] = (0.3, 0.3)
    labels: tuple[str, ...] = ()
    padding: tuple[float, float, float, float] = (0.08, 0.08, 0.08, 0.08)


@dataclass(frozen=True)
class PanelRegion:
    """Computed bounds for one panel in a reusable layout."""

    index: int
    row: int
    col: int
    label: str
    xy: tuple[float, float]
    width: float
    height: float
    inner_xy: tuple[float, float]
    inner_width: float
    inner_height: float

    @property
    def center(self) -> tuple[float, float]:
        """Return the center of the full panel."""

        return (self.xy[0] + self.width / 2, self.xy[1] + self.height / 2)

    @property
    def rect(self) -> tuple[float, float, float, float]:
        """Return full panel bounds as x, y, width, height."""

        return (self.xy[0], self.xy[1], self.width, self.height)

    @property
    def inner_rect(self) -> tuple[float, float, float, float]:
        """Return padded content bounds as x, y, width, height."""

        return (self.inner_xy[0], self.inner_xy[1], self.inner_width, self.inner_height)


DEFAULT_PALETTE = {
    "blue": "#3B6FB6",
    "cyan": "#43A6C6",
    "teal": "#3BA99C",
    "green": "#5FA86B",
    "orange": "#E6A23C",
    "red": "#D95F59",
    "purple": "#7E6AAD",
    "gray": "#D9DEE5",
    "dark": "#202124",
}


SUPPORTED_EXPORT_FORMATS = ("pdf", "svg", "png", "eps")


FIGURE_PRESETS = {
    "single_column": FigurePreset(
        name="single_column",
        width=3.35,
        height=2.4,
        description="Typical journal single-column figure width.",
    ),
    "one_and_half_column": FigurePreset(
        name="one_and_half_column",
        width=5.2,
        height=3.4,
        description="Intermediate width for compact multi-panel figures.",
    ),
    "double_column": FigurePreset(
        name="double_column",
        width=7.2,
        height=4.4,
        description="Typical journal double-column figure width.",
    ),
    "wide_report": FigurePreset(
        name="wide_report",
        width=9.0,
        height=5.0,
        description="Wide academic report or slide-friendly layout.",
    ),
}


EXPORT_PROFILES = {
    "manuscript": ExportProfile(
        name="manuscript",
        formats=("pdf", "svg", "png"),
        dpi=600,
        description="Default vector-first manuscript export with high-resolution PNG preview.",
    ),
    "manuscript_eps": ExportProfile(
        name="manuscript_eps",
        formats=("pdf", "svg", "png", "eps"),
        dpi=600,
        description="Manuscript export plus EPS for journals that still request it.",
    ),
    "review": ExportProfile(
        name="review",
        formats=("pdf", "svg", "png"),
        dpi=450,
        description="Balanced export for drafts, coauthor review, and reports.",
    ),
    "slides": ExportProfile(
        name="slides",
        formats=("png", "pdf"),
        dpi=300,
        description="Lightweight slide and presentation export.",
    ),
}


def get_palette_color(name: str) -> str:
    """Return a named project palette color."""

    try:
        return DEFAULT_PALETTE[name]
    except KeyError as exc:
        options = ", ".join(sorted(DEFAULT_PALETTE))
        raise KeyError(f"Unknown palette color '{name}'. Available colors: {options}") from exc


def hex_to_rgb(color: str) -> tuple[float, float, float]:
    """Convert a hex color string to normalized RGB values."""

    value = color.strip().lstrip("#")
    if len(value) == 3:
        value = "".join(channel * 2 for channel in value)
    if len(value) != 6:
        raise ValueError(f"Expected a 3- or 6-digit hex color, got '{color}'")
    try:
        return tuple(int(value[index : index + 2], 16) / 255 for index in (0, 2, 4))
    except ValueError as exc:
        raise ValueError(f"Invalid hex color '{color}'") from exc


def _normalize_hex_color(color: str) -> str:
    """Return a canonical uppercase 6-digit hex color."""

    red, green, blue = hex_to_rgb(color)
    return "#{:02X}{:02X}{:02X}".format(round(red * 255), round(green * 255), round(blue * 255))


def relative_luminance(color: str) -> float:
    """Return WCAG-style relative luminance for a hex color."""

    def channel_luminance(channel: float) -> float:
        if channel <= 0.03928:
            return channel / 12.92
        return ((channel + 0.055) / 1.055) ** 2.4

    red, green, blue = (channel_luminance(channel) for channel in hex_to_rgb(color))
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def contrast_ratio(foreground: str, background: str) -> float:
    """Return the contrast ratio between two hex colors."""

    fg_lum = relative_luminance(foreground)
    bg_lum = relative_luminance(background)
    lighter = max(fg_lum, bg_lum)
    darker = min(fg_lum, bg_lum)
    return (lighter + 0.05) / (darker + 0.05)


def contrast_passes(foreground: str, background: str, *, threshold: float = 4.5) -> bool:
    """Return whether two colors meet a minimum contrast threshold."""

    return contrast_ratio(foreground, background) >= threshold


def choose_text_color(
    background: str,
    *,
    dark: str = DEFAULT_PALETTE["dark"],
    light: str = "#ffffff",
    threshold: float = 4.5,
) -> str:
    """Choose a readable text color for a given background color."""

    if threshold <= 0:
        raise ValueError("text contrast threshold must be positive")
    background_color = _normalize_hex_color(background)
    dark_color = _normalize_hex_color(dark)
    light_color = _normalize_hex_color(light)
    dark_contrast = contrast_ratio(dark_color, background_color)
    light_contrast = contrast_ratio(light_color, background_color)
    if dark_contrast >= threshold or dark_contrast >= light_contrast:
        return dark_color
    return light_color


def _resolve_text_color(textcolor: str, background: str) -> str:
    """Resolve explicit or automatic text color requests."""

    return choose_text_color(background) if textcolor.lower() == "auto" else textcolor


def curate_palette(
    colors: Sequence[str],
    *,
    max_colors: int = 4,
    background: str = "#ffffff",
    min_contrast: float = 2.0,
    min_rgb_distance: float = 0.18,
    fallback: Sequence[str] | None = None,
) -> tuple[str, ...]:
    """Return a compact, print-friendly palette from extracted reference colors.

    The function preserves usable reference colors first, removes near-duplicate
    hues, filters colors with weak contrast against the chosen background, and
    fills remaining slots from the project palette. It is intended for turning
    a noisy extracted image palette into editable manuscript colors.
    """

    if max_colors <= 0:
        raise ValueError("max_colors must be positive")
    if min_contrast <= 0:
        raise ValueError("min_contrast must be positive")
    if min_rgb_distance < 0:
        raise ValueError("min_rgb_distance cannot be negative")

    background_color = _normalize_hex_color(background)
    fallback_colors = tuple(fallback) if fallback is not None else (
        DEFAULT_PALETTE["blue"],
        DEFAULT_PALETTE["teal"],
        DEFAULT_PALETTE["orange"],
        DEFAULT_PALETTE["red"],
        DEFAULT_PALETTE["purple"],
        DEFAULT_PALETTE["green"],
    )

    candidates: list[str] = []
    for color in tuple(colors) + fallback_colors:
        normalized = _normalize_hex_color(color)
        if normalized not in candidates:
            candidates.append(normalized)

    def rgb_distance(first: str, second: str) -> float:
        first_rgb = np.asarray(hex_to_rgb(first))
        second_rgb = np.asarray(hex_to_rgb(second))
        return float(np.linalg.norm(first_rgb - second_rgb))

    def candidate_ok(color: str, selected: Sequence[str], *, enforce_distance: bool) -> bool:
        if contrast_ratio(color, background_color) < min_contrast:
            return False
        if enforce_distance and any(rgb_distance(color, existing) < min_rgb_distance for existing in selected):
            return False
        return True

    selected: list[str] = []
    for enforce_distance in (True, False):
        for color in candidates:
            if color in selected:
                continue
            if candidate_ok(color, selected, enforce_distance=enforce_distance):
                selected.append(color)
            if len(selected) >= max_colors:
                return tuple(selected)

    if not selected:
        selected.append(max(candidates, key=lambda item: contrast_ratio(item, background_color)))
    return tuple(selected[:max_colors])


def get_figure_preset(name: str) -> FigurePreset:
    """Return a named publication-size preset."""

    try:
        return FIGURE_PRESETS[name]
    except KeyError as exc:
        options = ", ".join(sorted(FIGURE_PRESETS))
        raise KeyError(f"Unknown figure preset '{name}'. Available presets: {options}") from exc


def get_export_profile(name: str) -> ExportProfile:
    """Return a named export profile for journal or presentation outputs."""

    try:
        return EXPORT_PROFILES[name]
    except KeyError as exc:
        options = ", ".join(sorted(EXPORT_PROFILES))
        raise KeyError(f"Unknown export profile '{name}'. Available profiles: {options}") from exc


def list_figure_presets() -> dict[str, dict[str, object]]:
    """Return publication-facing metadata for every named figure preset."""

    presets: dict[str, dict[str, object]] = {}
    for name, preset in FIGURE_PRESETS.items():
        width_px = round(preset.width * preset.dpi)
        height_px = round(preset.height * preset.dpi)
        presets[name] = {
            "name": preset.name,
            "width": preset.width,
            "height": preset.height,
            "dpi": preset.dpi,
            "size_inches": (preset.width, preset.height),
            "size_pixels": (width_px, height_px),
            "aspect_ratio": preset.width / preset.height,
            "description": preset.description,
        }
    return presets


def list_export_profiles() -> dict[str, dict[str, object]]:
    """Return publication-facing metadata for every named export profile."""

    profiles: dict[str, dict[str, object]] = {}
    for name, profile in EXPORT_PROFILES.items():
        formats = normalize_export_formats(profile.formats)
        profiles[name] = {
            "name": profile.name,
            "formats": formats,
            "dpi": profile.dpi,
            "vector_formats": tuple(fmt for fmt in formats if fmt in {"pdf", "svg", "eps"}),
            "raster_formats": tuple(fmt for fmt in formats if fmt == "png"),
            "description": profile.description,
        }
    return profiles


def normalize_export_formats(formats: Sequence[str] | str) -> tuple[str, ...]:
    """Return validated export formats as lowercase extensions without dots."""

    raw_formats = (formats,) if isinstance(formats, str) else tuple(formats)
    if not raw_formats:
        raise ValueError("at least one export format is required")

    normalized: list[str] = []
    for raw_format in raw_formats:
        fmt = str(raw_format).strip().lower().lstrip(".")
        if not fmt:
            raise ValueError("export formats must not be empty")
        if fmt not in SUPPORTED_EXPORT_FORMATS:
            options = ", ".join(SUPPORTED_EXPORT_FORMATS)
            raise ValueError(f"Unsupported export format '{raw_format}'. Supported formats: {options}")
        if fmt not in normalized:
            normalized.append(fmt)
    return tuple(normalized)


def figure_export_paths(output_stem: str | Path, formats: Sequence[str] | str) -> tuple[Path, ...]:
    """Return expected export paths for an output stem and format list."""

    stem = Path(output_stem)
    return tuple(stem.with_suffix(f".{fmt}") for fmt in normalize_export_formats(formats))


def describe_figure_spec(spec: FigureSpec) -> dict[str, object]:
    """Return publication-facing size, DPI, and export metadata for a spec."""

    if spec.width <= 0 or spec.height <= 0:
        raise ValueError("figure spec width and height must be positive")
    if spec.dpi <= 0:
        raise ValueError("figure spec dpi must be positive")
    formats = normalize_export_formats(spec.formats)
    width_px = round(spec.width * spec.dpi)
    height_px = round(spec.height * spec.dpi)
    return {
        "title": spec.title,
        "output_stem": spec.output_stem,
        "size_inches": (spec.width, spec.height),
        "size_pixels": (width_px, height_px),
        "dpi": spec.dpi,
        "formats": formats,
        "vector_formats": tuple(fmt for fmt in formats if fmt in {"pdf", "svg", "eps"}),
        "raster_formats": tuple(fmt for fmt in formats if fmt == "png"),
        "aspect_ratio": spec.width / spec.height,
        "export_paths": tuple(str(path) for path in figure_export_paths(spec.output_stem, formats)),
    }


def make_figure_spec(
    title: str,
    *,
    preset: str = "double_column",
    export_profile: str | None = None,
    output_stem: str = "figure_output",
    xlim: tuple[float, float] = (0.0, 10.0),
    ylim: tuple[float, float] = (0.0, 6.0),
    formats: tuple[str, ...] = ("pdf", "svg", "png"),
    notes: tuple[str, ...] = (),
) -> FigureSpec:
    """Build a FigureSpec from named size and optional export presets."""

    figure_preset = get_figure_preset(preset)
    if export_profile is not None:
        profile = get_export_profile(export_profile)
        formats = profile.formats
        dpi = profile.dpi
    else:
        dpi = figure_preset.dpi
    formats = normalize_export_formats(formats)
    return FigureSpec(
        title=title,
        output_stem=output_stem,
        width=figure_preset.width,
        height=figure_preset.height,
        xlim=xlim,
        ylim=ylim,
        dpi=dpi,
        formats=formats,
        notes=notes,
    )


def set_publication_style(style: FigureStyle = FigureStyle()) -> None:
    """Apply matplotlib rcParams for clean journal-style illustrations."""

    sans_serif_fonts = tuple(dict.fromkeys((style.font_family, *style.font_fallbacks)))
    mpl.rcParams.update(
        {
            "figure.dpi": style.dpi,
            "savefig.dpi": style.dpi,
            "font.family": "sans-serif",
            "font.sans-serif": list(sans_serif_fonts),
            "font.size": style.font_size,
            "axes.linewidth": style.line_width,
            "axes.edgecolor": style.foreground,
            "axes.unicode_minus": False,
            "text.color": style.foreground,
            "axes.labelcolor": style.foreground,
            "xtick.color": style.foreground,
            "ytick.color": style.foreground,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
            "svg.fonttype": "none",
            "figure.facecolor": style.background,
            "savefig.facecolor": style.background,
            "savefig.bbox": "tight",
            "savefig.pad_inches": 0.03,
        }
    )


def create_canvas(
    width: float = 7.0,
    height: float = 4.2,
    xlim: tuple[float, float] = (0.0, 10.0),
    ylim: tuple[float, float] = (0.0, 6.0),
) -> tuple[plt.Figure, Axes]:
    """Create a blank metric-like drawing canvas with hidden axes."""

    fig, ax = plt.subplots(figsize=(width, height))
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.set_aspect("equal")
    ax.axis("off")
    return fig, ax


def create_figure_from_spec(spec: FigureSpec) -> tuple[plt.Figure, Axes]:
    """Create a drawing canvas from a reusable FigureSpec."""

    return create_canvas(width=spec.width, height=spec.height, xlim=spec.xlim, ylim=spec.ylim)


def add_reference_image(
    ax: Axes,
    image_path: str | Path,
    *,
    extent: tuple[float, float, float, float] | None = None,
    alpha: float = 0.18,
    zorder: int = -5,
) -> object:
    """Place a faint reference image behind vector redraw elements.

    This helper is intended for tracing and coordinate alignment. Set
    `alpha=0` or remove the call before final manuscript export when the
    source reference should not appear in the output figure.
    """

    image = mpimg.imread(Path(image_path))
    if extent is None:
        x0, x1 = ax.get_xlim()
        y0, y1 = ax.get_ylim()
        extent = (x0, x1, y0, y1)
    return ax.imshow(image, extent=extent, origin="upper", aspect="auto", alpha=alpha, zorder=zorder)


def draw_reference_rect_guides(
    ax: Axes,
    rects: dict[str, tuple[float, float, float, float]],
    *,
    show_labels: bool = True,
    facecolor: str = "#FFFFFF",
    edgecolor: str = "#8A8F98",
    textcolor: str = "#4E5968",
    alpha: float = 0.18,
    linewidth: float = 0.8,
    fontsize: float = 5.6,
    radius: float = 0.04,
    zorder: int = 12,
) -> list[FancyBboxPatch]:
    """Draw optional draft guide boxes from measured reference rectangles.

    This is a tracing aid for generated redraw scripts. Keep it disabled in
    final manuscript exports, or use it only while validating `REFERENCE_RECTS`
    geometry against a supplied reference image.
    """

    if linewidth <= 0:
        raise ValueError("linewidth must be positive")
    if alpha < 0 or alpha > 1:
        raise ValueError("alpha must be between 0 and 1")
    artists: list[FancyBboxPatch] = []
    for label, rect in rects.items():
        if len(rect) != 4:
            raise ValueError("reference rectangles must be (x, y, width, height)")
        x, y, width, height = rect
        if width <= 0 or height <= 0:
            raise ValueError("reference rectangle width and height must be positive")
        artists.append(
            draw_box(
                ax,
                (x, y),
                width,
                height,
                label.replace("_", " ") if show_labels else "",
                facecolor=facecolor,
                edgecolor=edgecolor,
                textcolor=textcolor,
                radius=radius,
                linewidth=linewidth,
                fontsize=fontsize,
                alpha=alpha,
                zorder=zorder,
            )
        )
    return artists


def draw_image_panel(
    ax: Axes,
    image: str | Path | np.ndarray,
    xy: tuple[float, float],
    width: float,
    height: float,
    *,
    title: str = "",
    cmap: str | None = None,
    frame: bool = True,
    edgecolor: str = "#2f3a45",
    linewidth: float = 0.8,
    title_color: str = DEFAULT_PALETTE["dark"],
    title_fontsize: float = 7.0,
    scale_bar: tuple[float, str] | None = None,
    scale_bar_color: str = "#ffffff",
    scale_bar_linewidth: float = 1.4,
    scale_bar_fontsize: float = 5.8,
    padding: float = 0.12,
) -> list[object]:
    """Draw a raster image panel inside a vector schematic canvas.

    Use this for microscopy images, photos, heatmaps, or screenshots that need
    a consistent frame, title, and optional in-panel scale bar.
    """

    image_data = mpimg.imread(Path(image)) if isinstance(image, str | Path) else np.asarray(image)
    x0, y0 = xy
    extent = (x0, x0 + width, y0, y0 + height)
    artists: list[object] = []

    image_artist = ax.imshow(image_data, extent=extent, origin="upper", aspect="auto", cmap=cmap, zorder=2)
    artists.append(image_artist)

    if frame:
        frame_patch = Rectangle(xy, width, height, facecolor="none", edgecolor=edgecolor, linewidth=linewidth, zorder=4)
        ax.add_patch(frame_patch)
        artists.append(frame_patch)

    if title:
        title_artist = ax.text(
            x0,
            y0 + height + padding * 0.65,
            title,
            ha="left",
            va="bottom",
            fontsize=title_fontsize,
            color=title_color,
            zorder=5,
        )
        artists.append(title_artist)

    if scale_bar is not None:
        bar_length, bar_label = scale_bar
        if bar_length <= 0:
            raise ValueError("scale bar length must be positive")
        if bar_length > width - 2 * padding:
            raise ValueError("scale bar length must fit inside the image panel")
        bar_x1 = x0 + width - padding
        bar_x0 = bar_x1 - bar_length
        bar_y = y0 + padding
        (bar_line,) = ax.plot(
            [bar_x0, bar_x1],
            [bar_y, bar_y],
            color=scale_bar_color,
            linewidth=scale_bar_linewidth,
            solid_capstyle="butt",
            zorder=5,
        )
        artists.append(bar_line)
        label_artist = ax.text(
            (bar_x0 + bar_x1) / 2,
            bar_y + padding * 0.55,
            bar_label,
            ha="center",
            va="bottom",
            fontsize=scale_bar_fontsize,
            color=scale_bar_color,
            zorder=5,
        )
        artists.append(label_artist)

    return artists


def draw_colorbar(
    ax: Axes,
    xy: tuple[float, float],
    width: float,
    height: float,
    *,
    cmap: str = "viridis",
    vmin: float = 0.0,
    vmax: float = 1.0,
    orientation: str = "vertical",
    label: str = "",
    tick_labels: Sequence[str] | None = None,
    tick_count: int = 3,
    edgecolor: str = "#2f3a45",
    linewidth: float = 0.6,
    fontsize: float = 6.2,
    label_fontsize: float = 6.6,
    textcolor: str = DEFAULT_PALETTE["dark"],
    padding: float = 0.08,
) -> list[object]:
    """Draw a compact standalone colorbar inside a schematic canvas."""

    if width <= 0 or height <= 0:
        raise ValueError("colorbar width and height must be positive")
    if vmax <= vmin:
        raise ValueError("vmax must be greater than vmin")
    if orientation not in {"vertical", "horizontal"}:
        raise ValueError("orientation must be 'vertical' or 'horizontal'")
    if tick_count < 2:
        raise ValueError("tick_count must be at least 2")

    x0, y0 = xy
    artists: list[object] = []
    gradient = np.linspace(0, 1, 256).reshape(-1, 1) if orientation == "vertical" else np.linspace(0, 1, 256).reshape(1, -1)
    image_artist = ax.imshow(
        gradient,
        extent=(x0, x0 + width, y0, y0 + height),
        origin="lower",
        aspect="auto",
        cmap=cmap,
        zorder=4,
    )
    artists.append(image_artist)

    frame = Rectangle((x0, y0), width, height, facecolor="none", edgecolor=edgecolor, linewidth=linewidth, zorder=5)
    ax.add_patch(frame)
    artists.append(frame)

    if tick_labels is None:
        values = np.linspace(vmin, vmax, tick_count)
        tick_labels = [f"{value:g}" for value in values]
    else:
        tick_count = len(tick_labels)
        if tick_count < 2:
            raise ValueError("tick_labels must include at least two labels")

    for index, tick_label in enumerate(tick_labels):
        fraction = index / (tick_count - 1)
        if orientation == "vertical":
            tick_y = y0 + fraction * height
            (tick_line,) = ax.plot([x0 + width, x0 + width + padding * 0.45], [tick_y, tick_y], color=edgecolor, linewidth=linewidth, zorder=5)
            artists.append(tick_line)
            text_artist = ax.text(
                x0 + width + padding * 0.75,
                tick_y,
                tick_label,
                ha="left",
                va="center",
                fontsize=fontsize,
                color=textcolor,
                zorder=6,
            )
        else:
            tick_x = x0 + fraction * width
            (tick_line,) = ax.plot([tick_x, tick_x], [y0, y0 - padding * 0.45], color=edgecolor, linewidth=linewidth, zorder=5)
            artists.append(tick_line)
            text_artist = ax.text(
                tick_x,
                y0 - padding * 0.75,
                tick_label,
                ha="center",
                va="top",
                fontsize=fontsize,
                color=textcolor,
                zorder=6,
            )
        artists.append(text_artist)

    if label:
        if orientation == "vertical":
            label_artist = ax.text(
                x0 + width / 2,
                y0 + height + padding,
                label,
                ha="center",
                va="bottom",
                fontsize=label_fontsize,
                color=textcolor,
                zorder=6,
            )
        else:
            label_artist = ax.text(
                x0 + width + padding,
                y0 + height / 2,
                label,
                ha="left",
                va="center",
                fontsize=label_fontsize,
                color=textcolor,
                zorder=6,
            )
        artists.append(label_artist)

    return artists


def draw_inset_connector(
    ax: Axes,
    source_rect: tuple[float, float, float, float],
    target_rect: tuple[float, float, float, float],
    *,
    source_corners: tuple[str, str] = ("top_right", "bottom_right"),
    target_corners: tuple[str, str] = ("top_left", "bottom_left"),
    source_edgecolor: str = DEFAULT_PALETTE["red"],
    target_edgecolor: str = "#2f3a45",
    connector_color: str = "#5f6368",
    linewidth: float = 0.9,
    linestyle: str = "--",
    source_facecolor: str = "none",
    target_facecolor: str = "none",
    alpha: float = 1.0,
) -> list[object]:
    """Draw source/target inset boxes with connector lines between corners."""

    def rect_patch(rect: tuple[float, float, float, float], edgecolor: str, facecolor: str) -> Rectangle:
        x, y, width, height = rect
        if width <= 0 or height <= 0:
            raise ValueError("inset connector rectangles must have positive width and height")
        patch = Rectangle(
            (x, y),
            width,
            height,
            facecolor=facecolor,
            edgecolor=edgecolor,
            linewidth=linewidth,
            linestyle=linestyle,
            alpha=alpha,
            zorder=7,
        )
        ax.add_patch(patch)
        return patch

    def corner(rect: tuple[float, float, float, float], name: str) -> tuple[float, float]:
        x, y, width, height = rect
        corners = {
            "bottom_left": (x, y),
            "bottom_right": (x + width, y),
            "top_left": (x, y + height),
            "top_right": (x + width, y + height),
        }
        if name not in corners:
            raise ValueError(f"unknown inset connector corner: {name}")
        return corners[name]

    artists: list[object] = [
        rect_patch(source_rect, source_edgecolor, source_facecolor),
        rect_patch(target_rect, target_edgecolor, target_facecolor),
    ]

    if len(source_corners) != len(target_corners):
        raise ValueError("source_corners and target_corners must have the same length")

    for source_corner, target_corner in zip(source_corners, target_corners):
        start = corner(source_rect, source_corner)
        end = corner(target_rect, target_corner)
        (line,) = ax.plot(
            [start[0], end[0]],
            [start[1], end[1]],
            color=connector_color,
            linewidth=linewidth,
            linestyle=linestyle,
            alpha=alpha,
            zorder=6,
        )
        artists.append(line)

    return artists


def draw_zoom_inset(
    ax: Axes,
    image: str | Path | np.ndarray,
    source_rect: tuple[float, float, float, float],
    target_rect: tuple[float, float, float, float],
    *,
    title: str = "",
    cmap: str | None = None,
    scale_bar: tuple[float, str] | None = None,
    source_corners: tuple[str, str] = ("top_right", "bottom_right"),
    target_corners: tuple[str, str] = ("top_left", "bottom_left"),
    source_edgecolor: str = DEFAULT_PALETTE["red"],
    target_edgecolor: str = "#2f3a45",
    connector_color: str = "#5f6368",
    linewidth: float = 0.9,
    linestyle: str = "--",
    title_fontsize: float = 7.0,
    scale_bar_color: str = "#ffffff",
    padding: float = 0.12,
) -> list[object]:
    """Draw a manuscript-style zoom inset with ROI box and connector lines.

    Use this when a reference figure contains a highlighted region in a main
    microscopy/photo/schematic panel and a nearby magnified view. The caller
    controls both rectangles in data coordinates so the layout remains easy to
    refine after tracing a reference image.
    """

    sx, sy, source_width, source_height = source_rect
    tx, ty, target_width, target_height = target_rect
    if source_width <= 0 or source_height <= 0:
        raise ValueError("zoom source rectangle must have positive width and height")
    if target_width <= 0 or target_height <= 0:
        raise ValueError("zoom target rectangle must have positive width and height")

    artists = draw_image_panel(
        ax,
        image,
        (tx, ty),
        target_width,
        target_height,
        title=title,
        cmap=cmap,
        frame=False,
        title_fontsize=title_fontsize,
        scale_bar=scale_bar,
        scale_bar_color=scale_bar_color,
        padding=padding,
    )
    artists.extend(
        draw_inset_connector(
            ax,
            (sx, sy, source_width, source_height),
            (tx, ty, target_width, target_height),
            source_corners=source_corners,
            target_corners=target_corners,
            source_edgecolor=source_edgecolor,
            target_edgecolor=target_edgecolor,
            connector_color=connector_color,
            linewidth=linewidth,
            linestyle=linestyle,
        )
    )
    return artists


def build_panel_layout(spec: PanelLayoutSpec) -> tuple[PanelRegion, ...]:
    """Compute reusable panel bounds without drawing anything."""

    if spec.rows <= 0 or spec.cols <= 0:
        raise ValueError("panel layout rows and cols must be positive")
    width, height = spec.panel_size
    if width <= 0 or height <= 0:
        raise ValueError("panel layout panel_size values must be positive")
    gap_x, gap_y = spec.gap
    if gap_x < 0 or gap_y < 0:
        raise ValueError("panel layout gaps cannot be negative")
    left_pad, bottom_pad, right_pad, top_pad = spec.padding
    if min(spec.padding) < 0:
        raise ValueError("panel layout padding cannot be negative")
    inner_width = width - left_pad - right_pad
    inner_height = height - bottom_pad - top_pad
    if inner_width <= 0 or inner_height <= 0:
        raise ValueError("panel layout padding must leave positive inner bounds")

    x0, y0 = spec.origin
    regions: list[PanelRegion] = []
    for row in range(spec.rows):
        for col in range(spec.cols):
            index = row * spec.cols + col
            x = x0 + col * (width + gap_x)
            y = y0 + (spec.rows - 1 - row) * (height + gap_y)
            label = spec.labels[index] if index < len(spec.labels) else ""
            regions.append(
                PanelRegion(
                    index=index,
                    row=row,
                    col=col,
                    label=label,
                    xy=(x, y),
                    width=width,
                    height=height,
                    inner_xy=(x + left_pad, y + bottom_pad),
                    inner_width=inner_width,
                    inner_height=inner_height,
                )
            )
    return tuple(regions)


def get_panel_region(regions: Sequence[PanelRegion], key: int | str) -> PanelRegion:
    """Return one panel region by zero-based index or label."""

    if isinstance(key, int):
        for region in regions:
            if region.index == key:
                return region
    else:
        for region in regions:
            if region.label == key:
                return region
    raise KeyError(f"Unknown panel region: {key!r}")


def panel_region_to_figure_bounds(ax: Axes, region: PanelRegion, *, use_inner: bool = True) -> tuple[float, float, float, float]:
    """Convert a panel region from data coordinates to figure coordinates."""

    rect = region.inner_rect if use_inner else region.rect
    x, y, width, height = rect
    if width <= 0 or height <= 0:
        raise ValueError("panel region bounds must have positive width and height")
    display_points = ax.transData.transform(((x, y), (x + width, y + height)))
    figure_points = ax.figure.transFigure.inverted().transform(display_points)
    left = float(min(figure_points[0][0], figure_points[1][0]))
    bottom = float(min(figure_points[0][1], figure_points[1][1]))
    right = float(max(figure_points[0][0], figure_points[1][0]))
    top = float(max(figure_points[0][1], figure_points[1][1]))
    return (left, bottom, right - left, top - bottom)


def create_panel_axes(
    ax: Axes,
    region: PanelRegion,
    *,
    use_inner: bool = True,
    projection: str | None = None,
    **kwargs,
) -> Axes:
    """Create a real matplotlib Axes inside a computed panel region."""

    bounds = panel_region_to_figure_bounds(ax, region, use_inner=use_inner)
    if projection is not None:
        kwargs["projection"] = projection
    return ax.figure.add_axes(bounds, **kwargs)


def draw_panel_grid(
    ax: Axes,
    origin: tuple[float, float],
    *,
    rows: int,
    cols: int,
    panel_size: tuple[float, float],
    gap: tuple[float, float] = (0.3, 0.3),
    labels: Sequence[str] | None = None,
    facecolor: str = "none",
    edgecolor: str = "#D9DEE5",
    linewidth: float = 0.8,
    label_color: str = DEFAULT_PALETTE["dark"],
    label_fontsize: float = 9.0,
    label_offset: tuple[float, float] = (-0.08, 0.08),
    zorder: int = 1,
) -> list[dict]:
    """Draw a reusable multi-panel layout grid and return panel metadata.

    The origin is the lower-left corner of the bottom-left panel. Returned
    metadata can be used to position image panels, schematic elements, or data
    plots inside each panel.
    """

    layout_spec = PanelLayoutSpec(origin=origin, rows=rows, cols=cols, panel_size=panel_size, gap=gap, labels=tuple(labels or ()))
    regions = build_panel_layout(layout_spec)
    width, height = panel_size
    label_list = list(labels) if labels is not None else []
    panels: list[dict] = []

    for region in regions:
        index = region.index
        x, y = region.xy
        patch = Rectangle(
            (x, y),
            width,
            height,
            facecolor=facecolor,
            edgecolor=edgecolor,
            linewidth=linewidth,
            zorder=zorder,
        )
        ax.add_patch(patch)

        text_artist = None
        if index < len(label_list) and label_list[index]:
            text_artist = ax.text(
                x + label_offset[0],
                y + height + label_offset[1],
                label_list[index],
                ha="left",
                va="bottom",
                fontsize=label_fontsize,
                fontweight="bold",
                color=label_color,
                zorder=zorder + 1,
            )

        panels.append(
            {
                "index": index,
                "row": region.row,
                "col": region.col,
                "xy": region.xy,
                "width": width,
                "height": height,
                "center": region.center,
                "inner_xy": region.inner_xy,
                "inner_width": region.inner_width,
                "inner_height": region.inner_height,
                "inner_rect": region.inner_rect,
                "region": region,
                "patch": patch,
                "label_artist": text_artist,
            }
        )

    return panels


def draw_panel_layout(
    ax: Axes,
    spec: PanelLayoutSpec,
    *,
    facecolor: str = "none",
    edgecolor: str = "#D9DEE5",
    linewidth: float = 0.8,
    label_color: str = DEFAULT_PALETTE["dark"],
    label_fontsize: float = 9.0,
    label_offset: tuple[float, float] = (-0.08, 0.08),
    zorder: int = 1,
) -> tuple[PanelRegion, ...]:
    """Draw a PanelLayoutSpec and return computed panel regions."""

    regions = build_panel_layout(spec)
    for region in regions:
        patch = Rectangle(
            region.xy,
            region.width,
            region.height,
            facecolor=facecolor,
            edgecolor=edgecolor,
            linewidth=linewidth,
            zorder=zorder,
        )
        ax.add_patch(patch)
        if region.label:
            ax.text(
                region.xy[0] + label_offset[0],
                region.xy[1] + region.height + label_offset[1],
                region.label,
                ha="left",
                va="bottom",
                fontsize=label_fontsize,
                fontweight="bold",
                color=label_color,
                zorder=zorder + 1,
            )
    return regions


def add_trace_grid(
    ax: Axes,
    *,
    x_step: float = 1.0,
    y_step: float = 1.0,
    color: str = "#B8C2CC",
    linewidth: float = 0.45,
    alpha: float = 0.45,
    label: bool = True,
    fontsize: float = 5.5,
) -> None:
    """Add a light coordinate grid for measuring reference-image geometry."""

    if x_step <= 0 or y_step <= 0:
        raise ValueError("x_step and y_step must be positive")

    x0, x1 = ax.get_xlim()
    y0, y1 = ax.get_ylim()
    x_values = np.arange(np.ceil(x0 / x_step) * x_step, x1 + x_step * 0.5, x_step)
    y_values = np.arange(np.ceil(y0 / y_step) * y_step, y1 + y_step * 0.5, y_step)

    for x in x_values:
        ax.plot([x, x], [y0, y1], color=color, linewidth=linewidth, alpha=alpha, zorder=20)
        if label:
            ax.text(x, y0, f"{x:g}", ha="center", va="bottom", fontsize=fontsize, color=color, alpha=alpha, zorder=21)
    for y in y_values:
        ax.plot([x0, x1], [y, y], color=color, linewidth=linewidth, alpha=alpha, zorder=20)
        if label:
            ax.text(x0, y, f"{y:g}", ha="left", va="center", fontsize=fontsize, color=color, alpha=alpha, zorder=21)


def create_plot_figure_from_spec(spec: FigureSpec) -> tuple[plt.Figure, Axes]:
    """Create a standard data-plot canvas with visible axes."""

    fig, ax = plt.subplots(figsize=(spec.width, spec.height))
    return fig, ax


def style_data_axes(
    ax: Axes,
    *,
    xlabel: str = "",
    ylabel: str = "",
    title: str = "",
    grid: bool = True,
    spine_color: str = DEFAULT_PALETTE["dark"],
    grid_color: str = "#E6EAF0",
    label_size: float = 8.0,
    tick_size: float = 7.0,
) -> None:
    """Apply clean manuscript-style axis formatting to a data plot."""

    ax.set_xlabel(xlabel, fontsize=label_size)
    ax.set_ylabel(ylabel, fontsize=label_size)
    if title:
        ax.set_title(title, fontsize=label_size + 1, fontweight="bold", pad=6)
    ax.tick_params(axis="both", labelsize=tick_size, length=3, width=0.8, color=spine_color)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(spine_color)
    ax.spines["bottom"].set_color(spine_color)
    ax.spines["left"].set_linewidth(0.9)
    ax.spines["bottom"].set_linewidth(0.9)
    if grid:
        ax.grid(True, axis="y", color=grid_color, linewidth=0.6)
        ax.set_axisbelow(True)


def plot_line_series(
    ax: Axes,
    x: Sequence[float],
    y: Sequence[float],
    *,
    label: str | None = None,
    color: str = DEFAULT_PALETTE["blue"],
    linewidth: float = 1.4,
    marker: str | None = None,
) -> None:
    """Plot one line series with project-default line styling."""

    ax.plot(x, y, label=label, color=color, linewidth=linewidth, marker=marker, markersize=3.5)


def plot_confidence_band(
    ax: Axes,
    x: Sequence[float],
    lower: Sequence[float],
    upper: Sequence[float],
    *,
    label: str | None = None,
    color: str = DEFAULT_PALETTE["blue"],
    alpha: float = 0.18,
    linewidth: float = 0.0,
    zorder: int = 1,
) -> object:
    """Plot a translucent uncertainty band between lower and upper bounds."""

    x_arr = np.asarray(x)
    lower_arr = np.asarray(lower)
    upper_arr = np.asarray(upper)
    if x_arr.shape != lower_arr.shape or x_arr.shape != upper_arr.shape:
        raise ValueError("x, lower, and upper must have matching shapes")
    if np.any(upper_arr < lower_arr):
        raise ValueError("upper values must be greater than or equal to lower values")

    return ax.fill_between(
        x_arr,
        lower_arr,
        upper_arr,
        label=label,
        color=color,
        alpha=alpha,
        linewidth=linewidth,
        zorder=zorder,
    )


def plot_scatter_series(
    ax: Axes,
    x: Sequence[float],
    y: Sequence[float],
    *,
    label: str | None = None,
    color: str = DEFAULT_PALETTE["teal"],
    size: float = 18.0,
    edgecolor: str = "white",
) -> None:
    """Plot one scatter series with clean marker edges."""

    ax.scatter(x, y, label=label, s=size, color=color, edgecolor=edgecolor, linewidth=0.6, zorder=3)


def plot_bar_series(
    ax: Axes,
    labels: Sequence[str],
    values: Sequence[float],
    *,
    color: str = DEFAULT_PALETTE["orange"],
    edgecolor: str = DEFAULT_PALETTE["dark"],
    width: float = 0.65,
) -> None:
    """Plot a compact bar series using categorical labels."""

    positions = np.arange(len(labels))
    ax.bar(positions, values, width=width, color=color, edgecolor=edgecolor, linewidth=0.8)
    ax.set_xticks(positions)
    ax.set_xticklabels(labels)


def plot_stacked_bar_series(
    ax: Axes,
    labels: Sequence[str],
    values: Sequence[Sequence[float]],
    stack_labels: Sequence[str],
    *,
    colors: Sequence[str] | None = None,
    edgecolor: str = "#ffffff",
    width: float = 0.65,
    linewidth: float = 0.7,
    legend: bool = True,
) -> list[object]:
    """Plot stacked bars for composition, contribution, or fraction data."""

    value_array = np.asarray(values, dtype=float)
    if value_array.ndim != 2 or value_array.size == 0:
        raise ValueError("stacked bar values must be a non-empty 2D array")
    if value_array.shape[0] != len(labels):
        raise ValueError("stacked bar labels must match the number of rows")
    if value_array.shape[1] != len(stack_labels):
        raise ValueError("stack_labels must match the number of stacked columns")

    palette = colors or (
        DEFAULT_PALETTE["blue"],
        DEFAULT_PALETTE["teal"],
        DEFAULT_PALETTE["orange"],
        DEFAULT_PALETTE["red"],
        DEFAULT_PALETTE["purple"],
    )
    if len(palette) < value_array.shape[1]:
        raise ValueError("not enough colors for stacked bar columns")

    positions = np.arange(len(labels))
    bottoms = np.zeros(len(labels))
    containers: list[object] = []
    for index, stack_label in enumerate(stack_labels):
        container = ax.bar(
            positions,
            value_array[:, index],
            width=width,
            bottom=bottoms,
            color=palette[index],
            edgecolor=edgecolor,
            linewidth=linewidth,
            label=stack_label,
        )
        containers.append(container)
        bottoms = bottoms + value_array[:, index]

    ax.set_xticks(positions)
    ax.set_xticklabels(labels)
    if legend:
        ax.legend(frameon=False, fontsize=6.5, loc="best")
    return containers


def plot_grouped_bar_series(
    ax: Axes,
    labels: Sequence[str],
    values: Sequence[Sequence[float]],
    series_labels: Sequence[str],
    *,
    colors: Sequence[str] | None = None,
    edgecolor: str = DEFAULT_PALETTE["dark"],
    group_width: float = 0.72,
    linewidth: float = 0.75,
    legend: bool = True,
) -> list[object]:
    """Plot grouped bars for side-by-side condition or metric comparisons."""

    value_array = np.asarray(values, dtype=float)
    if value_array.ndim != 2 or value_array.size == 0:
        raise ValueError("grouped bar values must be a non-empty 2D array")
    if value_array.shape[0] != len(labels):
        raise ValueError("grouped bar labels must match the number of rows")
    if value_array.shape[1] != len(series_labels):
        raise ValueError("series_labels must match the number of grouped columns")

    palette = colors or (
        DEFAULT_PALETTE["blue"],
        DEFAULT_PALETTE["teal"],
        DEFAULT_PALETTE["orange"],
        DEFAULT_PALETTE["red"],
        DEFAULT_PALETTE["purple"],
    )
    if len(palette) < value_array.shape[1]:
        raise ValueError("not enough colors for grouped bar columns")

    positions = np.arange(len(labels))
    bar_width = group_width / value_array.shape[1]
    offsets = (np.arange(value_array.shape[1]) - (value_array.shape[1] - 1) / 2) * bar_width
    containers: list[object] = []
    for index, series_label in enumerate(series_labels):
        container = ax.bar(
            positions + offsets[index],
            value_array[:, index],
            width=bar_width * 0.92,
            color=palette[index],
            edgecolor=edgecolor,
            linewidth=linewidth,
            label=series_label,
        )
        containers.append(container)

    ax.set_xticks(positions)
    ax.set_xticklabels(labels)
    if legend:
        ax.legend(frameon=False, fontsize=6.5, loc="best")
    return containers


def plot_box_series(
    ax: Axes,
    data: Sequence[Sequence[float]],
    labels: Sequence[str],
    *,
    facecolor: str = "#E8F1FB",
    edgecolor: str = DEFAULT_PALETTE["dark"],
    median_color: str = DEFAULT_PALETTE["red"],
    scatter: bool = True,
    scatter_color: str = DEFAULT_PALETTE["teal"],
    width: float = 0.55,
    linewidth: float = 0.9,
) -> dict[str, list[object]]:
    """Plot compact manuscript-style box plots with optional sample points."""

    groups = [np.asarray(group, dtype=float) for group in data]
    if not groups:
        raise ValueError("box plot data requires at least one group")
    if len(groups) != len(labels):
        raise ValueError("box plot labels must match the number of groups")
    if any(group.size == 0 for group in groups):
        raise ValueError("box plot groups must not be empty")

    positions = np.arange(1, len(groups) + 1)
    box_artists = ax.boxplot(
        groups,
        positions=positions,
        widths=width,
        patch_artist=True,
        showfliers=False,
        boxprops={"facecolor": facecolor, "edgecolor": edgecolor, "linewidth": linewidth},
        whiskerprops={"color": edgecolor, "linewidth": linewidth},
        capprops={"color": edgecolor, "linewidth": linewidth},
        medianprops={"color": median_color, "linewidth": linewidth + 0.2},
    )
    ax.set_xticks(positions)
    ax.set_xticklabels(labels)

    if scatter:
        for index, group in enumerate(groups, start=1):
            if group.size == 1:
                jitter = np.array([0.0])
            else:
                jitter = np.linspace(-0.11, 0.11, group.size)
            ax.scatter(
                np.full(group.size, index) + jitter,
                group,
                s=14,
                color=scatter_color,
                edgecolor="white",
                linewidth=0.5,
                zorder=4,
            )
    return box_artists


def plot_violin_series(
    ax: Axes,
    data: Sequence[Sequence[float]],
    labels: Sequence[str],
    *,
    facecolor: str = "#E8F1FB",
    edgecolor: str = DEFAULT_PALETTE["dark"],
    median_color: str = DEFAULT_PALETTE["red"],
    width: float = 0.7,
    alpha: float = 0.85,
    linewidth: float = 0.8,
    show_medians: bool = True,
) -> dict[str, object]:
    """Plot compact manuscript-style violin distributions."""

    groups = [np.asarray(group, dtype=float) for group in data]
    if not groups:
        raise ValueError("violin plot data requires at least one group")
    if len(groups) != len(labels):
        raise ValueError("violin plot labels must match the number of groups")
    if any(group.size == 0 for group in groups):
        raise ValueError("violin plot groups must not be empty")

    positions = np.arange(1, len(groups) + 1)
    artists = ax.violinplot(
        groups,
        positions=positions,
        widths=width,
        showmeans=False,
        showmedians=show_medians,
        showextrema=False,
    )
    for body in artists["bodies"]:
        body.set_facecolor(facecolor)
        body.set_edgecolor(edgecolor)
        body.set_alpha(alpha)
        body.set_linewidth(linewidth)
    if show_medians and "cmedians" in artists:
        artists["cmedians"].set_color(median_color)
        artists["cmedians"].set_linewidth(linewidth + 0.2)

    ax.set_xticks(positions)
    ax.set_xticklabels(labels)
    return artists


def plot_histogram_series(
    ax: Axes,
    values: Sequence[float],
    *,
    bins: int | Sequence[float] = 20,
    density: bool = False,
    label: str | None = None,
    color: str = DEFAULT_PALETTE["blue"],
    edgecolor: str = "#ffffff",
    alpha: float = 0.82,
    linewidth: float = 0.6,
) -> tuple[np.ndarray, np.ndarray, object]:
    """Plot a clean histogram for particle sizes, residuals, or distributions."""

    data = np.asarray(values, dtype=float)
    if data.ndim != 1 or data.size == 0:
        raise ValueError("histogram values must be a non-empty 1D sequence")
    if isinstance(bins, int) and bins <= 0:
        raise ValueError("histogram bin count must be positive")

    counts, bin_edges, patches = ax.hist(
        data,
        bins=bins,
        density=density,
        label=label,
        color=color,
        edgecolor=edgecolor,
        alpha=alpha,
        linewidth=linewidth,
    )
    if label:
        ax.legend(frameon=False, fontsize=6.5, loc="best")
    return counts, bin_edges, patches


def plot_radar_series(
    ax: Axes,
    metrics: Sequence[str],
    series: Sequence[dict[str, object]],
    *,
    rlim: tuple[float, float] = (0.0, 1.0),
    fill_alpha: float = 0.14,
    linewidth: float = 1.2,
    fontsize: float = 6.6,
    grid_color: str = "#DDE3EA",
) -> list[object]:
    """Plot manuscript-style radar/spider series on a polar axis."""

    if getattr(ax, "name", "") != "polar":
        raise ValueError("radar plots require a polar axis")
    if len(metrics) < 3:
        raise ValueError("radar plots require at least three metrics")
    if not series:
        raise ValueError("radar plots require at least one series")

    angles = np.linspace(0, 2 * np.pi, len(metrics), endpoint=False)
    closed_angles = np.concatenate([angles, [angles[0]]])
    artists: list[object] = []

    for item in series:
        values = np.asarray(item.get("values"), dtype=float)
        if values.shape != (len(metrics),):
            raise ValueError("each radar series must provide one value per metric")
        closed_values = np.concatenate([values, [values[0]]])
        color = str(item.get("color", DEFAULT_PALETTE["blue"]))
        label = str(item.get("label", ""))
        (line,) = ax.plot(closed_angles, closed_values, color=color, linewidth=linewidth, label=label)
        artists.append(line)
        fill = ax.fill(closed_angles, closed_values, color=color, alpha=float(item.get("alpha", fill_alpha)), linewidth=0)
        artists.extend(fill)

    ax.set_xticks(angles)
    ax.set_xticklabels(metrics, fontsize=fontsize)
    ax.set_ylim(*rlim)
    ax.tick_params(axis="y", labelsize=fontsize - 0.6, pad=1)
    ax.grid(True, color=grid_color, linewidth=0.7)
    ax.spines["polar"].set_color(grid_color)
    ax.spines["polar"].set_linewidth(0.8)
    if any(item.get("label") for item in series):
        ax.legend(frameon=False, fontsize=fontsize, loc="upper right", bbox_to_anchor=(1.2, 1.12))
    return artists


def plot_errorbar_series(
    ax: Axes,
    x: Sequence[float],
    y: Sequence[float],
    yerr: Sequence[float] | float,
    *,
    xerr: Sequence[float] | float | None = None,
    label: str | None = None,
    color: str = DEFAULT_PALETTE["blue"],
    marker: str = "o",
    linestyle: str = "none",
    markersize: float = 4.0,
    linewidth: float = 1.0,
    capsize: float = 3.0,
    edgecolor: str = "white",
) -> object:
    """Plot a manuscript-style series with symmetric error bars."""

    return ax.errorbar(
        x,
        y,
        yerr=yerr,
        xerr=xerr,
        label=label,
        color=color,
        marker=marker,
        linestyle=linestyle,
        markersize=markersize,
        markeredgecolor=edgecolor,
        markeredgewidth=0.6,
        linewidth=linewidth,
        elinewidth=linewidth,
        capsize=capsize,
        capthick=linewidth,
        zorder=4,
    )


def plot_heatmap_matrix(
    ax: Axes,
    matrix: Sequence[Sequence[float]],
    *,
    xlabels: Sequence[str] | None = None,
    ylabels: Sequence[str] | None = None,
    cmap: str = "viridis",
    vmin: float | None = None,
    vmax: float | None = None,
    annotate: bool = False,
    annotation_format: str = "{:.2g}",
    colorbar: bool = True,
    colorbar_label: str = "",
    textcolor: str = DEFAULT_PALETTE["dark"],
    fontsize: float = 6.2,
) -> list[object]:
    """Plot a compact manuscript-style heatmap or matrix panel."""

    values = np.asarray(matrix, dtype=float)
    if values.ndim != 2 or values.size == 0:
        raise ValueError("heatmap matrix must be a non-empty 2D array")
    rows, cols = values.shape
    if xlabels is not None and len(xlabels) != cols:
        raise ValueError("xlabels length must match the number of matrix columns")
    if ylabels is not None and len(ylabels) != rows:
        raise ValueError("ylabels length must match the number of matrix rows")

    image = ax.imshow(values, cmap=cmap, vmin=vmin, vmax=vmax, aspect="auto")
    artists: list[object] = [image]

    ax.set_xticks(np.arange(cols))
    ax.set_yticks(np.arange(rows))
    ax.set_xticklabels(list(xlabels) if xlabels is not None else [str(i + 1) for i in range(cols)])
    ax.set_yticklabels(list(ylabels) if ylabels is not None else [str(i + 1) for i in range(rows)])
    ax.tick_params(axis="both", labelsize=fontsize, length=0)
    for spine in ax.spines.values():
        spine.set_visible(False)

    ax.set_xticks(np.arange(-0.5, cols, 1), minor=True)
    ax.set_yticks(np.arange(-0.5, rows, 1), minor=True)
    ax.grid(which="minor", color="#ffffff", linewidth=0.8)
    ax.tick_params(which="minor", bottom=False, left=False)

    if annotate:
        finite_values = values[np.isfinite(values)]
        threshold = float(np.nanmean(finite_values)) if finite_values.size else 0.0
        for row in range(rows):
            for col in range(cols):
                value = values[row, col]
                label_color = textcolor if value > threshold else "#ffffff"
                text = ax.text(
                    col,
                    row,
                    annotation_format.format(value),
                    ha="center",
                    va="center",
                    fontsize=fontsize,
                    color=label_color,
                    zorder=5,
                )
                artists.append(text)

    if colorbar:
        cbar = ax.figure.colorbar(image, ax=ax, fraction=0.046, pad=0.04)
        cbar.ax.tick_params(labelsize=fontsize, length=2, width=0.6)
        if colorbar_label:
            cbar.set_label(colorbar_label, fontsize=fontsize)
        artists.append(cbar)

    return artists


def annotate_spectrum_peaks(
    ax: Axes,
    peaks: Sequence[dict[str, object] | tuple[float, str]],
    *,
    y_base: float | None = None,
    y_top: float | None = None,
    color: str = DEFAULT_PALETTE["dark"],
    linewidth: float = 0.8,
    linestyle: str = "--",
    label_offset: float = 0.035,
    fontsize: float = 6.2,
    rotation: float = 90.0,
) -> list[object]:
    """Annotate spectrum peak positions with consistent vertical markers."""

    if not peaks:
        raise ValueError("spectrum peak annotation requires at least one peak")

    y_min, y_max = ax.get_ylim()
    y_range = y_max - y_min or 1.0
    base = y_min if y_base is None else y_base
    default_top = y_min + 0.88 * y_range if y_top is None else y_top

    artists: list[object] = []
    for peak in peaks:
        if isinstance(peak, tuple):
            x_pos, label = peak
            top = default_top
        else:
            if "x" not in peak:
                raise ValueError("each spectrum peak dictionary requires an 'x' value")
            x_pos = float(peak["x"])
            label = str(peak.get("label", ""))
            top = float(peak.get("y", default_top))

        line = ax.vlines(
            x_pos,
            base,
            top,
            color=color,
            linewidth=linewidth,
            linestyle=linestyle,
            zorder=5,
        )
        artists.append(line)
        if label:
            text = ax.text(
                x_pos,
                top + label_offset * y_range,
                str(label),
                ha="center",
                va="bottom",
                rotation=rotation,
                rotation_mode="anchor",
                fontsize=fontsize,
                color=color,
                clip_on=False,
                zorder=6,
            )
            artists.append(text)

    return artists


def annotate_significance(
    ax: Axes,
    x0: float,
    x1: float,
    y: float,
    label: str = "*",
    *,
    height: float = 0.08,
    text_offset: float = 0.03,
    color: str = DEFAULT_PALETTE["dark"],
    linewidth: float = 0.9,
    fontsize: float = 7.0,
) -> list[object]:
    """Draw a manuscript-style significance bracket between two groups."""

    if x0 == x1:
        raise ValueError("significance bracket x positions must differ")
    if height <= 0:
        raise ValueError("significance bracket height must be positive")

    (bracket,) = ax.plot(
        [x0, x0, x1, x1],
        [y, y + height, y + height, y],
        color=color,
        linewidth=linewidth,
        solid_capstyle="butt",
        clip_on=False,
        zorder=7,
    )
    text = ax.text(
        (x0 + x1) / 2,
        y + height + text_offset,
        label,
        ha="center",
        va="bottom",
        fontsize=fontsize,
        color=color,
        clip_on=False,
        zorder=8,
    )
    return [bracket, text]


def draw_axis_break(
    ax: Axes,
    position: tuple[float, float],
    *,
    axis: str = "x",
    size: float = 0.12,
    gap: float = 0.08,
    color: str = DEFAULT_PALETTE["dark"],
    linewidth: float = 1.0,
    zorder: int = 8,
) -> list[object]:
    """Draw a compact axis-break mark in data coordinates."""

    if axis not in {"x", "y"}:
        raise ValueError("axis must be 'x' or 'y'")
    if size <= 0 or gap < 0:
        raise ValueError("axis break size must be positive and gap must be non-negative")

    x, y = position
    artists: list[object] = []
    if axis == "x":
        centers = (x - gap / 2, x + gap / 2)
        for center_x in centers:
            (line,) = ax.plot(
                [center_x - size / 2, center_x + size / 2],
                [y - size / 2, y + size / 2],
                color=color,
                linewidth=linewidth,
                solid_capstyle="round",
                clip_on=False,
                zorder=zorder,
            )
            artists.append(line)
    else:
        centers = (y - gap / 2, y + gap / 2)
        for center_y in centers:
            (line,) = ax.plot(
                [x - size / 2, x + size / 2],
                [center_y - size / 2, center_y + size / 2],
                color=color,
                linewidth=linewidth,
                solid_capstyle="round",
                clip_on=False,
                zorder=zorder,
            )
            artists.append(line)

    return artists


def draw_box(
    ax: Axes,
    xy: tuple[float, float],
    width: float,
    height: float,
    text: str = "",
    *,
    facecolor: str = "#ffffff",
    edgecolor: str = DEFAULT_PALETTE["dark"],
    textcolor: str = DEFAULT_PALETTE["dark"],
    radius: float = 0.08,
    linewidth: float = 1.2,
    fontsize: float = 8.0,
    alpha: float = 1.0,
    zorder: int = 3,
) -> FancyBboxPatch:
    """Draw a rounded process box with centered text."""

    patch = FancyBboxPatch(
        xy,
        width,
        height,
        boxstyle=f"round,pad=0.02,rounding_size={radius}",
        linewidth=linewidth,
        edgecolor=edgecolor,
        facecolor=facecolor,
        alpha=alpha,
        zorder=zorder,
    )
    ax.add_patch(patch)
    if text:
        ax.text(
            xy[0] + width / 2,
            xy[1] + height / 2,
            text,
            ha="center",
            va="center",
            color=_resolve_text_color(textcolor, facecolor),
            fontsize=fontsize,
            linespacing=1.15,
            zorder=zorder + 1,
        )
    return patch


def draw_arrow(
    ax: Axes,
    start: tuple[float, float],
    end: tuple[float, float],
    *,
    color: str = DEFAULT_PALETTE["dark"],
    linewidth: float = 1.2,
    mutation_scale: float = 11.0,
    connectionstyle: str = "arc3,rad=0.0",
    alpha: float = 1.0,
    zorder: int = 5,
) -> FancyArrowPatch:
    """Draw a clean vector arrow between two points."""

    arrow = FancyArrowPatch(
        start,
        end,
        arrowstyle="-|>",
        mutation_scale=mutation_scale,
        linewidth=linewidth,
        color=color,
        connectionstyle=connectionstyle,
        shrinkA=2,
        shrinkB=2,
        alpha=alpha,
        zorder=zorder,
    )
    ax.add_patch(arrow)
    return arrow


def draw_curved_arrow(
    ax: Axes,
    start: tuple[float, float],
    end: tuple[float, float],
    *,
    label: str = "",
    rad: float = 0.25,
    arrowstyle: str = "-|>",
    color: str = DEFAULT_PALETTE["dark"],
    linewidth: float = 1.1,
    mutation_scale: float = 11.0,
    label_offset: tuple[float, float] = (0.0, 0.0),
    fontsize: float = 7.0,
) -> list[object]:
    """Draw a curved arrow for cycles, feedback loops, or reaction paths."""

    if start == end:
        raise ValueError("curved arrow start and end points must be different")

    arrow = FancyArrowPatch(
        start,
        end,
        arrowstyle=arrowstyle,
        mutation_scale=mutation_scale,
        linewidth=linewidth,
        color=color,
        connectionstyle=f"arc3,rad={rad}",
        shrinkA=2,
        shrinkB=2,
        zorder=6,
    )
    ax.add_patch(arrow)
    artists: list[object] = [arrow]

    if label:
        midpoint = ((start[0] + end[0]) / 2 + label_offset[0], (start[1] + end[1]) / 2 + label_offset[1])
        text_artist = ax.text(
            midpoint[0],
            midpoint[1],
            label,
            ha="center",
            va="center",
            fontsize=fontsize,
            color=color,
            zorder=7,
        )
        artists.append(text_artist)

    return artists


def draw_wavy_arrow(
    ax: Axes,
    start: tuple[float, float],
    end: tuple[float, float],
    *,
    amplitude: float = 0.08,
    wavelength: float = 0.35,
    phase: float = 0.0,
    color: str = DEFAULT_PALETTE["orange"],
    linewidth: float = 1.1,
    mutation_scale: float = 10.5,
    samples: int = 96,
    label: str = "",
    label_offset: tuple[float, float] = (0.0, 0.16),
    fontsize: float = 6.8,
    zorder: int = 5,
) -> list[object]:
    """Draw a wavy arrow for light, heat, acoustic, or EM-wave inputs."""

    start_array = np.asarray(start, dtype=float)
    end_array = np.asarray(end, dtype=float)
    vector = end_array - start_array
    length = float(np.hypot(vector[0], vector[1]))
    if length == 0:
        raise ValueError("wavy arrow start and end points must be different")
    if amplitude < 0:
        raise ValueError("wavy arrow amplitude cannot be negative")
    if wavelength <= 0:
        raise ValueError("wavy arrow wavelength must be positive")
    if linewidth < 0:
        raise ValueError("wavy arrow linewidth cannot be negative")
    if samples < 8:
        raise ValueError("wavy arrow samples must be at least 8")

    unit = vector / length
    normal = np.asarray([-unit[1], unit[0]])
    distance = np.linspace(0.0, length, int(samples))
    wave = amplitude * np.sin(2 * np.pi * distance / wavelength + phase)
    points = start_array + np.outer(distance, unit) + np.outer(wave, normal)

    (line,) = ax.plot(
        points[:-1, 0],
        points[:-1, 1],
        color=color,
        linewidth=linewidth,
        solid_capstyle="round",
        solid_joinstyle="round",
        zorder=zorder,
    )
    arrow = FancyArrowPatch(
        tuple(points[-2]),
        tuple(end_array),
        arrowstyle="-|>",
        mutation_scale=mutation_scale,
        linewidth=linewidth,
        color=color,
        shrinkA=0,
        shrinkB=0,
        zorder=zorder + 1,
    )
    ax.add_patch(arrow)
    artists: list[object] = [line, arrow]

    if label:
        midpoint = (start_array + end_array) / 2 + np.asarray(label_offset)
        label_artist = ax.text(
            float(midpoint[0]),
            float(midpoint[1]),
            label,
            ha="center",
            va="center",
            fontsize=fontsize,
            color=color,
            zorder=zorder + 2,
        )
        artists.append(label_artist)

    return artists


def draw_vector_field(
    ax: Axes,
    origins: Sequence[tuple[float, float]],
    vectors: Sequence[tuple[float, float]],
    *,
    scale: float = 1.0,
    normalize: bool = False,
    min_length: float = 0.0,
    color: str = DEFAULT_PALETTE["teal"],
    cmap: str | None = None,
    magnitude_range: tuple[float, float] | None = None,
    linewidth: float = 0.9,
    mutation_scale: float = 8.5,
    alpha: float = 1.0,
    zorder: int = 5,
) -> list[FancyArrowPatch]:
    """Draw a compact vector field for flux, diffusion, or flow schematics."""

    if not origins:
        raise ValueError("vector field requires at least one origin")
    if len(origins) != len(vectors):
        raise ValueError("vector field origins and vectors must have the same length")
    if scale <= 0:
        raise ValueError("vector field scale must be positive")
    if min_length < 0:
        raise ValueError("vector field min_length cannot be negative")

    vector_array = np.asarray(vectors, dtype=float)
    magnitudes = np.hypot(vector_array[:, 0], vector_array[:, 1])
    if magnitude_range is not None:
        min_mag, max_mag = magnitude_range
        if min_mag >= max_mag:
            raise ValueError("vector field magnitude_range must increase")
    else:
        nonzero = magnitudes[magnitudes > 0]
        min_mag = float(nonzero.min()) if len(nonzero) else 0.0
        max_mag = float(nonzero.max()) if len(nonzero) else 1.0
        if min_mag == max_mag:
            min_mag = 0.0

    colormap = mpl.colormaps[cmap] if cmap else None
    norm = mpl.colors.Normalize(vmin=min_mag, vmax=max_mag) if colormap else None

    arrows: list[FancyArrowPatch] = []
    for origin, vector, magnitude in zip(origins, vector_array, magnitudes):
        if magnitude <= min_length or magnitude == 0:
            continue
        direction = vector / magnitude if normalize else vector
        end = (float(origin[0] + direction[0] * scale), float(origin[1] + direction[1] * scale))
        arrow_color = colormap(norm(float(magnitude))) if colormap and norm else color
        arrows.append(
            draw_arrow(
                ax,
                origin,
                end,
                color=arrow_color,
                linewidth=linewidth,
                mutation_scale=mutation_scale,
                alpha=alpha,
                zorder=zorder,
            )
        )

    return arrows


def draw_callout(
    ax: Axes,
    text_xy: tuple[float, float],
    target_xy: tuple[float, float],
    text: str,
    *,
    color: str = DEFAULT_PALETTE["dark"],
    fontsize: float = 7.0,
    ha: str = "center",
    va: str = "center",
    connectionstyle: str = "arc3,rad=0.15",
) -> None:
    """Add a labeled callout arrow for explaining a visual feature."""

    ax.annotate(
        text,
        xy=target_xy,
        xytext=text_xy,
        ha=ha,
        va=va,
        fontsize=fontsize,
        color=color,
        arrowprops={
            "arrowstyle": "->",
            "color": color,
            "linewidth": 0.9,
            "shrinkA": 2,
            "shrinkB": 2,
            "connectionstyle": connectionstyle,
        },
    )


def draw_highlight_marker(
    ax: Axes,
    xy: tuple[float, float],
    *,
    radius: float = 0.18,
    size: tuple[float, float] | None = None,
    label: str = "",
    label_xy: tuple[float, float] | None = None,
    facecolor: str = "none",
    edgecolor: str = DEFAULT_PALETTE["red"],
    label_facecolor: str = "#ffffff",
    textcolor: str = DEFAULT_PALETTE["dark"],
    linewidth: float = 1.0,
    linestyle: str = "-",
    alpha: float = 1.0,
    connector: bool = True,
    connectionstyle: str = "arc3,rad=0.0",
    fontsize: float = 6.5,
    zorder: int = 8,
) -> list[object]:
    """Draw an editable circular or elliptical highlight around a feature.

    Use this for active sites, defects, ROI targets, reaction hotspots, or any
    reference figure that encircles a key feature and optionally links it to a
    short label. Set ``size=(width, height)`` for elliptical highlights.
    """

    if radius <= 0:
        raise ValueError("highlight marker radius must be positive")
    if linewidth < 0:
        raise ValueError("highlight marker linewidth cannot be negative")
    if size is not None and (size[0] <= 0 or size[1] <= 0):
        raise ValueError("highlight marker size values must be positive")

    if size is None:
        marker = Circle(
            xy,
            radius,
            facecolor=facecolor,
            edgecolor=edgecolor,
            linewidth=linewidth,
            linestyle=linestyle,
            alpha=alpha,
            zorder=zorder,
        )
    else:
        marker = Ellipse(
            xy,
            width=size[0],
            height=size[1],
            facecolor=facecolor,
            edgecolor=edgecolor,
            linewidth=linewidth,
            linestyle=linestyle,
            alpha=alpha,
            zorder=zorder,
        )
    ax.add_patch(marker)
    artists: list[object] = [marker]

    if label:
        text_xy = label_xy or xy
        if label_xy is not None and connector:
            leader = FancyArrowPatch(
                label_xy,
                xy,
                arrowstyle="-",
                color=edgecolor,
                linewidth=max(linewidth * 0.85, 0.4),
                connectionstyle=connectionstyle,
                zorder=zorder - 1,
            )
            ax.add_patch(leader)
            artists.append(leader)
        label_artist = ax.text(
            text_xy[0],
            text_xy[1],
            label,
            ha="center",
            va="center",
            fontsize=fontsize,
            color=_resolve_text_color(textcolor, label_facecolor),
            bbox={
                "boxstyle": "round,pad=0.16",
                "facecolor": label_facecolor,
                "edgecolor": edgecolor,
                "linewidth": max(linewidth * 0.65, 0.35),
                "alpha": 0.95,
            }
            if label_xy is not None
            else None,
            zorder=zorder + 1,
        )
        artists.append(label_artist)

    return artists


def draw_scale_bar(
    ax: Axes,
    start: tuple[float, float],
    length: float,
    label: str,
    *,
    color: str = DEFAULT_PALETTE["dark"],
    linewidth: float = 1.4,
    tick_height: float = 0.12,
    fontsize: float = 7.0,
) -> None:
    """Draw a publication-style scale bar for microscopy or spatial schematics."""

    x0, y0 = start
    x1 = x0 + length
    ax.plot([x0, x1], [y0, y0], color=color, linewidth=linewidth, solid_capstyle="butt")
    ax.plot([x0, x0], [y0 - tick_height / 2, y0 + tick_height / 2], color=color, linewidth=linewidth)
    ax.plot([x1, x1], [y0 - tick_height / 2, y0 + tick_height / 2], color=color, linewidth=linewidth)
    ax.text((x0 + x1) / 2, y0 - 0.2, label, ha="center", va="top", fontsize=fontsize, color=color)


def draw_dimension_arrow(
    ax: Axes,
    start: tuple[float, float],
    end: tuple[float, float],
    label: str,
    *,
    offset: float = 0.22,
    text_offset: float = 0.08,
    color: str = DEFAULT_PALETTE["dark"],
    linewidth: float = 1.0,
    fontsize: float = 7.0,
    extension: float = 0.16,
    mutation_scale: float = 9.0,
) -> list[object]:
    """Draw a double-headed dimension arrow with optional extension lines.

    The arrow is offset perpendicular to the measured segment, which keeps the
    dimension label readable without covering the object being measured.
    """

    x0, y0 = start
    x1, y1 = end
    dx = x1 - x0
    dy = y1 - y0
    length = float(np.hypot(dx, dy))
    if length == 0:
        raise ValueError("dimension arrow start and end points must be different")

    tangent = np.array([dx, dy]) / length
    normal = np.array([-tangent[1], tangent[0]])
    start_arr = np.array(start, dtype=float)
    end_arr = np.array(end, dtype=float)
    measured_start = start_arr + normal * offset
    measured_end = end_arr + normal * offset

    artists: list[object] = []
    for base, measured in ((start_arr, measured_start), (end_arr, measured_end)):
        line_start = base - normal * extension * 0.25
        line_end = measured + normal * extension
        (line,) = ax.plot(
            [line_start[0], line_end[0]],
            [line_start[1], line_end[1]],
            color=color,
            linewidth=linewidth,
            solid_capstyle="butt",
            zorder=6,
        )
        artists.append(line)

    arrow = FancyArrowPatch(
        tuple(measured_start),
        tuple(measured_end),
        arrowstyle="<->",
        mutation_scale=mutation_scale,
        linewidth=linewidth,
        color=color,
        shrinkA=0,
        shrinkB=0,
        zorder=7,
    )
    ax.add_patch(arrow)
    artists.append(arrow)

    midpoint = (measured_start + measured_end) / 2 + normal * text_offset
    angle = np.degrees(np.arctan2(dy, dx))
    if angle > 90 or angle < -90:
        angle += 180
    text_artist = ax.text(
        midpoint[0],
        midpoint[1],
        label,
        ha="center",
        va="center",
        rotation=angle,
        rotation_mode="anchor",
        fontsize=fontsize,
        color=color,
        zorder=8,
    )
    artists.append(text_artist)
    return artists


def _catmull_rom_chain(points: np.ndarray, samples_per_segment: int) -> tuple[np.ndarray, np.ndarray]:
    """Return a smooth Catmull-Rom path through control points."""

    if len(points) < 3:
        return points[:, 0], points[:, 1]

    samples_per_segment = max(4, int(samples_per_segment))
    padded = np.vstack([points[0], points, points[-1]])
    xs: list[float] = []
    ys: list[float] = []
    for idx in range(1, len(padded) - 2):
        p0, p1, p2, p3 = padded[idx - 1], padded[idx], padded[idx + 1], padded[idx + 2]
        t = np.linspace(0, 1, samples_per_segment, endpoint=False)
        t2 = t * t
        t3 = t2 * t
        segment = 0.5 * (
            (2 * p1)
            + (-p0 + p2) * t[:, None]
            + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2[:, None]
            + (-p0 + 3 * p1 - 3 * p2 + p3) * t3[:, None]
        )
        xs.extend(segment[:, 0])
        ys.extend(segment[:, 1])
    xs.append(float(points[-1, 0]))
    ys.append(float(points[-1, 1]))
    return np.asarray(xs), np.asarray(ys)


def draw_energy_profile(
    ax: Axes,
    points: Sequence[tuple[float, float]],
    *,
    state_labels: Sequence[str] | None = None,
    baseline: float | None = None,
    line_color: str = DEFAULT_PALETTE["purple"],
    fill_color: str | None = "#EEEAF7",
    fill_alpha: float = 0.85,
    linewidth: float = 1.35,
    smooth: bool = True,
    samples_per_segment: int = 28,
    show_axes: bool = True,
    axis_labels: tuple[str, str] = ("Reaction coordinate", "Energy"),
    axis_color: str = DEFAULT_PALETTE["dark"],
    label_offset: tuple[float, float] = (0.0, -0.24),
    fontsize: float = 6.6,
    zorder: int = 4,
) -> list[object]:
    """Draw a schematic reaction-coordinate or energy-profile curve.

    Use this for catalytic cycles, transition-state cartoons, phase-change
    pathways, or review-style mechanism diagrams where exact numeric axes are
    less important than a clean, editable profile shape.
    """

    point_array = np.asarray(points, dtype=float)
    if point_array.ndim != 2 or point_array.shape[1] != 2 or len(point_array) < 2:
        raise ValueError("energy profile points must be a sequence of at least two (x, y) pairs")
    if state_labels is not None and len(state_labels) != len(point_array):
        raise ValueError("state_labels must match the number of energy profile points")

    x_values, y_values = (
        _catmull_rom_chain(point_array, samples_per_segment) if smooth else (point_array[:, 0], point_array[:, 1])
    )
    y_span = float(np.ptp(point_array[:, 1])) or 1.0
    profile_baseline = float(baseline) if baseline is not None else float(np.min(point_array[:, 1]) - 0.35 * y_span)

    artists: list[object] = []
    if fill_color is not None:
        fill = ax.fill_between(
            x_values,
            profile_baseline,
            y_values,
            color=fill_color,
            alpha=fill_alpha,
            linewidth=0,
            zorder=zorder - 1,
        )
        artists.append(fill)

    (curve,) = ax.plot(x_values, y_values, color=line_color, linewidth=linewidth, zorder=zorder)
    artists.append(curve)

    if show_axes:
        x_min, x_max = float(np.min(point_array[:, 0])), float(np.max(point_array[:, 0]))
        y_min, y_max = profile_baseline, float(np.max(point_array[:, 1]))
        x_pad = max((x_max - x_min) * 0.08, 0.15)
        y_pad = max((y_max - y_min) * 0.12, 0.15)
        x_axis = draw_arrow(
            ax,
            (x_min - x_pad, profile_baseline),
            (x_max + x_pad, profile_baseline),
            color=axis_color,
            linewidth=0.9,
            mutation_scale=9,
        )
        y_axis = draw_arrow(
            ax,
            (x_min - x_pad, profile_baseline),
            (x_min - x_pad, y_max + y_pad),
            color=axis_color,
            linewidth=0.9,
            mutation_scale=9,
        )
        artists.extend([x_axis, y_axis])
        x_label = ax.text(
            (x_min + x_max) / 2,
            profile_baseline - 0.24 * y_span,
            axis_labels[0],
            ha="center",
            va="top",
            fontsize=fontsize,
            color=axis_color,
        )
        y_label = ax.text(
            x_min - x_pad - 0.12 * (x_max - x_min or 1.0),
            (profile_baseline + y_max) / 2,
            axis_labels[1],
            ha="center",
            va="center",
            rotation=90,
            fontsize=fontsize,
            color=axis_color,
        )
        artists.extend([x_label, y_label])

    if state_labels is not None:
        for (x_pos, y_pos), label in zip(point_array, state_labels, strict=True):
            text = ax.text(
                x_pos + label_offset[0],
                y_pos + label_offset[1],
                label,
                ha="center",
                va="top",
                fontsize=fontsize,
                color=axis_color,
                zorder=zorder + 1,
            )
            artists.append(text)

    return artists


def draw_energy_levels(
    ax: Axes,
    levels: Sequence[dict[str, object]],
    *,
    default_width: float = 0.68,
    default_color: str = DEFAULT_PALETTE["blue"],
    linewidth: float = 1.25,
    label_side: str = "right",
    label_offset: float = 0.08,
    fontsize: float = 6.5,
    show_axis: bool = True,
    axis_x: float | None = None,
    axis_label: str = "Energy",
    group_labels: Sequence[dict[str, object] | tuple[float, str]] = (),
    reference_lines: Sequence[dict[str, object] | tuple[float, str]] = (),
    zorder: int = 4,
) -> list[object]:
    """Draw editable energy-level, band-edge, or redox-potential diagrams."""

    if not levels:
        raise ValueError("energy levels require at least one level")
    if default_width <= 0:
        raise ValueError("energy level default_width must be positive")
    if linewidth < 0:
        raise ValueError("energy level linewidth cannot be negative")
    if label_side not in {"left", "right"}:
        raise ValueError("energy level label_side must be left or right")

    parsed_levels: list[dict[str, object]] = []
    for index, level in enumerate(levels):
        if "energy" in level:
            energy = float(level["energy"])
        elif "y" in level:
            energy = float(level["y"])
        else:
            raise ValueError("each energy level requires an energy or y value")
        x_center = float(level.get("x", index + 1.0))
        width = float(level.get("width", default_width))
        if width <= 0:
            raise ValueError("energy level width values must be positive")
        parsed_levels.append(
            {
                "energy": energy,
                "x": x_center,
                "width": width,
                "label": str(level.get("label", "")),
                "color": str(level.get("color", default_color)),
                "linestyle": str(level.get("linestyle", "-")),
                "side": str(level.get("label_side", label_side)),
            }
        )

    y_values = [float(level["energy"]) for level in parsed_levels]
    x_lefts = [float(level["x"]) - float(level["width"]) / 2 for level in parsed_levels]
    x_rights = [float(level["x"]) + float(level["width"]) / 2 for level in parsed_levels]
    y_min = min(y_values)
    y_max = max(y_values)
    y_span = y_max - y_min or 1.0
    x_min = min(x_lefts)
    x_max = max(x_rights)
    x_span = x_max - x_min or 1.0

    artists: list[object] = []
    if show_axis:
        energy_axis_x = axis_x if axis_x is not None else x_min - 0.22 * x_span
        axis = draw_arrow(
            ax,
            (energy_axis_x, y_min - 0.18 * y_span),
            (energy_axis_x, y_max + 0.18 * y_span),
            color=DEFAULT_PALETTE["dark"],
            linewidth=0.85,
            mutation_scale=8.5,
            zorder=zorder,
        )
        artists.append(axis)
        artists.append(
            ax.text(
                energy_axis_x - 0.08 * x_span,
                (y_min + y_max) / 2,
                axis_label,
                ha="center",
                va="center",
                rotation=90,
                fontsize=fontsize,
                color=DEFAULT_PALETTE["dark"],
                zorder=zorder + 1,
            )
        )

    for ref in reference_lines:
        if isinstance(ref, dict):
            ref_y = float(ref.get("energy", ref.get("y", 0.0)))
            ref_label = str(ref.get("label", ""))
            ref_color = str(ref.get("color", "#B8C2CC"))
            ref_linestyle = str(ref.get("linestyle", "--"))
        else:
            ref_y = float(ref[0])
            ref_label = str(ref[1])
            ref_color = "#B8C2CC"
            ref_linestyle = "--"
        (line,) = ax.plot(
            [x_min - 0.08 * x_span, x_max + 0.08 * x_span],
            [ref_y, ref_y],
            color=ref_color,
            linestyle=ref_linestyle,
            linewidth=max(linewidth * 0.65, 0.2),
            zorder=zorder - 1,
        )
        artists.append(line)
        if ref_label:
            artists.append(
                ax.text(
                    x_max + 0.1 * x_span,
                    ref_y,
                    ref_label,
                    ha="left",
                    va="center",
                    fontsize=fontsize - 0.6,
                    color=ref_color,
                    zorder=zorder + 1,
                )
            )

    for level in parsed_levels:
        x_center = float(level["x"])
        width = float(level["width"])
        y = float(level["energy"])
        x_start = x_center - width / 2
        x_end = x_center + width / 2
        (line,) = ax.plot(
            [x_start, x_end],
            [y, y],
            color=str(level["color"]),
            linestyle=str(level["linestyle"]),
            linewidth=linewidth,
            solid_capstyle="round",
            zorder=zorder,
        )
        artists.append(line)
        label = str(level["label"])
        side = str(level["side"])
        if side not in {"left", "right"}:
            raise ValueError("energy level label sides must be left or right")
        if label:
            label_x = x_end + label_offset if side == "right" else x_start - label_offset
            artists.append(
                ax.text(
                    label_x,
                    y,
                    label,
                    ha="left" if side == "right" else "right",
                    va="center",
                    fontsize=fontsize,
                    color=str(level["color"]),
                    zorder=zorder + 1,
                )
            )

    for group in group_labels:
        if isinstance(group, dict):
            group_x = float(group.get("x", 0.0))
            group_label = str(group.get("label", ""))
        else:
            group_x = float(group[0])
            group_label = str(group[1])
        if group_label:
            artists.append(
                ax.text(
                    group_x,
                    y_min - 0.22 * y_span,
                    group_label,
                    ha="center",
                    va="top",
                    fontsize=fontsize,
                    color=DEFAULT_PALETTE["dark"],
                    zorder=zorder + 1,
                )
            )

    return artists


def draw_group_bracket(
    ax: Axes,
    start: tuple[float, float],
    end: tuple[float, float],
    label: str = "",
    *,
    orientation: str = "horizontal",
    side: str = "above",
    tick_length: float = 0.16,
    label_offset: float = 0.08,
    color: str = DEFAULT_PALETTE["dark"],
    linewidth: float = 1.0,
    fontsize: float = 7.0,
) -> list[object]:
    """Draw a bracket for grouping related samples, steps, or regions."""

    if orientation not in {"horizontal", "vertical"}:
        raise ValueError("orientation must be 'horizontal' or 'vertical'")
    valid_sides = {"above", "below"} if orientation == "horizontal" else {"left", "right"}
    if side not in valid_sides:
        raise ValueError(f"side must be one of {sorted(valid_sides)} for {orientation} brackets")

    x0, y0 = start
    x1, y1 = end
    artists: list[object] = []

    if orientation == "horizontal":
        if x0 == x1:
            raise ValueError("horizontal bracket start and end x positions must differ")
        sign = 1 if side == "above" else -1
        main_y = y0
        (main_line,) = ax.plot([x0, x1], [main_y, main_y], color=color, linewidth=linewidth, zorder=6)
        (start_tick,) = ax.plot([x0, x0], [main_y, main_y + sign * tick_length], color=color, linewidth=linewidth, zorder=6)
        (end_tick,) = ax.plot([x1, x1], [main_y, main_y + sign * tick_length], color=color, linewidth=linewidth, zorder=6)
        artists.extend([main_line, start_tick, end_tick])
        if label:
            text_artist = ax.text(
                (x0 + x1) / 2,
                main_y + sign * (tick_length + label_offset),
                label,
                ha="center",
                va="bottom" if sign > 0 else "top",
                fontsize=fontsize,
                color=color,
                zorder=7,
            )
            artists.append(text_artist)
    else:
        if y0 == y1:
            raise ValueError("vertical bracket start and end y positions must differ")
        sign = 1 if side == "right" else -1
        main_x = x0
        (main_line,) = ax.plot([main_x, main_x], [y0, y1], color=color, linewidth=linewidth, zorder=6)
        (start_tick,) = ax.plot([main_x, main_x + sign * tick_length], [y0, y0], color=color, linewidth=linewidth, zorder=6)
        (end_tick,) = ax.plot([main_x, main_x + sign * tick_length], [y1, y1], color=color, linewidth=linewidth, zorder=6)
        artists.extend([main_line, start_tick, end_tick])
        if label:
            text_artist = ax.text(
                main_x + sign * (tick_length + label_offset),
                (y0 + y1) / 2,
                label,
                ha="left" if sign > 0 else "right",
                va="center",
                rotation=90,
                rotation_mode="anchor",
                fontsize=fontsize,
                color=color,
                zorder=7,
            )
            artists.append(text_artist)

    return artists


def draw_curly_brace(
    ax: Axes,
    start: tuple[float, float],
    end: tuple[float, float],
    label: str = "",
    *,
    orientation: str = "horizontal",
    side: str = "above",
    amplitude: float = 0.16,
    label_offset: float = 0.08,
    color: str = DEFAULT_PALETTE["dark"],
    linewidth: float = 1.0,
    fontsize: float = 7.0,
    zorder: int = 6,
) -> list[object]:
    """Draw a vector curly brace for grouping regions or schematic objects."""

    if orientation not in {"horizontal", "vertical"}:
        raise ValueError("orientation must be 'horizontal' or 'vertical'")
    valid_sides = {"above", "below"} if orientation == "horizontal" else {"left", "right"}
    if side not in valid_sides:
        raise ValueError(f"side must be one of {sorted(valid_sides)} for {orientation} braces")
    if amplitude <= 0:
        raise ValueError("curly brace amplitude must be positive")

    x0, y0 = start
    x1, y1 = end
    sign = 1 if side in {"above", "right"} else -1

    if orientation == "horizontal":
        if x0 == x1:
            raise ValueError("horizontal curly brace start and end x positions must differ")
        y = y0
        left, right = sorted((x0, x1))
        span = right - left
        mid = (left + right) / 2
        vertices = [
            (left, y),
            (left + span * 0.16, y),
            (left + span * 0.25, y + sign * amplitude),
            (left + span * 0.35, y + sign * 2 * amplitude),
            (mid, y + sign * amplitude),
            (left + span * 0.65, y + sign * 2 * amplitude),
            (left + span * 0.75, y + sign * amplitude),
            (left + span * 0.84, y),
            (right, y),
        ]
        text_xy = (mid, y + sign * (2 * amplitude + label_offset))
        text_kwargs = {"ha": "center", "va": "bottom" if sign > 0 else "top", "rotation": 0}
    else:
        if y0 == y1:
            raise ValueError("vertical curly brace start and end y positions must differ")
        x = x0
        bottom, top = sorted((y0, y1))
        span = top - bottom
        mid = (bottom + top) / 2
        vertices = [
            (x, bottom),
            (x, bottom + span * 0.16),
            (x + sign * amplitude, bottom + span * 0.25),
            (x + sign * 2 * amplitude, bottom + span * 0.35),
            (x + sign * amplitude, mid),
            (x + sign * 2 * amplitude, bottom + span * 0.65),
            (x + sign * amplitude, bottom + span * 0.75),
            (x, bottom + span * 0.84),
            (x, top),
        ]
        text_xy = (x + sign * (2 * amplitude + label_offset), mid)
        text_kwargs = {"ha": "left" if sign > 0 else "right", "va": "center", "rotation": 90}

    codes = [
        MplPath.MOVETO,
        MplPath.CURVE3,
        MplPath.CURVE3,
        MplPath.CURVE3,
        MplPath.CURVE3,
        MplPath.CURVE3,
        MplPath.CURVE3,
        MplPath.CURVE3,
        MplPath.CURVE3,
    ]
    patch = PathPatch(
        MplPath(vertices, codes),
        facecolor="none",
        edgecolor=color,
        linewidth=linewidth,
        capstyle="round",
        joinstyle="round",
        zorder=zorder,
    )
    ax.add_patch(patch)
    artists: list[object] = [patch]

    if label:
        text = ax.text(
            text_xy[0],
            text_xy[1],
            label,
            fontsize=fontsize,
            color=color,
            zorder=zorder + 1,
            rotation_mode="anchor",
            **text_kwargs,
        )
        artists.append(text)
    return artists


def draw_span_annotations(
    ax: Axes,
    spans: Sequence[dict[str, object]],
    *,
    baseline: float,
    orientation: str = "horizontal",
    side: str = "above",
    tick_length: float = 0.14,
    label_offset: float = 0.07,
    color: str = DEFAULT_PALETTE["dark"],
    linewidth: float = 0.9,
    fontsize: float = 6.4,
) -> list[object]:
    """Draw multiple labeled span brackets along one shared baseline.

    Use this for segmented treatment windows, material regions, grouped
    samples, or mechanism zones where several adjacent ranges need consistent
    bracket styling.
    """

    if not spans:
        raise ValueError("span annotations require at least one span")
    if orientation not in {"horizontal", "vertical"}:
        raise ValueError("orientation must be 'horizontal' or 'vertical'")
    valid_sides = {"above", "below"} if orientation == "horizontal" else {"left", "right"}
    if side not in valid_sides:
        raise ValueError(f"side must be one of {sorted(valid_sides)} for {orientation} spans")
    if tick_length <= 0:
        raise ValueError("span annotation tick_length must be positive")

    artists: list[object] = []
    sign = 1 if side in {"above", "right"} else -1
    for span in spans:
        start = float(span.get("start", 0.0))
        end = float(span.get("end", 0.0))
        if start == end:
            raise ValueError("span start and end positions must differ")
        span_label = str(span.get("label", ""))
        span_color = str(span.get("color", color))
        span_linewidth = float(span.get("linewidth", linewidth))
        span_fontsize = float(span.get("fontsize", fontsize))

        if orientation == "horizontal":
            (main_line,) = ax.plot([start, end], [baseline, baseline], color=span_color, linewidth=span_linewidth, zorder=6)
            (start_tick,) = ax.plot([start, start], [baseline, baseline + sign * tick_length], color=span_color, linewidth=span_linewidth, zorder=6)
            (end_tick,) = ax.plot([end, end], [baseline, baseline + sign * tick_length], color=span_color, linewidth=span_linewidth, zorder=6)
            artists.extend([main_line, start_tick, end_tick])
            if span_label:
                text = ax.text(
                    (start + end) / 2,
                    baseline + sign * (tick_length + label_offset),
                    span_label,
                    ha="center",
                    va="bottom" if sign > 0 else "top",
                    fontsize=span_fontsize,
                    color=span_color,
                    zorder=7,
                )
                artists.append(text)
        else:
            (main_line,) = ax.plot([baseline, baseline], [start, end], color=span_color, linewidth=span_linewidth, zorder=6)
            (start_tick,) = ax.plot([baseline, baseline + sign * tick_length], [start, start], color=span_color, linewidth=span_linewidth, zorder=6)
            (end_tick,) = ax.plot([baseline, baseline + sign * tick_length], [end, end], color=span_color, linewidth=span_linewidth, zorder=6)
            artists.extend([main_line, start_tick, end_tick])
            if span_label:
                text = ax.text(
                    baseline + sign * (tick_length + label_offset),
                    (start + end) / 2,
                    span_label,
                    ha="left" if sign > 0 else "right",
                    va="center",
                    rotation=90,
                    rotation_mode="anchor",
                    fontsize=span_fontsize,
                    color=span_color,
                    zorder=7,
                )
                artists.append(text)

    return artists


def draw_timeline(
    ax: Axes,
    start: tuple[float, float],
    end: tuple[float, float],
    milestones: Sequence[dict[str, object] | str],
    *,
    orientation: str = "horizontal",
    color: str = DEFAULT_PALETTE["dark"],
    marker_color: str = DEFAULT_PALETTE["blue"],
    marker_edgecolor: str = "#ffffff",
    linewidth: float = 1.0,
    marker_size: float = 0.1,
    label_offset: float = 0.26,
    time_offset: float = 0.12,
    fontsize: float = 6.6,
    mutation_scale: float = 9.0,
) -> list[object]:
    """Draw a clean experimental timeline or ordered-step axis.

    Each milestone can be a plain label string or a dictionary with `label`,
    optional `time`, optional fractional `position` between 0 and 1, and
    optional per-node `color`.
    """

    if orientation not in {"horizontal", "vertical"}:
        raise ValueError("orientation must be 'horizontal' or 'vertical'")
    if not milestones:
        raise ValueError("timeline requires at least one milestone")
    if start == end:
        raise ValueError("timeline start and end points must be different")

    artists: list[object] = []
    axis = draw_arrow(
        ax,
        start,
        end,
        color=color,
        linewidth=linewidth,
        mutation_scale=mutation_scale,
    )
    artists.append(axis)

    start_arr = np.asarray(start, dtype=float)
    end_arr = np.asarray(end, dtype=float)
    tangent = end_arr - start_arr
    length = float(np.hypot(tangent[0], tangent[1]))
    tangent = tangent / length
    normal = np.array([-tangent[1], tangent[0]])
    if orientation == "vertical":
        normal = -normal

    default_positions = np.linspace(0, 1, len(milestones)) if len(milestones) > 1 else np.array([0.5])
    for idx, milestone in enumerate(milestones):
        if isinstance(milestone, str):
            entry: dict[str, object] = {"label": milestone}
        else:
            entry = dict(milestone)
        label = str(entry.get("label", ""))
        time_label = entry.get("time")
        position = float(entry.get("position", default_positions[idx]))
        if position < 0 or position > 1:
            raise ValueError("timeline milestone positions must be between 0 and 1")

        point = start_arr + (end_arr - start_arr) * position
        node_color = str(entry.get("color", marker_color))
        marker = Circle(
            tuple(point),
            radius=marker_size,
            facecolor=node_color,
            edgecolor=marker_edgecolor,
            linewidth=0.7,
            zorder=7,
        )
        ax.add_patch(marker)
        artists.append(marker)

        label_point = point + normal * label_offset
        label_artist = ax.text(
            label_point[0],
            label_point[1],
            label,
            ha="center",
            va="bottom" if normal[1] >= 0 else "top",
            fontsize=fontsize,
            color=color,
            zorder=8,
        )
        artists.append(label_artist)

        if time_label is not None:
            time_point = point - normal * time_offset
            time_artist = ax.text(
                time_point[0],
                time_point[1],
                str(time_label),
                ha="center",
                va="top" if normal[1] >= 0 else "bottom",
                fontsize=fontsize - 0.6,
                color=DEFAULT_PALETTE["gray"],
                zorder=8,
            )
            artists.append(time_artist)

    return artists


def draw_region_label(
    ax: Axes,
    xy: tuple[float, float],
    width: float,
    height: float,
    label: str,
    *,
    facecolor: str = "#F4F7FA",
    edgecolor: str = "#B8C2CC",
    textcolor: str = DEFAULT_PALETTE["dark"],
    linewidth: float = 0.8,
    fontsize: float = 7.0,
) -> Rectangle:
    """Draw a simple labeled rectangular region for panel backgrounds or zones."""

    patch = Rectangle(xy, width, height, facecolor=facecolor, edgecolor=edgecolor, linewidth=linewidth)
    ax.add_patch(patch)
    ax.text(
        xy[0] + width / 2,
        xy[1] + height / 2,
        label,
        ha="center",
        va="center",
        fontsize=fontsize,
        color=_resolve_text_color(textcolor, facecolor),
    )
    return patch


def draw_phase_regions(
    ax: Axes,
    regions: Sequence[dict[str, object]],
    *,
    edgecolor: str = "#ffffff",
    textcolor: str = DEFAULT_PALETTE["dark"],
    linewidth: float = 0.9,
    alpha: float = 0.9,
    fontsize: float = 6.6,
    zorder: int = 2,
) -> list[object]:
    """Draw labeled polygon regions for phase maps or design-space diagrams."""

    if not regions:
        raise ValueError("phase regions require at least one region")

    artists: list[object] = []
    for region in regions:
        vertices = np.asarray(region.get("vertices"), dtype=float)
        if vertices.ndim != 2 or vertices.shape[1] != 2 or len(vertices) < 3:
            raise ValueError("each phase region needs at least three (x, y) vertices")
        label = str(region.get("label", ""))
        facecolor = str(region.get("color", region.get("facecolor", "#F4F7FA")))
        region_edgecolor = str(region.get("edgecolor", edgecolor))
        region_alpha = float(region.get("alpha", alpha))
        patch = Polygon(
            vertices,
            closed=True,
            facecolor=facecolor,
            edgecolor=region_edgecolor,
            linewidth=float(region.get("linewidth", linewidth)),
            alpha=region_alpha,
            zorder=zorder,
        )
        ax.add_patch(patch)
        artists.append(patch)

        if label:
            label_xy = region.get("label_xy")
            if label_xy is None:
                centroid = vertices.mean(axis=0)
                label_xy = (float(centroid[0]), float(centroid[1]))
            text = ax.text(
                float(label_xy[0]),
                float(label_xy[1]),
                label,
                ha=str(region.get("ha", "center")),
                va=str(region.get("va", "center")),
                fontsize=float(region.get("fontsize", fontsize)),
                color=_resolve_text_color(str(region.get("textcolor", textcolor)), facecolor),
                zorder=zorder + 1,
            )
            artists.append(text)

    return artists


def draw_freeform_path(
    ax: Axes,
    commands: Sequence[dict[str, object] | tuple[object, ...]],
    *,
    closed: bool = True,
    facecolor: str = "#F4F7FA",
    edgecolor: str = DEFAULT_PALETTE["dark"],
    linewidth: float = 0.9,
    alpha: float = 1.0,
    label: str = "",
    label_xy: tuple[float, float] | None = None,
    textcolor: str = "auto",
    fontsize: float = 6.6,
    zorder: int = 3,
) -> list[object]:
    """Draw an editable Bezier/path outline for traced reference shapes.

    Supported tuple commands are ``("M", x, y)``, ``("L", x, y)``,
    ``("Q", cx, cy, x, y)``, ``("C", c1x, c1y, c2x, c2y, x, y)``, and
    ``("Z",)``. Dict commands may use ``cmd``/``command`` plus ``xy`` or
    ``points``. This keeps organic outlines, droplets, membranes, clouds, and
    sketch-traced boundaries editable while preserving vector output.
    """

    if not commands:
        raise ValueError("freeform path requires at least one command")
    if linewidth < 0:
        raise ValueError("linewidth must be non-negative")

    def point_from(value: object) -> tuple[float, float]:
        try:
            point = tuple(value)  # type: ignore[arg-type]
        except TypeError as exc:
            raise ValueError("path points must be two-value coordinates") from exc
        if len(point) != 2:
            raise ValueError("path points must be two-value coordinates")
        return (float(point[0]), float(point[1]))

    def parse_command(entry: dict[str, object] | tuple[object, ...]) -> tuple[str, list[tuple[float, float]]]:
        if isinstance(entry, dict):
            command = str(entry.get("cmd", entry.get("command", ""))).upper()
            if command in {"M", "L"}:
                point = entry.get("xy", entry.get("point"))
                if point is None:
                    raise ValueError(f"{command} command requires an xy point")
                return command, [point_from(point)]
            if command in {"Q", "C"}:
                points = entry.get("points")
                if points is None:
                    raise ValueError(f"{command} command requires points")
                return command, [point_from(point) for point in points]  # type: ignore[union-attr]
            if command == "Z":
                return command, []
            raise ValueError(f"unsupported path command '{command}'")

        if not entry:
            raise ValueError("path command tuples cannot be empty")
        command = str(entry[0]).upper()
        values = entry[1:]
        if command in {"M", "L"} and len(values) == 2:
            return command, [(float(values[0]), float(values[1]))]
        if command == "Q" and len(values) == 4:
            return command, [(float(values[0]), float(values[1])), (float(values[2]), float(values[3]))]
        if command == "C" and len(values) == 6:
            return command, [
                (float(values[0]), float(values[1])),
                (float(values[2]), float(values[3])),
                (float(values[4]), float(values[5])),
            ]
        if command == "Z" and len(values) == 0:
            return command, []
        raise ValueError(f"invalid {command} path command")

    vertices: list[tuple[float, float]] = []
    codes: list[int] = []
    label_vertices: list[tuple[float, float]] = []
    start_point: tuple[float, float] | None = None
    current_point: tuple[float, float] | None = None
    has_close = False

    for index, entry in enumerate(commands):
        command, points = parse_command(entry)
        if index == 0 and command != "M":
            raise ValueError("freeform path must start with an M command")
        if command == "M":
            point = points[0]
            vertices.append(point)
            codes.append(MplPath.MOVETO)
            label_vertices.append(point)
            if start_point is None:
                start_point = point
            current_point = point
        elif command == "L":
            point = points[0]
            vertices.append(point)
            codes.append(MplPath.LINETO)
            label_vertices.append(point)
            current_point = point
        elif command == "Q":
            vertices.extend(points)
            codes.extend([MplPath.CURVE3, MplPath.CURVE3])
            label_vertices.extend(points)
            current_point = points[-1]
        elif command == "C":
            vertices.extend(points)
            codes.extend([MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4])
            label_vertices.extend(points)
            current_point = points[-1]
        elif command == "Z":
            if start_point is None:
                raise ValueError("Z command requires a starting point")
            vertices.append(start_point)
            codes.append(MplPath.CLOSEPOLY)
            current_point = start_point
            has_close = True

    if closed and not has_close:
        if start_point is None:
            raise ValueError("closed freeform path requires a starting point")
        vertices.append(start_point)
        codes.append(MplPath.CLOSEPOLY)
        current_point = start_point

    if current_point is None:
        raise ValueError("freeform path did not produce any drawable geometry")

    patch = PathPatch(
        MplPath(vertices, codes),
        facecolor=facecolor if closed else "none",
        edgecolor=edgecolor,
        linewidth=linewidth,
        alpha=alpha,
        zorder=zorder,
    )
    ax.add_patch(patch)
    artists: list[object] = [patch]

    if label:
        if label_xy is None:
            centroid = np.asarray(label_vertices, dtype=float).mean(axis=0)
            label_xy = (float(centroid[0]), float(centroid[1]))
        resolved_textcolor = DEFAULT_PALETTE["dark"] if facecolor.lower() == "none" else _resolve_text_color(textcolor, facecolor)
        text = ax.text(
            label_xy[0],
            label_xy[1],
            label,
            ha="center",
            va="center",
            fontsize=fontsize,
            color=resolved_textcolor,
            zorder=zorder + 1,
        )
        artists.append(text)

    return artists


def draw_liquid_droplet(
    ax: Axes,
    center: tuple[float, float],
    *,
    width: float = 0.55,
    height: float = 0.72,
    shape: str = "sessile",
    facecolor: str = "#DDF3F0",
    edgecolor: str = DEFAULT_PALETTE["teal"],
    linewidth: float = 0.9,
    alpha: float = 0.95,
    label: str = "",
    textcolor: str = "auto",
    fontsize: float = 6.0,
    highlight: bool = True,
    highlight_color: str = "#ffffff",
    highlight_alpha: float = 0.42,
    contact_line: bool = False,
    contact_line_color: str = DEFAULT_PALETTE["dark"],
    contact_line_margin: float = 0.12,
    contact_angle: float | None = None,
    angle_radius: float = 0.16,
    angle_color: str = DEFAULT_PALETTE["orange"],
    zorder: int = 4,
) -> list[object]:
    """Draw an editable liquid droplet for wetting or microfluidic schematics.

    ``shape`` may be ``"sessile"`` for a droplet on a surface,
    ``"teardrop"`` for a pointed falling drop, or ``"pendant"`` for an
    inverted hanging drop. Optional contact-line and contact-angle marks make
    the helper useful for wettability, membrane, and interfacial-science figures
    while keeping the droplet body as a vector Bezier path.
    """

    if width <= 0:
        raise ValueError("droplet width must be positive")
    if height <= 0:
        raise ValueError("droplet height must be positive")
    if linewidth < 0:
        raise ValueError("droplet linewidth cannot be negative")
    if not (0 <= alpha <= 1):
        raise ValueError("droplet alpha must be between 0 and 1")
    if not (0 <= highlight_alpha <= 1):
        raise ValueError("droplet highlight_alpha must be between 0 and 1")
    if contact_line_margin < 0:
        raise ValueError("droplet contact_line_margin cannot be negative")
    if angle_radius <= 0:
        raise ValueError("droplet angle_radius must be positive")
    if contact_angle is not None and not (0 < contact_angle < 180):
        raise ValueError("droplet contact_angle must be between 0 and 180 degrees")

    x0, y0 = center
    half_width = width / 2
    half_height = height / 2
    shape_key = shape.lower()
    if shape_key == "sessile":
        y_base = y0 - half_height
        y_top = y0 + half_height
        commands = [
            ("M", x0 - half_width, y_base),
            ("C", x0 - 0.54 * width, y_base + 0.34 * height, x0 - 0.28 * width, y_top, x0, y_top),
            ("C", x0 + 0.28 * width, y_top, x0 + 0.54 * width, y_base + 0.34 * height, x0 + half_width, y_base),
            ("C", x0 + 0.24 * width, y_base - 0.04 * height, x0 - 0.24 * width, y_base - 0.04 * height, x0 - half_width, y_base),
        ]
        label_xy = (x0, y0 + 0.05 * height)
        highlight_xy = (x0 - 0.16 * width, y0 + 0.20 * height)
        contact_y = y_base
        arc_center = (x0 - half_width, y_base)
        theta1, theta2 = 0.0, float(contact_angle or 55.0)
    elif shape_key == "teardrop":
        y_bottom = y0 - half_height
        y_top = y0 + half_height
        commands = [
            ("M", x0, y_top),
            ("C", x0 - 0.58 * width, y0 + 0.10 * height, x0 - 0.40 * width, y_bottom, x0, y_bottom),
            ("C", x0 + 0.40 * width, y_bottom, x0 + 0.58 * width, y0 + 0.10 * height, x0, y_top),
        ]
        label_xy = (x0, y0 - 0.10 * height)
        highlight_xy = (x0 - 0.15 * width, y0 + 0.05 * height)
        contact_y = y_bottom
        arc_center = (x0 - 0.24 * width, y0 - 0.22 * height)
        theta1, theta2 = 15.0, float(contact_angle or 80.0)
    elif shape_key == "pendant":
        y_bottom = y0 - half_height
        y_top = y0 + half_height
        commands = [
            ("M", x0, y_bottom),
            ("C", x0 - 0.58 * width, y0 - 0.10 * height, x0 - 0.40 * width, y_top, x0, y_top),
            ("C", x0 + 0.40 * width, y_top, x0 + 0.58 * width, y0 - 0.10 * height, x0, y_bottom),
        ]
        label_xy = (x0, y0 + 0.10 * height)
        highlight_xy = (x0 - 0.15 * width, y0 - 0.05 * height)
        contact_y = y_top
        arc_center = (x0 - 0.24 * width, y0 + 0.22 * height)
        theta1, theta2 = 195.0, 195.0 + float(contact_angle or 80.0)
    else:
        raise ValueError("droplet shape must be 'sessile', 'teardrop', or 'pendant'")

    artists = draw_freeform_path(
        ax,
        commands,
        facecolor=facecolor,
        edgecolor=edgecolor,
        linewidth=linewidth,
        alpha=alpha,
        label=label,
        label_xy=label_xy,
        textcolor=textcolor,
        fontsize=fontsize,
        zorder=zorder,
    )

    if highlight:
        highlight_patch = Ellipse(
            highlight_xy,
            width=0.18 * width,
            height=0.30 * height,
            angle=-25 if shape_key != "pendant" else 25,
            facecolor=highlight_color,
            edgecolor="none",
            alpha=highlight_alpha,
            zorder=zorder + 1,
        )
        ax.add_patch(highlight_patch)
        artists.append(highlight_patch)

    if contact_line:
        (line,) = ax.plot(
            [x0 - half_width - contact_line_margin, x0 + half_width + contact_line_margin],
            [contact_y, contact_y],
            color=contact_line_color,
            linewidth=linewidth,
            solid_capstyle="round",
            zorder=zorder - 1,
        )
        artists.append(line)

    if contact_angle is not None:
        arc = Arc(
            arc_center,
            width=2 * angle_radius,
            height=2 * angle_radius,
            theta1=theta1,
            theta2=theta2,
            edgecolor=angle_color,
            linewidth=max(0.6, linewidth * 0.9),
            zorder=zorder + 2,
        )
        ax.add_patch(arc)
        artists.append(arc)

    return artists


def draw_sample_series(
    ax: Axes,
    samples: Sequence[dict[str, object] | str],
    *,
    origin: tuple[float, float] = (1.0, 1.0),
    item_size: tuple[float, float] = (0.62, 0.42),
    gap: float = 0.42,
    direction: str = "horizontal",
    default_shape: str = "rounded_box",
    connector: bool = False,
    connector_color: str = DEFAULT_PALETTE["dark"],
    facecolor: str = "#F8FBFD",
    edgecolor: str = DEFAULT_PALETTE["blue"],
    textcolor: str = "auto",
    linewidth: float = 0.85,
    fontsize: float = 6.2,
    sublabel_fontsize: float = 5.3,
    label_position: str = "below",
    label_offset: float = 0.16,
    rounding_size: float = 0.08,
    zorder: int = 5,
) -> list[object]:
    """Draw a compact sample or condition series with editable markers.

    Use this for manuscript rows that compare materials, formulations,
    treatments, reaction states, or image-panel conditions. Each sample may be a
    string label or a dictionary with ``label``, ``inner_label``, ``sublabel``,
    ``shape``, ``facecolor``, and ``edgecolor`` keys. Supported shapes are
    ``"rounded_box"``, ``"box"``, ``"circle"``, ``"ellipse"``, and
    ``"droplet"``.
    """

    if not samples:
        raise ValueError("sample series requires at least one sample")
    width, height = item_size
    if width <= 0 or height <= 0:
        raise ValueError("sample series item_size values must be positive")
    if gap < 0:
        raise ValueError("sample series gap cannot be negative")
    if linewidth < 0:
        raise ValueError("sample series linewidth cannot be negative")
    if label_offset < 0:
        raise ValueError("sample series label_offset cannot be negative")
    if rounding_size < 0:
        raise ValueError("sample series rounding_size cannot be negative")
    if direction not in {"horizontal", "vertical"}:
        raise ValueError("sample series direction must be 'horizontal' or 'vertical'")
    if label_position not in {"below", "above"}:
        raise ValueError("sample series label_position must be 'below' or 'above'")

    def normalize_sample(item: dict[str, object] | str) -> dict[str, object]:
        return {"label": str(item)} if isinstance(item, str) else dict(item)

    def center_at(index: int) -> tuple[float, float]:
        x0, y0 = origin
        if direction == "horizontal":
            return (x0 + index * (width + gap), y0)
        return (x0, y0 - index * (height + gap))

    def draw_marker(center: tuple[float, float], sample: dict[str, object], index: int) -> list[object]:
        shape = str(sample.get("shape", default_shape)).lower()
        marker_face = str(sample.get("facecolor", sample.get("color", facecolor)))
        marker_edge = str(sample.get("edgecolor", edgecolor))
        marker_linewidth = float(sample.get("linewidth", linewidth))
        marker_zorder = zorder + index * 0.01
        cx, cy = center
        marker_artists: list[object] = []

        if shape == "rounded_box":
            patch = FancyBboxPatch(
                (cx - width / 2, cy - height / 2),
                width,
                height,
                boxstyle=f"round,pad=0.02,rounding_size={rounding_size}",
                facecolor=marker_face,
                edgecolor=marker_edge,
                linewidth=marker_linewidth,
                zorder=marker_zorder,
            )
            ax.add_patch(patch)
            marker_artists.append(patch)
        elif shape == "box":
            patch = Rectangle(
                (cx - width / 2, cy - height / 2),
                width,
                height,
                facecolor=marker_face,
                edgecolor=marker_edge,
                linewidth=marker_linewidth,
                zorder=marker_zorder,
            )
            ax.add_patch(patch)
            marker_artists.append(patch)
        elif shape == "circle":
            patch = Circle(
                center,
                radius=min(width, height) / 2,
                facecolor=marker_face,
                edgecolor=marker_edge,
                linewidth=marker_linewidth,
                zorder=marker_zorder,
            )
            ax.add_patch(patch)
            marker_artists.append(patch)
        elif shape == "ellipse":
            patch = Ellipse(
                center,
                width=width,
                height=height,
                facecolor=marker_face,
                edgecolor=marker_edge,
                linewidth=marker_linewidth,
                zorder=marker_zorder,
            )
            ax.add_patch(patch)
            marker_artists.append(patch)
        elif shape == "droplet":
            marker_artists.extend(
                draw_liquid_droplet(
                    ax,
                    center,
                    width=width * 0.8,
                    height=height * 1.15,
                    shape=str(sample.get("droplet_shape", "sessile")),
                    facecolor=marker_face,
                    edgecolor=marker_edge,
                    linewidth=marker_linewidth,
                    label="",
                    highlight=bool(sample.get("highlight", True)),
                    zorder=int(zorder),
                )
            )
        else:
            raise ValueError("sample series shape must be rounded_box, box, circle, ellipse, or droplet")

        inner_label = str(sample.get("inner_label", sample.get("marker", "")))
        if inner_label:
            marker_artists.append(
                ax.text(
                    cx,
                    cy,
                    inner_label,
                    ha="center",
                    va="center",
                    fontsize=float(sample.get("inner_fontsize", fontsize)),
                    color=_resolve_text_color(str(sample.get("textcolor", textcolor)), marker_face),
                    zorder=zorder + 1,
                )
            )
        return marker_artists

    normalized = [normalize_sample(item) for item in samples]
    centers = [center_at(index) for index in range(len(normalized))]
    artists: list[object] = []

    for index, sample in enumerate(normalized):
        center = centers[index]
        artists.extend(draw_marker(center, sample, index))
        label = str(sample.get("label", ""))
        sublabel = str(sample.get("sublabel", ""))
        if label or sublabel:
            text = f"{label}\n{sublabel}" if label and sublabel else (label or sublabel)
            vertical_sign = -1 if label_position == "below" else 1
            va = "top" if label_position == "below" else "bottom"
            artists.append(
                ax.text(
                    center[0],
                    center[1] + vertical_sign * (height / 2 + label_offset),
                    text,
                    ha="center",
                    va=va,
                    fontsize=float(sample.get("fontsize", fontsize if label else sublabel_fontsize)),
                    color=str(sample.get("label_color", DEFAULT_PALETTE["dark"])),
                    linespacing=1.15,
                    zorder=zorder + 1,
                )
            )

    if connector and len(centers) > 1:
        for index in range(len(centers) - 1):
            start_center = centers[index]
            end_center = centers[index + 1]
            if direction == "horizontal":
                start = (start_center[0] + width / 2 + 0.04, start_center[1])
                end = (end_center[0] - width / 2 - 0.04, end_center[1])
            else:
                start = (start_center[0], start_center[1] - height / 2 - 0.04)
                end = (end_center[0], end_center[1] + height / 2 + 0.04)
            artists.append(
                draw_arrow(
                    ax,
                    start,
                    end,
                    color=connector_color,
                    linewidth=linewidth,
                    mutation_scale=8.0,
                    zorder=zorder - 1,
                )
            )

    return artists


def draw_text_label(
    ax: Axes,
    xy: tuple[float, float],
    text: str,
    *,
    ha: str = "center",
    va: str = "center",
    fontsize: float = 7.0,
    color: str = DEFAULT_PALETTE["dark"],
    fontweight: str = "normal",
    rotation: float = 0.0,
    boxed: bool = False,
    facecolor: str = "#ffffff",
    edgecolor: str = "#D9DEE5",
    linewidth: float = 0.7,
    alpha: float = 1.0,
    pad: float = 0.22,
    zorder: int = 8,
) -> object:
    """Draw a consistent editable text label with an optional boxed background."""

    bbox = None
    if boxed:
        bbox = {
            "boxstyle": f"round,pad={pad}",
            "facecolor": facecolor,
            "edgecolor": edgecolor,
            "linewidth": linewidth,
            "alpha": alpha,
        }
    return ax.text(
        xy[0],
        xy[1],
        text,
        ha=ha,
        va=va,
        fontsize=fontsize,
        color=color,
        fontweight=fontweight,
        rotation=rotation,
        rotation_mode="anchor",
        bbox=bbox,
        zorder=zorder,
    )


def draw_gradient_region(
    ax: Axes,
    extent: tuple[float, float, float, float],
    colors: Sequence[str],
    *,
    direction: str = "horizontal",
    alpha: float = 1.0,
    resolution: int = 256,
    clip_shape: str = "rect",
    rounding_size: float | None = None,
    edgecolor: str | None = None,
    linewidth: float = 0.8,
    label: str = "",
    label_xy: tuple[float, float] | None = None,
    fontsize: float = 6.5,
    textcolor: str = "auto",
    zorder: int = 0,
) -> list[object]:
    """Draw a smooth editable gradient region for schematic backgrounds.

    The extent follows matplotlib's image convention: ``(xmin, xmax, ymin,
    ymax)``. Use ``clip_shape`` to create soft fields inside a rectangle,
    rounded rectangle, or ellipse while keeping a consistent optional border.
    """

    if direction not in {"horizontal", "vertical", "diagonal", "anti_diagonal", "radial"}:
        raise ValueError("direction must be one of: horizontal, vertical, diagonal, anti_diagonal, radial")
    if clip_shape not in {"rect", "rounded", "ellipse"}:
        raise ValueError("clip_shape must be 'rect', 'rounded', or 'ellipse'")
    if len(colors) < 2:
        raise ValueError("gradient region requires at least two colors")
    if not 0 <= alpha <= 1:
        raise ValueError("gradient region alpha must be between 0 and 1")
    if resolution < 2:
        raise ValueError("gradient region resolution must be at least 2")
    if linewidth < 0:
        raise ValueError("gradient region linewidth cannot be negative")

    xmin, xmax, ymin, ymax = extent
    width = xmax - xmin
    height = ymax - ymin
    if width <= 0 or height <= 0:
        raise ValueError("gradient region extent must have positive width and height")

    axis = np.linspace(0, 1, resolution)
    xx, yy = np.meshgrid(axis, axis)
    if direction == "horizontal":
        data = xx
    elif direction == "vertical":
        data = yy
    elif direction == "diagonal":
        data = (xx + yy) / 2
    elif direction == "anti_diagonal":
        data = (1 - xx + yy) / 2
    else:
        radius = np.sqrt((xx - 0.5) ** 2 + (yy - 0.5) ** 2)
        data = np.clip(radius / np.sqrt(0.5), 0, 1)

    cmap = LinearSegmentedColormap.from_list("scientific_gradient", list(colors))
    image = ax.imshow(data, extent=extent, origin="lower", aspect="auto", cmap=cmap, alpha=alpha, zorder=zorder)
    artists: list[object] = [image]

    border: Rectangle | FancyBboxPatch | Ellipse | None = None
    border_edgecolor = "none" if edgecolor is None else edgecolor
    if clip_shape == "rounded":
        radius = min(width, height) * 0.08 if rounding_size is None else rounding_size
        border = FancyBboxPatch(
            (xmin, ymin),
            width,
            height,
            boxstyle=f"round,pad=0,rounding_size={radius}",
            facecolor="none",
            edgecolor=border_edgecolor,
            linewidth=linewidth,
            zorder=zorder + 0.05,
        )
    elif clip_shape == "ellipse":
        border = Ellipse(
            (xmin + width / 2, ymin + height / 2),
            width,
            height,
            facecolor="none",
            edgecolor=border_edgecolor,
            linewidth=linewidth,
            zorder=zorder + 0.05,
        )
    elif edgecolor is not None:
        border = Rectangle(
            (xmin, ymin),
            width,
            height,
            facecolor="none",
            edgecolor=edgecolor,
            linewidth=linewidth,
            zorder=zorder + 0.05,
        )

    if border is not None:
        ax.add_patch(border)
        image.set_clip_path(border)
        artists.append(border)

    if label:
        text_position = label_xy if label_xy is not None else (xmin + width / 2, ymin + height / 2)
        label_background = mpl.colors.to_hex(colors[len(colors) // 2])
        label_color = _resolve_text_color(textcolor, label_background)
        text = ax.text(
            text_position[0],
            text_position[1],
            label,
            ha="center",
            va="center",
            fontsize=fontsize,
            color=label_color,
            zorder=zorder + 0.1,
        )
        artists.append(text)

    return artists


def draw_reaction_vessel(
    ax: Axes,
    xy: tuple[float, float],
    width: float,
    height: float,
    *,
    liquid_level: float = 0.55,
    facecolor: str = "#FFFFFF",
    edgecolor: str = DEFAULT_PALETTE["dark"],
    liquid_color: str = "#E8F6F2",
    liquid_alpha: float = 0.9,
    label: str = "",
    liquid_label: str = "",
    textcolor: str = "auto",
    fontsize: float = 6.5,
    bubbles: Sequence[dict[str, object] | tuple[float, ...]] = (),
    particles: Sequence[dict[str, object] | tuple[float, ...]] = (),
    electrodes: Sequence[dict[str, object]] = (),
    linewidth: float = 0.9,
    zorder: int = 3,
) -> list[object]:
    """Draw a reusable beaker/reactor/electrochemical-cell schematic.

    Bubble, particle, and electrode positions are relative to the vessel
    bounding box. This keeps the element easy to resize when matching a
    reference figure.
    """

    if width <= 0 or height <= 0:
        raise ValueError("reaction vessel width and height must be positive")
    if not 0 <= liquid_level <= 1:
        raise ValueError("reaction vessel liquid_level must be between 0 and 1")
    if not 0 <= liquid_alpha <= 1:
        raise ValueError("reaction vessel liquid_alpha must be between 0 and 1")
    if linewidth < 0:
        raise ValueError("reaction vessel linewidth cannot be negative")

    x0, y0 = xy
    bottom_inset = width * 0.08

    def side_x(rel_y: float) -> tuple[float, float]:
        inset = bottom_inset * (1 - rel_y)
        return x0 + inset, x0 + width - inset

    vessel_vertices = [
        (x0, y0 + height),
        (x0 + bottom_inset, y0),
        (x0 + width - bottom_inset, y0),
        (x0 + width, y0 + height),
        (x0, y0 + height),
    ]
    vessel_codes = [MplPath.MOVETO, MplPath.LINETO, MplPath.LINETO, MplPath.LINETO, MplPath.CLOSEPOLY]
    vessel = PathPatch(
        MplPath(vessel_vertices, vessel_codes),
        facecolor=facecolor,
        edgecolor=edgecolor,
        linewidth=linewidth,
        alpha=0.9,
        zorder=zorder,
    )
    ax.add_patch(vessel)
    artists: list[object] = [vessel]

    left_top, right_top = side_x(liquid_level)
    liquid_y = y0 + liquid_level * height
    liquid = Polygon(
        [
            (x0 + bottom_inset, y0),
            (x0 + width - bottom_inset, y0),
            (right_top, liquid_y),
            (left_top, liquid_y),
        ],
        closed=True,
        facecolor=liquid_color,
        edgecolor="none",
        alpha=liquid_alpha,
        zorder=zorder + 1,
    )
    ax.add_patch(liquid)
    artists.append(liquid)
    (liquid_surface,) = ax.plot(
        [left_top, right_top],
        [liquid_y, liquid_y],
        color=edgecolor,
        linewidth=max(linewidth * 0.75, 0.2),
        alpha=0.65,
        zorder=zorder + 2,
    )
    artists.append(liquid_surface)

    def parse_marker(
        marker: dict[str, object] | tuple[float, ...],
        *,
        default_radius: float,
        default_color: str,
        default_edgecolor: str,
    ) -> tuple[float, float, float, str, str, str]:
        if isinstance(marker, dict):
            rel_x = float(marker.get("x", 0.5))
            rel_y = float(marker.get("y", liquid_level * 0.65))
            radius = float(marker.get("radius", marker.get("r", default_radius)))
            color = str(marker.get("color", marker.get("facecolor", default_color)))
            marker_edgecolor = str(marker.get("edgecolor", default_edgecolor))
            marker_label = str(marker.get("label", ""))
        else:
            if len(marker) not in {2, 3}:
                raise ValueError("reaction vessel markers must be (x, y) or (x, y, r)")
            rel_x = float(marker[0])
            rel_y = float(marker[1])
            radius = float(marker[2]) if len(marker) == 3 else default_radius
            color = default_color
            marker_edgecolor = default_edgecolor
            marker_label = ""
        if not (0 <= rel_x <= 1 and 0 <= rel_y <= 1):
            raise ValueError("reaction vessel marker coordinates must be between 0 and 1")
        if radius <= 0:
            raise ValueError("reaction vessel marker radius values must be positive")
        return rel_x, rel_y, radius, color, marker_edgecolor, marker_label

    for marker in bubbles:
        rel_x, rel_y, radius, color, marker_edgecolor, marker_label = parse_marker(
            marker,
            default_radius=0.035,
            default_color="#FFFFFF",
            default_edgecolor=DEFAULT_PALETTE["cyan"],
        )
        center = (x0 + rel_x * width, y0 + rel_y * height)
        bubble = Circle(
            center,
            radius=radius * min(width, height),
            facecolor=color,
            edgecolor=marker_edgecolor,
            linewidth=0.65,
            alpha=0.9,
            zorder=zorder + 3,
        )
        ax.add_patch(bubble)
        artists.append(bubble)
        if marker_label:
            artists.append(ax.text(center[0], center[1], marker_label, ha="center", va="center", fontsize=fontsize - 1.5, color=edgecolor, zorder=zorder + 4))

    for marker in particles:
        rel_x, rel_y, radius, color, marker_edgecolor, marker_label = parse_marker(
            marker,
            default_radius=0.035,
            default_color=DEFAULT_PALETTE["orange"],
            default_edgecolor="#FFFFFF",
        )
        center = (x0 + rel_x * width, y0 + rel_y * height)
        particle = Circle(
            center,
            radius=radius * min(width, height),
            facecolor=color,
            edgecolor=marker_edgecolor,
            linewidth=0.65,
            zorder=zorder + 4,
        )
        ax.add_patch(particle)
        artists.append(particle)
        if marker_label:
            artists.append(ax.text(center[0], center[1], marker_label, ha="center", va="center", fontsize=fontsize - 1.5, color=_resolve_text_color("auto", color), zorder=zorder + 5))

    for electrode in electrodes:
        rel_x = float(electrode.get("x", 0.5))
        rel_top = float(electrode.get("top", 1.05))
        rel_bottom = float(electrode.get("bottom", max(liquid_level * 0.35, 0.1)))
        rel_width = float(electrode.get("width", 0.045))
        if not (0 <= rel_x <= 1):
            raise ValueError("reaction vessel electrode x values must be between 0 and 1")
        if rel_width <= 0:
            raise ValueError("reaction vessel electrode width must be positive")
        if rel_bottom >= rel_top:
            raise ValueError("reaction vessel electrode bottom must be below top")
        electrode_color = str(electrode.get("color", "#6B7280"))
        electrode_label = str(electrode.get("label", ""))
        rect = Rectangle(
            (x0 + (rel_x - rel_width / 2) * width, y0 + rel_bottom * height),
            rel_width * width,
            (rel_top - rel_bottom) * height,
            facecolor=electrode_color,
            edgecolor=str(electrode.get("edgecolor", edgecolor)),
            linewidth=0.55,
            zorder=zorder + 5,
        )
        ax.add_patch(rect)
        artists.append(rect)
        if electrode_label:
            artists.append(
                ax.text(
                    x0 + rel_x * width,
                    y0 + rel_top * height + 0.04 * height,
                    electrode_label,
                    ha="center",
                    va="bottom",
                    fontsize=fontsize - 1.0,
                    color=edgecolor,
                    zorder=zorder + 6,
                )
            )

    if liquid_label:
        artists.append(
            ax.text(
                x0 + width / 2,
                y0 + max(liquid_level * 0.5, 0.12) * height,
                liquid_label,
                ha="center",
                va="center",
                fontsize=fontsize - 0.5,
                color=_resolve_text_color(textcolor, liquid_color),
                zorder=zorder + 6,
            )
        )

    if label:
        artists.append(
            ax.text(
                x0 + width / 2,
                y0 - 0.12 * height,
                label,
                ha="center",
                va="top",
                fontsize=fontsize,
                color=edgecolor,
                zorder=zorder + 6,
            )
        )

    return artists


def draw_flow_channel(
    ax: Axes,
    xy: tuple[float, float],
    width: float,
    height: float,
    *,
    direction: str = "right",
    facecolor: str = "#F8FBFD",
    edgecolor: str = DEFAULT_PALETTE["blue"],
    flow_color: str = DEFAULT_PALETTE["teal"],
    linewidth: float = 0.9,
    streamlines: int = 3,
    particles: Sequence[dict[str, object] | tuple[float, ...]] = (),
    particle_color: str = DEFAULT_PALETTE["orange"],
    particle_edgecolor: str = "#ffffff",
    particle_radius: float = 0.035,
    label: str = "",
    inlet_label: str = "",
    outlet_label: str = "",
    fontsize: float = 6.5,
    zorder: int = 3,
) -> list[object]:
    """Draw a microfluidic channel, flow reactor, or transport pathway."""

    if width <= 0 or height <= 0:
        raise ValueError("flow channel width and height must be positive")
    if direction not in {"right", "left", "up", "down"}:
        raise ValueError("flow channel direction must be right, left, up, or down")
    if linewidth < 0:
        raise ValueError("flow channel linewidth cannot be negative")
    if streamlines < 0:
        raise ValueError("flow channel streamlines cannot be negative")
    if particle_radius <= 0:
        raise ValueError("flow channel particle_radius must be positive")

    x0, y0 = xy
    artists: list[object] = []
    channel = FancyBboxPatch(
        xy,
        width,
        height,
        boxstyle=f"round,pad=0,rounding_size={min(width, height) * 0.18}",
        facecolor=facecolor,
        edgecolor=edgecolor,
        linewidth=linewidth,
        zorder=zorder,
    )
    ax.add_patch(channel)
    artists.append(channel)

    margin_x = width * 0.14
    margin_y = height * 0.14
    for index in range(int(streamlines)):
        frac = (index + 1) / (streamlines + 1)
        if direction in {"right", "left"}:
            y = y0 + frac * height
            start = (x0 + margin_x, y)
            end = (x0 + width - margin_x, y)
            if direction == "left":
                start, end = end, start
        else:
            x = x0 + frac * width
            start = (x, y0 + margin_y)
            end = (x, y0 + height - margin_y)
            if direction == "down":
                start, end = end, start
        artists.append(draw_arrow(ax, start, end, color=flow_color, linewidth=linewidth, mutation_scale=8.5, zorder=zorder + 2))

    def parse_particle(marker: dict[str, object] | tuple[float, ...]) -> tuple[float, float, float, str, str, str]:
        if isinstance(marker, dict):
            rel_x = float(marker.get("x", 0.5))
            rel_y = float(marker.get("y", 0.5))
            radius = float(marker.get("radius", marker.get("r", particle_radius)))
            color = str(marker.get("color", marker.get("facecolor", particle_color)))
            marker_edgecolor = str(marker.get("edgecolor", particle_edgecolor))
            marker_label = str(marker.get("label", ""))
        else:
            if len(marker) not in {2, 3}:
                raise ValueError("flow channel particles must be (x, y) or (x, y, r)")
            rel_x = float(marker[0])
            rel_y = float(marker[1])
            radius = float(marker[2]) if len(marker) == 3 else particle_radius
            color = particle_color
            marker_edgecolor = particle_edgecolor
            marker_label = ""
        if not (0 <= rel_x <= 1 and 0 <= rel_y <= 1):
            raise ValueError("flow channel particle coordinates must be between 0 and 1")
        if radius <= 0:
            raise ValueError("flow channel particle radius values must be positive")
        return rel_x, rel_y, radius, color, marker_edgecolor, marker_label

    for marker in particles:
        rel_x, rel_y, radius, color, marker_edgecolor, marker_label = parse_particle(marker)
        center = (x0 + rel_x * width, y0 + rel_y * height)
        particle = Circle(
            center,
            radius=radius * min(width, height),
            facecolor=color,
            edgecolor=marker_edgecolor,
            linewidth=0.65,
            zorder=zorder + 3,
        )
        ax.add_patch(particle)
        artists.append(particle)
        if marker_label:
            artists.append(
                ax.text(
                    center[0],
                    center[1],
                    marker_label,
                    ha="center",
                    va="center",
                    fontsize=fontsize - 1.5,
                    color=_resolve_text_color("auto", color),
                    zorder=zorder + 4,
                )
            )

    if label:
        artists.append(
            ax.text(
                x0 + width / 2,
                y0 + height / 2,
                label,
                ha="center",
                va="center",
                fontsize=fontsize,
                color=edgecolor,
                zorder=zorder + 4,
            )
        )

    label_specs: list[tuple[str, tuple[float, float], str, str]] = []
    if direction == "right":
        label_specs = [(inlet_label, (x0 - 0.04 * width, y0 + height / 2), "right", "center"), (outlet_label, (x0 + width + 0.04 * width, y0 + height / 2), "left", "center")]
    elif direction == "left":
        label_specs = [(inlet_label, (x0 + width + 0.04 * width, y0 + height / 2), "left", "center"), (outlet_label, (x0 - 0.04 * width, y0 + height / 2), "right", "center")]
    elif direction == "up":
        label_specs = [(inlet_label, (x0 + width / 2, y0 - 0.08 * height), "center", "top"), (outlet_label, (x0 + width / 2, y0 + height + 0.08 * height), "center", "bottom")]
    elif direction == "down":
        label_specs = [(inlet_label, (x0 + width / 2, y0 + height + 0.08 * height), "center", "bottom"), (outlet_label, (x0 + width / 2, y0 - 0.08 * height), "center", "top")]

    for text, position, ha, va in label_specs:
        if text:
            artists.append(ax.text(position[0], position[1], text, ha=ha, va=va, fontsize=fontsize - 0.5, color=edgecolor, zorder=zorder + 4))

    return artists


def draw_molecule_like_structure(
    ax: Axes,
    centers: Iterable[tuple[float, float]],
    *,
    radius: float = 0.12,
    atom_color: str = DEFAULT_PALETTE["cyan"],
    bond_color: str = DEFAULT_PALETTE["dark"],
    linewidth: float = 1.0,
) -> None:
    """Draw a simple connected ball-and-stick motif for mechanism schematics."""

    points = list(centers)
    for start, end in zip(points[:-1], points[1:]):
        ax.plot(
            [start[0], end[0]],
            [start[1], end[1]],
            color=bond_color,
            linewidth=linewidth,
            solid_capstyle="round",
            zorder=2,
        )
    for point in points:
        ax.add_patch(
            Circle(
                point,
                radius=radius,
                facecolor=atom_color,
                edgecolor="white",
                linewidth=0.8,
                zorder=3,
            )
        )


def draw_core_shell_particle(
    ax: Axes,
    center: tuple[float, float],
    core_radius: float,
    *,
    shell_thickness: float = 0.18,
    core_color: str = DEFAULT_PALETTE["blue"],
    shell_color: str = "#E8F6F2",
    edgecolor: str = "#ffffff",
    linewidth: float = 0.9,
    core_label: str = "",
    shell_label: str = "",
    textcolor: str = "auto",
    fontsize: float = 6.5,
    ligand_count: int = 0,
    ligand_length: float = 0.22,
    ligand_color: str = DEFAULT_PALETTE["dark"],
    ligand_linewidth: float = 0.8,
    start_angle: float = 90.0,
    zorder: int = 4,
) -> list[object]:
    """Draw a core-shell nanoparticle, capsule, or coated material motif."""

    if core_radius <= 0:
        raise ValueError("core-shell particle core_radius must be positive")
    if shell_thickness < 0:
        raise ValueError("core-shell particle shell_thickness cannot be negative")
    if ligand_count < 0:
        raise ValueError("core-shell particle ligand_count cannot be negative")
    if ligand_length < 0:
        raise ValueError("core-shell particle ligand_length cannot be negative")

    x0, y0 = center
    shell_radius = core_radius + shell_thickness
    artists: list[object] = []

    if shell_thickness > 0:
        shell = Circle(
            center,
            radius=shell_radius,
            facecolor=shell_color,
            edgecolor=edgecolor,
            linewidth=linewidth,
            zorder=zorder,
        )
        ax.add_patch(shell)
        artists.append(shell)

    core = Circle(
        center,
        radius=core_radius,
        facecolor=core_color,
        edgecolor=edgecolor,
        linewidth=linewidth,
        zorder=zorder + 1,
    )
    ax.add_patch(core)
    artists.append(core)

    if ligand_count:
        for index in range(ligand_count):
            angle = np.deg2rad(start_angle + index * 360.0 / ligand_count)
            unit = np.asarray([np.cos(angle), np.sin(angle)])
            start = np.asarray(center) + unit * shell_radius
            end = np.asarray(center) + unit * (shell_radius + ligand_length)
            (line,) = ax.plot(
                [start[0], end[0]],
                [start[1], end[1]],
                color=ligand_color,
                linewidth=ligand_linewidth,
                solid_capstyle="round",
                zorder=zorder - 1,
            )
            artists.append(line)

    if core_label:
        core_text = ax.text(
            x0,
            y0,
            core_label,
            ha="center",
            va="center",
            fontsize=fontsize,
            color=_resolve_text_color(textcolor, core_color),
            zorder=zorder + 2,
        )
        artists.append(core_text)

    if shell_label and shell_thickness > 0:
        shell_text = ax.text(
            x0,
            y0 + core_radius + shell_thickness / 2,
            shell_label,
            ha="center",
            va="center",
            fontsize=fontsize - 0.5,
            color=_resolve_text_color(textcolor, shell_color),
            zorder=zorder + 2,
        )
        artists.append(shell_text)

    return artists


def draw_particle_cluster(
    ax: Axes,
    center: tuple[float, float],
    particles: Sequence[dict[str, object] | tuple[float, ...]] | None = None,
    *,
    scale: float = 1.0,
    default_radius: float = 0.08,
    colors: Sequence[str] | str = (DEFAULT_PALETTE["blue"], DEFAULT_PALETTE["cyan"], DEFAULT_PALETTE["teal"]),
    edgecolor: str = "#ffffff",
    highlight_indices: Iterable[int] = (),
    highlight_color: str = DEFAULT_PALETTE["orange"],
    label: str = "",
    textcolor: str = "auto",
    fontsize: float = 5.8,
    linewidth: float = 0.65,
    alpha: float = 1.0,
    zorder: int = 4,
) -> list[object]:
    """Draw an editable irregular cluster of nanoparticles or droplets.

    Particle tuples are relative to ``center`` and may be ``(dx, dy)``,
    ``(dx, dy, radius)``, or ``(dx, dy, radius, color)``. Dict entries accept
    ``dx``/``dy`` or ``offset=(dx, dy)``, plus optional ``radius``, ``color``,
    ``edgecolor``, and ``label``. This keeps catalyst aggregates, particle
    clusters, droplets, or colloids directly editable after tracing a reference.
    """

    if scale <= 0:
        raise ValueError("particle cluster scale must be positive")
    if default_radius <= 0:
        raise ValueError("particle cluster default_radius must be positive")
    if linewidth < 0:
        raise ValueError("particle cluster linewidth cannot be negative")
    if not (0 <= alpha <= 1):
        raise ValueError("particle cluster alpha must be between 0 and 1")

    default_particles: tuple[tuple[float, float, float], ...] = (
        (-0.16, 0.02, 0.11),
        (0.0, 0.08, 0.13),
        (0.16, 0.0, 0.1),
        (-0.04, -0.14, 0.095),
        (0.15, -0.15, 0.075),
        (-0.2, -0.11, 0.07),
        (0.06, 0.22, 0.065),
    )
    particle_specs = tuple(default_particles if particles is None else particles)
    if not particle_specs:
        raise ValueError("particle cluster requires at least one particle")

    palette = (colors,) if isinstance(colors, str) else tuple(colors)
    if not palette:
        raise ValueError("particle cluster colors must contain at least one color")
    highlighted = set(highlight_indices)

    def parse_particle(item: dict[str, object] | tuple[float, ...], index: int) -> tuple[float, float, float, str, str, str]:
        if isinstance(item, dict):
            if "offset" in item:
                try:
                    offset = tuple(item["offset"])  # type: ignore[arg-type]
                except TypeError as exc:
                    raise ValueError("particle cluster offset must contain dx,dy") from exc
                if len(offset) != 2:
                    raise ValueError("particle cluster offset must contain dx,dy")
                dx = float(offset[0])
                dy = float(offset[1])
            else:
                dx = float(item.get("dx", 0.0))
                dy = float(item.get("dy", 0.0))
            radius = float(item.get("radius", item.get("r", default_radius)))
            color = str(item.get("color", item.get("facecolor", palette[index % len(palette)])))
            particle_edgecolor = str(item.get("edgecolor", edgecolor))
            particle_label = str(item.get("label", ""))
        else:
            if len(item) not in {2, 3, 4}:
                raise ValueError("particle cluster tuples must be (dx, dy), (dx, dy, r), or (dx, dy, r, color)")
            dx = float(item[0])
            dy = float(item[1])
            radius = float(item[2]) if len(item) >= 3 else default_radius
            color = str(item[3]) if len(item) == 4 else palette[index % len(palette)]
            particle_edgecolor = edgecolor
            particle_label = ""
        if radius <= 0:
            raise ValueError("particle cluster radius values must be positive")
        if index in highlighted:
            color = highlight_color
        return dx, dy, radius, color, particle_edgecolor, particle_label

    artists: list[object] = []
    x0, y0 = center
    for index, item in enumerate(particle_specs):
        dx, dy, radius, color, particle_edgecolor, particle_label = parse_particle(item, index)
        particle_center = (x0 + dx * scale, y0 + dy * scale)
        particle = Circle(
            particle_center,
            radius=radius * scale,
            facecolor=color,
            edgecolor=particle_edgecolor,
            linewidth=linewidth,
            alpha=alpha,
            zorder=zorder + index * 0.01 + (0.5 if index in highlighted else 0),
        )
        ax.add_patch(particle)
        artists.append(particle)
        if particle_label:
            text = ax.text(
                particle_center[0],
                particle_center[1],
                particle_label,
                ha="center",
                va="center",
                fontsize=fontsize,
                color=_resolve_text_color(textcolor, color),
                zorder=zorder + 1,
            )
            artists.append(text)

    if label:
        artists.append(
            ax.text(
                x0,
                y0 - 0.38 * scale,
                label,
                ha="center",
                va="top",
                fontsize=fontsize,
                color=DEFAULT_PALETTE["dark"],
                zorder=zorder + 1,
            )
        )

    return artists


def draw_particle_lattice(
    ax: Axes,
    origin: tuple[float, float],
    rows: int,
    cols: int,
    *,
    spacing: tuple[float, float] = (0.28, 0.24),
    radius: float = 0.055,
    stagger: bool = True,
    particle_color: str = DEFAULT_PALETTE["cyan"],
    edgecolor: str = "#ffffff",
    defect_sites: Iterable[tuple[int, int]] = (),
    defect_color: str = DEFAULT_PALETTE["red"],
    highlight_sites: Iterable[tuple[int, int]] = (),
    highlight_color: str = DEFAULT_PALETTE["orange"],
    linewidth: float = 0.6,
    zorder: int = 4,
) -> list[Circle]:
    """Draw a reusable particle or lattice array with optional defect sites."""

    if rows <= 0 or cols <= 0:
        raise ValueError("particle lattice rows and cols must be positive")
    if spacing[0] <= 0 or spacing[1] <= 0 or radius <= 0:
        raise ValueError("particle lattice spacing and radius must be positive")

    defect_set = set(defect_sites)
    highlight_set = set(highlight_sites)
    particles: list[Circle] = []
    x0, y0 = origin
    for row in range(rows):
        for col in range(cols):
            site = (row, col)
            offset_x = spacing[0] * 0.5 if stagger and row % 2 else 0.0
            center = (x0 + col * spacing[0] + offset_x, y0 + row * spacing[1])
            color = particle_color
            if site in highlight_set:
                color = highlight_color
            if site in defect_set:
                color = defect_color
            particle = Circle(
                center,
                radius=radius,
                facecolor=color,
                edgecolor=edgecolor,
                linewidth=linewidth,
                zorder=zorder + (1 if site in defect_set or site in highlight_set else 0),
            )
            ax.add_patch(particle)
            particles.append(particle)
    return particles


def draw_crystal_unit_cell(
    ax: Axes,
    origin: tuple[float, float],
    *,
    size: tuple[float, float] = (0.9, 0.62),
    offset: tuple[float, float] = (0.24, 0.2),
    facecolors: Sequence[str] = ("#F8FBFD", "#E8F1FB", "#E8F6F2"),
    edgecolor: str = DEFAULT_PALETTE["dark"],
    linewidth: float = 0.8,
    lattice_points: bool = True,
    basis_points: Sequence[dict[str, object] | tuple[float, ...]] = (),
    point_radius: float = 0.035,
    point_color: str = DEFAULT_PALETTE["cyan"],
    point_edgecolor: str = "#ffffff",
    labels: Sequence[str] | None = ("a", "b", "c"),
    fontsize: float = 6.2,
    zorder: int = 3,
) -> list[object]:
    """Draw a pseudo-3D crystal unit cell with optional basis points.

    ``basis_points`` use relative ``(a, b, c)`` coordinates from 0 to 1, either
    as tuples or dictionaries with ``a``/``b``/``c`` (or ``x``/``y``/``z``)
    keys. The result stays fully vector-editable for manuscript figures.
    """

    width, height = size
    dx, dy = offset
    if width <= 0 or height <= 0:
        raise ValueError("crystal unit cell size values must be positive")
    if dx < 0 or dy < 0:
        raise ValueError("crystal unit cell offset values cannot be negative")
    if linewidth < 0:
        raise ValueError("crystal unit cell linewidth cannot be negative")
    if point_radius <= 0:
        raise ValueError("crystal unit cell point_radius must be positive")
    if len(facecolors) < 3:
        raise ValueError("crystal unit cell requires at least three facecolors")
    if labels is not None and len(labels) != 3:
        raise ValueError("crystal unit cell labels must contain a, b, and c entries")

    o = np.asarray(origin, dtype=float)
    a_vec = np.asarray([width, 0.0])
    b_vec = np.asarray([0.0, height])
    c_vec = np.asarray([dx, dy])
    p000 = o
    p100 = o + a_vec
    p010 = o + b_vec
    p110 = o + a_vec + b_vec
    p001 = o + c_vec
    p101 = o + a_vec + c_vec
    p011 = o + b_vec + c_vec
    p111 = o + a_vec + b_vec + c_vec

    faces = [
        ([p100, p101, p111, p110], facecolors[1]),
        ([p010, p110, p111, p011], facecolors[2]),
        ([p000, p100, p110, p010], facecolors[0]),
    ]
    artists: list[object] = []
    for vertices, color in faces:
        patch = Polygon(
            vertices,
            closed=True,
            facecolor=color,
            edgecolor=edgecolor,
            linewidth=linewidth,
            alpha=0.9,
            zorder=zorder,
        )
        ax.add_patch(patch)
        artists.append(patch)

    back_edges = [(p000, p001), (p001, p101), (p001, p011), (p011, p111), (p101, p111)]
    for start, end in back_edges:
        (line,) = ax.plot(
            [start[0], end[0]],
            [start[1], end[1]],
            color=edgecolor,
            linewidth=linewidth,
            alpha=0.7,
            zorder=zorder + 1,
        )
        artists.append(line)

    def map_basis(point: dict[str, object] | tuple[float, ...]) -> tuple[np.ndarray, float, str, str, str]:
        if isinstance(point, dict):
            rel_a = float(point.get("a", point.get("x", 0.5)))
            rel_b = float(point.get("b", point.get("y", 0.5)))
            rel_c = float(point.get("c", point.get("z", 0.5)))
            radius = float(point.get("radius", point.get("r", point_radius)))
            color = str(point.get("color", point.get("facecolor", point_color)))
            label = str(point.get("label", ""))
        else:
            if len(point) not in {3, 4}:
                raise ValueError("crystal unit cell basis points must be (a, b, c) or (a, b, c, r)")
            rel_a = float(point[0])
            rel_b = float(point[1])
            rel_c = float(point[2])
            radius = float(point[3]) if len(point) == 4 else point_radius
            color = point_color
            label = ""
        if not (0 <= rel_a <= 1 and 0 <= rel_b <= 1 and 0 <= rel_c <= 1):
            raise ValueError("crystal unit cell basis coordinates must be between 0 and 1")
        if radius <= 0:
            raise ValueError("crystal unit cell basis point radius values must be positive")
        position = o + rel_a * a_vec + rel_b * b_vec + rel_c * c_vec
        return position, radius, color, point_edgecolor, label

    if lattice_points:
        for corner in (p000, p100, p010, p110, p001, p101, p011, p111):
            marker = Circle(
                tuple(corner),
                radius=point_radius * min(width, height),
                facecolor=point_color,
                edgecolor=point_edgecolor,
                linewidth=0.6,
                zorder=zorder + 2,
            )
            ax.add_patch(marker)
            artists.append(marker)

    for point in basis_points:
        position, radius, color, marker_edgecolor, label = map_basis(point)
        marker = Circle(
            tuple(position),
            radius=radius * min(width, height),
            facecolor=color,
            edgecolor=marker_edgecolor,
            linewidth=0.65,
            zorder=zorder + 3,
        )
        ax.add_patch(marker)
        artists.append(marker)
        if label:
            artists.append(
                ax.text(
                    position[0],
                    position[1] + radius * min(width, height) * 1.55,
                    label,
                    ha="center",
                    va="bottom",
                    fontsize=fontsize - 1.0,
                    color=edgecolor,
                    zorder=zorder + 4,
                )
            )

    if labels is not None:
        label_positions = [
            ((p000 + p100) / 2 + np.asarray([0.0, -0.1 * height]), labels[0]),
            ((p000 + p010) / 2 + np.asarray([-0.09 * width, 0.0]), labels[1]),
            ((p100 + p101) / 2 + np.asarray([0.04 * width, 0.04 * height]), labels[2]),
        ]
        for position, label in label_positions:
            if label:
                artists.append(
                    ax.text(
                        float(position[0]),
                        float(position[1]),
                        str(label),
                        ha="center",
                        va="center",
                        fontsize=fontsize,
                        color=edgecolor,
                        zorder=zorder + 4,
                    )
                )

    return artists


def draw_material_flake(
    ax: Axes,
    origin: tuple[float, float],
    *,
    size: tuple[float, float] = (1.0, 0.55),
    vertices: Sequence[tuple[float, float]] | None = None,
    layers: int = 1,
    layer_offset: tuple[float, float] = (0.08, -0.055),
    facecolor: str = "#E8F6F2",
    edgecolor: str = DEFAULT_PALETTE["teal"],
    linewidth: float = 0.85,
    alpha: float = 0.92,
    sites: Sequence[dict[str, object] | tuple[float, ...]] = (),
    site_color: str = DEFAULT_PALETTE["orange"],
    site_edgecolor: str = "#ffffff",
    site_radius: float = 0.035,
    label: str = "",
    textcolor: str = "auto",
    fontsize: float = 6.4,
    zorder: int = 3,
) -> list[object]:
    """Draw an editable 2D material flake or nanosheet with optional sites.

    ``vertices`` and ``sites`` use relative coordinates inside the flake
    bounding box. This makes it easy to resize or reshape a graphene, MXene,
    layered-oxide, or sheet-like catalyst cartoon from a reference figure.
    """

    width, height = size
    if width <= 0 or height <= 0:
        raise ValueError("material flake size values must be positive")
    if layers <= 0:
        raise ValueError("material flake layers must be positive")
    if linewidth < 0:
        raise ValueError("material flake linewidth cannot be negative")
    if not 0 <= alpha <= 1:
        raise ValueError("material flake alpha must be between 0 and 1")
    if site_radius <= 0:
        raise ValueError("material flake site_radius must be positive")

    rel_vertices = vertices if vertices is not None else (
        (0.02, 0.42),
        (0.18, 0.82),
        (0.55, 0.96),
        (0.96, 0.66),
        (0.88, 0.22),
        (0.48, 0.06),
        (0.14, 0.16),
    )
    vertex_array = np.asarray(rel_vertices, dtype=float)
    if vertex_array.ndim != 2 or vertex_array.shape[1] != 2 or len(vertex_array) < 3:
        raise ValueError("material flake vertices must contain at least three (x, y) points")
    if np.any((vertex_array < 0) | (vertex_array > 1)):
        raise ValueError("material flake vertices must be between 0 and 1")

    x0, y0 = origin
    artists: list[object] = []
    for layer_index in range(layers - 1, -1, -1):
        offset_x = layer_index * layer_offset[0]
        offset_y = layer_index * layer_offset[1]
        points = np.column_stack((x0 + offset_x + vertex_array[:, 0] * width, y0 + offset_y + vertex_array[:, 1] * height))
        patch = Polygon(
            points,
            closed=True,
            facecolor=facecolor,
            edgecolor=edgecolor,
            linewidth=linewidth,
            alpha=alpha * (0.72 if layer_index else 1.0),
            zorder=zorder + (layers - layer_index),
        )
        ax.add_patch(patch)
        artists.append(patch)

    def parse_site(site: dict[str, object] | tuple[float, ...]) -> tuple[float, float, float, str, str, str]:
        if isinstance(site, dict):
            rel_x = float(site.get("x", 0.5))
            rel_y = float(site.get("y", 0.5))
            radius = float(site.get("radius", site.get("r", site_radius)))
            color = str(site.get("color", site.get("facecolor", site_color)))
            marker_edgecolor = str(site.get("edgecolor", site_edgecolor))
            site_label = str(site.get("label", ""))
        else:
            if len(site) not in {2, 3}:
                raise ValueError("material flake sites must be (x, y) or (x, y, r)")
            rel_x = float(site[0])
            rel_y = float(site[1])
            radius = float(site[2]) if len(site) == 3 else site_radius
            color = site_color
            marker_edgecolor = site_edgecolor
            site_label = ""
        if not (0 <= rel_x <= 1 and 0 <= rel_y <= 1):
            raise ValueError("material flake site coordinates must be between 0 and 1")
        if radius <= 0:
            raise ValueError("material flake site radius values must be positive")
        return rel_x, rel_y, radius, color, marker_edgecolor, site_label

    for site in sites:
        rel_x, rel_y, radius, color, marker_edgecolor, site_label = parse_site(site)
        center = (x0 + rel_x * width, y0 + rel_y * height)
        marker = Circle(
            center,
            radius=radius * min(width, height),
            facecolor=color,
            edgecolor=marker_edgecolor,
            linewidth=0.65,
            zorder=zorder + layers + 2,
        )
        ax.add_patch(marker)
        artists.append(marker)
        if site_label:
            artists.append(
                ax.text(
                    center[0],
                    center[1] + radius * min(width, height) * 1.65,
                    site_label,
                    ha="center",
                    va="bottom",
                    fontsize=fontsize - 1.0,
                    color=edgecolor,
                    zorder=zorder + layers + 3,
                )
            )

    if label:
        artists.append(
            ax.text(
                x0 + width / 2,
                y0 + height / 2,
                label,
                ha="center",
                va="center",
                fontsize=fontsize,
                color=_resolve_text_color(textcolor, facecolor),
                zorder=zorder + layers + 3,
            )
        )

    return artists


def draw_porous_layer(
    ax: Axes,
    xy: tuple[float, float],
    width: float,
    height: float,
    *,
    pores: Sequence[dict[str, object] | tuple[float, ...]] | None = None,
    facecolor: str = "#E8F6F2",
    edgecolor: str = DEFAULT_PALETTE["teal"],
    pore_facecolor: str = "#ffffff",
    pore_edgecolor: str = "#B8C2CC",
    linewidth: float = 0.9,
    pore_linewidth: float = 0.6,
    label: str = "",
    textcolor: str = "auto",
    fontsize: float = 6.6,
    zorder: int = 3,
) -> list[object]:
    """Draw a porous membrane, catalyst layer, or filtration layer schematic.

    Pore coordinates are relative to the layer: ``(0, 0)`` is the lower-left
    corner and ``(1, 1)`` is the upper-right corner. Tuple pores may be
    ``(x, y, r)`` for circular pores or ``(x, y, rx, ry)`` for ellipses.
    Dictionary pores may use ``x``, ``y``, ``radius``/``r``, or ``rx``/``ry``.
    """

    if width <= 0 or height <= 0:
        raise ValueError("porous layer width and height must be positive")
    if linewidth < 0 or pore_linewidth < 0:
        raise ValueError("porous layer linewidth values cannot be negative")

    x0, y0 = xy
    artists: list[object] = []
    layer = Rectangle(
        xy,
        width,
        height,
        facecolor=facecolor,
        edgecolor=edgecolor,
        linewidth=linewidth,
        zorder=zorder,
    )
    ax.add_patch(layer)
    artists.append(layer)

    pore_specs = pores if pores is not None else (
        (0.18, 0.34, 0.08),
        (0.36, 0.66, 0.065),
        (0.58, 0.42, 0.09, 0.055),
        (0.78, 0.72, 0.07),
    )

    def parse_pore(pore: dict[str, object] | tuple[float, ...]) -> tuple[float, float, float, float, str, str]:
        if isinstance(pore, dict):
            rel_x = float(pore.get("x", 0.5))
            rel_y = float(pore.get("y", 0.5))
            if "rx" in pore or "ry" in pore:
                rel_rx = float(pore.get("rx", pore.get("radius", pore.get("r", 0.06))))
                rel_ry = float(pore.get("ry", pore.get("radius", pore.get("r", 0.06))))
            else:
                radius = float(pore.get("radius", pore.get("r", 0.06)))
                rel_rx = radius * min(width, height) / width
                rel_ry = radius * min(width, height) / height
            fill = str(pore.get("facecolor", pore.get("color", pore_facecolor)))
            edge = str(pore.get("edgecolor", pore_edgecolor))
        else:
            if len(pore) not in {3, 4}:
                raise ValueError("porous layer pore tuples must be (x, y, r) or (x, y, rx, ry)")
            rel_x = float(pore[0])
            rel_y = float(pore[1])
            if len(pore) == 3:
                radius = float(pore[2])
                rel_rx = radius * min(width, height) / width
                rel_ry = radius * min(width, height) / height
            else:
                rel_rx = float(pore[2])
                rel_ry = float(pore[3])
            fill = pore_facecolor
            edge = pore_edgecolor
        if not (0 <= rel_x <= 1 and 0 <= rel_y <= 1):
            raise ValueError("porous layer pore coordinates must be between 0 and 1")
        if rel_rx <= 0 or rel_ry <= 0:
            raise ValueError("porous layer pore radius values must be positive")
        return rel_x, rel_y, rel_rx, rel_ry, fill, edge

    for pore in pore_specs:
        rel_x, rel_y, rel_rx, rel_ry, fill, edge = parse_pore(pore)
        pore_patch = Ellipse(
            (x0 + rel_x * width, y0 + rel_y * height),
            width=2 * rel_rx * width,
            height=2 * rel_ry * height,
            facecolor=fill,
            edgecolor=edge,
            linewidth=pore_linewidth,
            zorder=zorder + 1,
        )
        ax.add_patch(pore_patch)
        artists.append(pore_patch)

    if label:
        label_artist = ax.text(
            x0 + width / 2,
            y0 + height / 2,
            label,
            ha="center",
            va="center",
            fontsize=fontsize,
            color=_resolve_text_color(textcolor, facecolor),
            zorder=zorder + 2,
        )
        artists.append(label_artist)

    return artists


def draw_rough_surface(
    ax: Axes,
    xy: tuple[float, float],
    width: float,
    height: float,
    *,
    surface_points: Sequence[tuple[float, float]] | None = None,
    roughness: float = 0.16,
    samples: int = 64,
    facecolor: str = "#EEF6FA",
    edgecolor: str = DEFAULT_PALETTE["blue"],
    surface_color: str | None = None,
    linewidth: float = 0.9,
    sites: Sequence[dict[str, object] | tuple[float, ...]] = (),
    site_color: str = DEFAULT_PALETTE["orange"],
    site_edgecolor: str = "#ffffff",
    site_radius: float = 0.04,
    label: str = "",
    textcolor: str = "auto",
    fontsize: float = 6.5,
    zorder: int = 3,
) -> list[object]:
    """Draw a rough material surface or interface with optional active sites.

    ``surface_points`` are relative coordinates along the top surface. Their
    x values must increase from left to right. y values are relative to the
    layer height, where ``1`` is the nominal flat top and values above 1 create
    protrusions. Site coordinates use the same relative layer coordinate system.
    """

    if width <= 0 or height <= 0:
        raise ValueError("rough surface width and height must be positive")
    if roughness < 0:
        raise ValueError("rough surface roughness cannot be negative")
    if samples < 2:
        raise ValueError("rough surface samples must be at least 2")
    if linewidth < 0:
        raise ValueError("rough surface linewidth cannot be negative")
    if site_radius <= 0:
        raise ValueError("rough surface site_radius must be positive")

    x0, y0 = xy
    if surface_points is None:
        rel_x = np.linspace(0.0, 1.0, int(samples))
        profile = np.sin(rel_x * np.pi * 3.0) + 0.45 * np.sin(rel_x * np.pi * 7.0 + 0.5)
        rel_y = 1.0 + roughness * profile
    else:
        if len(surface_points) < 2:
            raise ValueError("rough surface requires at least two surface points")
        point_array = np.asarray(surface_points, dtype=float)
        rel_x = point_array[:, 0]
        rel_y = point_array[:, 1]
        if np.any(np.diff(rel_x) <= 0):
            raise ValueError("rough surface point x values must increase")
        if np.any((rel_x < 0) | (rel_x > 1)):
            raise ValueError("rough surface point x values must be between 0 and 1")
        if np.any(rel_y <= 0):
            raise ValueError("rough surface point y values must be positive")

    top_points = np.column_stack((x0 + rel_x * width, y0 + rel_y * height))
    vertices = [(x0, y0), (x0 + width, y0), *map(tuple, top_points[::-1]), (x0, y0)]
    codes = [MplPath.MOVETO, MplPath.LINETO, *([MplPath.LINETO] * len(top_points)), MplPath.CLOSEPOLY]
    surface_patch = PathPatch(
        MplPath(vertices, codes),
        facecolor=facecolor,
        edgecolor=edgecolor,
        linewidth=linewidth,
        zorder=zorder,
    )
    ax.add_patch(surface_patch)
    artists: list[object] = [surface_patch]

    (surface_line,) = ax.plot(
        top_points[:, 0],
        top_points[:, 1],
        color=surface_color or edgecolor,
        linewidth=linewidth + 0.15,
        solid_capstyle="round",
        solid_joinstyle="round",
        zorder=zorder + 1,
    )
    artists.append(surface_line)

    def parse_site(site: dict[str, object] | tuple[float, ...]) -> tuple[float, float, float, str, str, str]:
        if isinstance(site, dict):
            rel_site_x = float(site.get("x", 0.5))
            rel_site_y = float(site.get("y", 1.0))
            radius = float(site.get("radius", site.get("r", site_radius)))
            fill = str(site.get("color", site.get("facecolor", site_color)))
            edge = str(site.get("edgecolor", site_edgecolor))
            site_label = str(site.get("label", ""))
        else:
            if len(site) not in {2, 3}:
                raise ValueError("rough surface site tuples must be (x, y) or (x, y, r)")
            rel_site_x = float(site[0])
            rel_site_y = float(site[1])
            radius = float(site[2]) if len(site) == 3 else site_radius
            fill = site_color
            edge = site_edgecolor
            site_label = ""
        if not (0 <= rel_site_x <= 1):
            raise ValueError("rough surface site x values must be between 0 and 1")
        if rel_site_y <= 0:
            raise ValueError("rough surface site y values must be positive")
        if radius <= 0:
            raise ValueError("rough surface site radius values must be positive")
        return rel_site_x, rel_site_y, radius, fill, edge, site_label

    for site in sites:
        rel_site_x, rel_site_y, radius, fill, edge, site_label = parse_site(site)
        center = (x0 + rel_site_x * width, y0 + rel_site_y * height)
        marker = Circle(
            center,
            radius=radius * min(width, height),
            facecolor=fill,
            edgecolor=edge,
            linewidth=0.65,
            zorder=zorder + 2,
        )
        ax.add_patch(marker)
        artists.append(marker)
        if site_label:
            site_text = ax.text(
                center[0],
                center[1] + radius * min(width, height) * 1.65,
                site_label,
                ha="center",
                va="bottom",
                fontsize=fontsize - 1.0,
                color=edgecolor,
                zorder=zorder + 3,
            )
            artists.append(site_text)

    if label:
        label_artist = ax.text(
            x0 + width / 2,
            y0 + height * 0.45,
            label,
            ha="center",
            va="center",
            fontsize=fontsize,
            color=_resolve_text_color(textcolor, facecolor),
            zorder=zorder + 3,
        )
        artists.append(label_artist)

    return artists


def draw_layer_stack(
    ax: Axes,
    origin: tuple[float, float],
    sizes: Sequence[tuple[float, float]],
    colors: Sequence[str],
    labels: Sequence[str] | None = None,
    *,
    offset: tuple[float, float] = (0.18, 0.12),
    edgecolor: str = "#2f3a45",
    linewidth: float = 0.9,
    fontsize: float = 7.0,
) -> None:
    """Draw a compact pseudo-3D layered material stack."""

    x0, y0 = origin
    labels = labels or [""] * len(sizes)
    for index, ((width, height), color, label) in enumerate(zip(sizes, colors, labels)):
        dx = index * offset[0]
        dy = index * offset[1]
        layer_thickness = max(height, offset[1])
        polygon = Polygon(
            [
                (x0 + dx, y0 + dy),
                (x0 + dx + width, y0 + dy),
                (x0 + dx + width + offset[0], y0 + dy + offset[1]),
                (x0 + dx + offset[0], y0 + dy + offset[1]),
            ],
            closed=True,
            facecolor=color,
            edgecolor=edgecolor,
            linewidth=linewidth,
            zorder=2 + index,
        )
        ax.add_patch(polygon)
        if label:
            ax.text(
                x0 + dx + width / 2 + offset[0] / 2,
                y0 + dy + layer_thickness / 2,
                label,
                ha="center",
                va="center",
                fontsize=fontsize,
                color="#ffffff" if index % 2 else DEFAULT_PALETTE["dark"],
                zorder=5 + index,
            )


def draw_cross_section(
    ax: Axes,
    origin: tuple[float, float],
    width: float,
    layers: Sequence[dict[str, object]],
    *,
    edgecolor: str = DEFAULT_PALETTE["dark"],
    linewidth: float = 0.8,
    fontsize: float = 6.4,
    textcolor: str = DEFAULT_PALETTE["dark"],
    show_thickness: bool = True,
    thickness_offset: float = 0.18,
) -> list[object]:
    """Draw a clean 2D device, membrane, or material cross-section stack."""

    if width <= 0:
        raise ValueError("cross-section width must be positive")
    if not layers:
        raise ValueError("cross-section requires at least one layer")

    x0, y0 = origin
    y_cursor = y0
    artists: list[object] = []
    for layer in layers:
        thickness = float(layer.get("thickness", 0))
        if thickness <= 0:
            raise ValueError("cross-section layer thickness values must be positive")
        label = str(layer.get("label", ""))
        color = str(layer.get("color", layer.get("facecolor", "#F4F7FA")))
        layer_edgecolor = str(layer.get("edgecolor", edgecolor))
        patch = Rectangle(
            (x0, y_cursor),
            width,
            thickness,
            facecolor=color,
            edgecolor=layer_edgecolor,
            linewidth=float(layer.get("linewidth", linewidth)),
            zorder=3,
        )
        ax.add_patch(patch)
        artists.append(patch)

        if label:
            text = ax.text(
                x0 + width / 2,
                y_cursor + thickness / 2,
                label,
                ha="center",
                va="center",
                fontsize=float(layer.get("fontsize", fontsize)),
                color=_resolve_text_color(str(layer.get("textcolor", textcolor)), color),
                zorder=4,
            )
            artists.append(text)

        if show_thickness:
            line_x = x0 + width + thickness_offset
            (tick_line,) = ax.plot(
                [line_x, line_x],
                [y_cursor, y_cursor + thickness],
                color=edgecolor,
                linewidth=0.7,
                zorder=4,
            )
            thickness_text = ax.text(
                line_x + thickness_offset * 0.35,
                y_cursor + thickness / 2,
                str(layer.get("thickness_label", f"{thickness:g}")),
                ha="left",
                va="center",
                fontsize=fontsize - 0.4,
                color=textcolor,
                zorder=4,
            )
            artists.extend([tick_line, thickness_text])

        y_cursor += thickness

    return artists


def draw_interface_transport(
    ax: Axes,
    origin: tuple[float, float],
    width: float,
    layers: Sequence[dict[str, object]],
    *,
    transport_arrows: Sequence[dict[str, object]] = (),
    particles: Sequence[dict[str, object]] = (),
    interface_labels: Sequence[dict[str, object]] = (),
    edgecolor: str = DEFAULT_PALETTE["dark"],
    linewidth: float = 0.8,
    fontsize: float = 6.4,
    show_thickness: bool = False,
) -> list[object]:
    """Draw a layered interface schematic with transport arrows and particles.

    Coordinates in ``transport_arrows``, ``particles``, and ``interface_labels``
    are relative to the full cross-section box: ``(0, 0)`` is the lower-left
    corner and ``(1, 1)`` is the upper-right corner. This keeps geometry easy
    to adapt after tracing a reference image.
    """

    if width <= 0:
        raise ValueError("interface transport width must be positive")
    if not layers:
        raise ValueError("interface transport requires at least one layer")

    total_height = sum(float(layer.get("thickness", 0)) for layer in layers)
    if total_height <= 0:
        raise ValueError("interface transport total layer thickness must be positive")

    x0, y0 = origin

    def map_relative(point: tuple[float, float] | Sequence[float], name: str) -> tuple[float, float]:
        if len(point) != 2:
            raise ValueError(f"{name} must contain two relative coordinates")
        rel_x = float(point[0])
        rel_y = float(point[1])
        if not (0 <= rel_x <= 1 and 0 <= rel_y <= 1):
            raise ValueError(f"{name} coordinates must be between 0 and 1")
        return x0 + rel_x * width, y0 + rel_y * total_height

    artists = draw_cross_section(
        ax,
        origin,
        width,
        layers,
        edgecolor=edgecolor,
        linewidth=linewidth,
        fontsize=fontsize,
        textcolor="auto",
        show_thickness=show_thickness,
    )

    for arrow_spec in transport_arrows:
        start = map_relative(arrow_spec.get("start", (0.5, 0.1)), "transport arrow start")
        end = map_relative(arrow_spec.get("end", (0.5, 0.9)), "transport arrow end")
        color = str(arrow_spec.get("color", DEFAULT_PALETTE["teal"]))
        rad = float(arrow_spec.get("rad", 0.0))
        label = str(arrow_spec.get("label", ""))
        label_offset = arrow_spec.get("label_offset", (0.0, 0.0))
        if rad:
            arrow_artists = draw_curved_arrow(
                ax,
                start,
                end,
                label=label,
                rad=rad,
                color=color,
                linewidth=float(arrow_spec.get("linewidth", linewidth + 0.2)),
                mutation_scale=float(arrow_spec.get("mutation_scale", 10.0)),
                label_offset=(float(label_offset[0]), float(label_offset[1])),
                fontsize=float(arrow_spec.get("fontsize", fontsize - 0.2)),
            )
            artists.extend(arrow_artists)
        else:
            arrow = draw_arrow(
                ax,
                start,
                end,
                color=color,
                linewidth=float(arrow_spec.get("linewidth", linewidth + 0.2)),
                mutation_scale=float(arrow_spec.get("mutation_scale", 10.0)),
                zorder=int(arrow_spec.get("zorder", 7)),
            )
            artists.append(arrow)
            if label:
                midpoint = (
                    (start[0] + end[0]) / 2 + float(label_offset[0]),
                    (start[1] + end[1]) / 2 + float(label_offset[1]),
                )
                label_artist = ax.text(
                    midpoint[0],
                    midpoint[1],
                    label,
                    ha="center",
                    va="center",
                    fontsize=float(arrow_spec.get("fontsize", fontsize - 0.2)),
                    color=color,
                    bbox={"boxstyle": "round,pad=0.1", "facecolor": "#ffffff", "edgecolor": "none"},
                    zorder=8,
                )
                artists.append(label_artist)

    for particle_spec in particles:
        center = map_relative(particle_spec.get("position", (0.5, 0.5)), "particle position")
        particle_color = str(particle_spec.get("color", DEFAULT_PALETTE["orange"]))
        particle = Circle(
            center,
            radius=float(particle_spec.get("radius", 0.055)),
            facecolor=particle_color,
            edgecolor=str(particle_spec.get("edgecolor", "#ffffff")),
            linewidth=float(particle_spec.get("linewidth", 0.6)),
            zorder=int(particle_spec.get("zorder", 9)),
        )
        ax.add_patch(particle)
        artists.append(particle)

        label = str(particle_spec.get("label", ""))
        if label:
            label_artist = ax.text(
                center[0],
                center[1],
                label,
                ha="center",
                va="center",
                fontsize=float(particle_spec.get("fontsize", fontsize - 1.0)),
                color=_resolve_text_color(str(particle_spec.get("textcolor", DEFAULT_PALETTE["dark"])), particle_color),
                zorder=10,
            )
            artists.append(label_artist)

    for label_spec in interface_labels:
        y_fraction = float(label_spec.get("y", 0.5))
        if not 0 <= y_fraction <= 1:
            raise ValueError("interface label y coordinate must be between 0 and 1")
        y = y0 + y_fraction * total_height
        color = str(label_spec.get("color", "#B8C2CC"))
        (line,) = ax.plot(
            [x0, x0 + width],
            [y, y],
            color=color,
            linewidth=float(label_spec.get("linewidth", 0.6)),
            linestyle=str(label_spec.get("linestyle", "--")),
            zorder=6,
        )
        artists.append(line)

        side = str(label_spec.get("side", "right"))
        if side not in {"left", "right"}:
            raise ValueError("interface label side must be 'left' or 'right'")
        label_x = x0 + width + 0.12 if side == "right" else x0 - 0.12
        label_artist = ax.text(
            label_x,
            y,
            str(label_spec.get("label", "")),
            ha="left" if side == "right" else "right",
            va="center",
            fontsize=float(label_spec.get("fontsize", fontsize - 0.2)),
            color=str(label_spec.get("textcolor", "#5f6368")),
            zorder=8,
        )
        artists.append(label_artist)

    return artists


def draw_charge_carriers(
    ax: Axes,
    carriers: Sequence[dict[str, object] | tuple[object, ...]],
    *,
    radius: float = 0.085,
    electron_color: str = DEFAULT_PALETTE["blue"],
    hole_color: str = DEFAULT_PALETTE["red"],
    ion_color: str = DEFAULT_PALETTE["teal"],
    default_color: str = DEFAULT_PALETTE["orange"],
    edgecolor: str = "#ffffff",
    textcolor: str = "auto",
    linewidth: float = 0.7,
    fontsize: float = 6.0,
    zorder: int = 6,
) -> list[object]:
    """Draw electron, hole, or ion markers with consistent charge labels."""

    if not carriers:
        raise ValueError("charge carriers require at least one carrier")
    if radius <= 0:
        raise ValueError("charge carrier radius must be positive")
    if linewidth < 0:
        raise ValueError("charge carrier linewidth cannot be negative")

    def default_style(kind: str, label: str) -> tuple[str, str]:
        key = kind.lower() or label.lower()
        if key in {"electron", "e", "e-", "electron-"} or label.lower().startswith("e"):
            return "e-", electron_color
        if key in {"hole", "h", "h+", "hole+"} or label.lower().startswith("h"):
            return "h+", hole_color
        if key in {"ion", "cation", "anion"}:
            return label or "ion", ion_color
        return label or kind or "", default_color

    artists: list[object] = []
    for carrier in carriers:
        if isinstance(carrier, dict):
            if "position" in carrier:
                x_pos, y_pos = carrier["position"]  # type: ignore[misc]
            else:
                x_pos = carrier.get("x", 0.0)
                y_pos = carrier.get("y", 0.0)
            kind = str(carrier.get("kind", ""))
            label = str(carrier.get("label", ""))
            carrier_radius = float(carrier.get("radius", carrier.get("r", radius)))
            resolved_label, resolved_color = default_style(kind, label)
            facecolor = str(carrier.get("color", carrier.get("facecolor", resolved_color)))
            marker_edgecolor = str(carrier.get("edgecolor", edgecolor))
            marker_textcolor = str(carrier.get("textcolor", textcolor))
        else:
            if len(carrier) not in {3, 4}:
                raise ValueError("charge carrier tuples must be (x, y, label) or (x, y, label, r)")
            x_pos = carrier[0]
            y_pos = carrier[1]
            label = str(carrier[2])
            kind = ""
            carrier_radius = float(carrier[3]) if len(carrier) == 4 else radius
            resolved_label, facecolor = default_style(kind, label)
            marker_edgecolor = edgecolor
            marker_textcolor = textcolor

        if carrier_radius <= 0:
            raise ValueError("charge carrier radius values must be positive")
        center = (float(x_pos), float(y_pos))
        marker = Circle(
            center,
            radius=carrier_radius,
            facecolor=facecolor,
            edgecolor=marker_edgecolor,
            linewidth=linewidth,
            zorder=zorder,
        )
        ax.add_patch(marker)
        artists.append(marker)
        text = ax.text(
            center[0],
            center[1],
            resolved_label,
            ha="center",
            va="center",
            fontsize=fontsize,
            color=_resolve_text_color(marker_textcolor, facecolor),
            zorder=zorder + 1,
        )
        artists.append(text)

    return artists


def draw_legend_key(
    ax: Axes,
    xy: tuple[float, float],
    entries: Sequence[dict],
    *,
    title: str = "",
    width: float = 1.65,
    row_height: float = 0.28,
    swatch_size: tuple[float, float] = (0.26, 0.13),
    padding: float = 0.12,
    facecolor: str = "#ffffff",
    edgecolor: str = "#D9DEE5",
    textcolor: str = DEFAULT_PALETTE["dark"],
    fontsize: float = 6.8,
    title_fontsize: float = 7.1,
    frame: bool = True,
) -> list[object]:
    """Draw a compact editable legend/key for schematic figure elements.

    The `xy` coordinate is the lower-left corner of the key. Each entry may use
    `kind="patch"`, `kind="line"`, or `kind="marker"`.
    """

    title_height = 0.28 if title else 0.0
    height = padding * 2 + title_height + len(entries) * row_height
    artists: list[object] = []

    if frame:
        frame_patch = FancyBboxPatch(
            xy,
            width,
            height,
            boxstyle="round,pad=0.02,rounding_size=0.05",
            facecolor=facecolor,
            edgecolor=edgecolor,
            linewidth=0.8,
            zorder=6,
        )
        ax.add_patch(frame_patch)
        artists.append(frame_patch)

    x0, y0 = xy
    swatch_width, swatch_height = swatch_size
    cursor_y = y0 + height - padding

    if title:
        title_artist = ax.text(
            x0 + padding,
            cursor_y,
            title,
            ha="left",
            va="top",
            fontsize=title_fontsize,
            fontweight="bold",
            color=textcolor,
            zorder=8,
        )
        artists.append(title_artist)
        cursor_y -= title_height

    for entry in entries:
        kind = entry.get("kind", "patch")
        label = entry.get("label", "")
        color = entry.get("color", DEFAULT_PALETTE["blue"])
        edge = entry.get("edgecolor", color)
        line_width = entry.get("linewidth", 1.2)
        marker = entry.get("marker", "o")
        marker_size = entry.get("markersize", 18)
        center_y = cursor_y - row_height / 2
        swatch_x = x0 + padding

        if kind == "patch":
            patch = Rectangle(
                (swatch_x, center_y - swatch_height / 2),
                swatch_width,
                swatch_height,
                facecolor=color,
                edgecolor=edge,
                linewidth=0.7,
                zorder=8,
            )
            ax.add_patch(patch)
            artists.append(patch)
        elif kind == "line":
            (line,) = ax.plot(
                [swatch_x, swatch_x + swatch_width],
                [center_y, center_y],
                color=color,
                linewidth=line_width,
                marker=marker if entry.get("marker") else None,
                markersize=entry.get("markersize", 4),
                solid_capstyle="round",
                zorder=8,
            )
            artists.append(line)
        elif kind == "marker":
            marker_artist = ax.scatter(
                [swatch_x + swatch_width / 2],
                [center_y],
                s=marker_size,
                marker=marker,
                color=color,
                edgecolor=edge,
                linewidth=0.6,
                zorder=8,
            )
            artists.append(marker_artist)
        else:
            raise ValueError("legend entry kind must be 'patch', 'line', or 'marker'")

        label_artist = ax.text(
            swatch_x + swatch_width + 0.11,
            center_y,
            label,
            ha="left",
            va="center",
            fontsize=fontsize,
            color=textcolor,
            zorder=8,
        )
        artists.append(label_artist)
        cursor_y -= row_height

    return artists


def draw_color_swatches(
    ax: Axes,
    xy: tuple[float, float],
    colors: Sequence[str],
    *,
    labels: Sequence[str] | None = None,
    title: str = "",
    swatch_size: tuple[float, float] = (0.34, 0.22),
    gap: float = 0.08,
    orientation: str = "horizontal",
    edgecolor: str = "#ffffff",
    linewidth: float = 0.55,
    fontsize: float = 6.2,
    title_fontsize: float = 6.8,
    textcolor: str = DEFAULT_PALETTE["dark"],
    label_offset: float = 0.08,
) -> list[object]:
    """Draw editable color swatches for extracted or curated palettes.

    This is useful when a reference brief extracts dominant colors and the
    redraw needs a small visual palette key before choosing final figure
    colors.
    """

    if not colors:
        raise ValueError("color swatches require at least one color")
    width, height = swatch_size
    if width <= 0 or height <= 0:
        raise ValueError("swatch_size values must be positive")
    if gap < 0:
        raise ValueError("gap must be non-negative")
    if orientation not in {"horizontal", "vertical"}:
        raise ValueError("orientation must be 'horizontal' or 'vertical'")
    if labels is not None and len(labels) != len(colors):
        raise ValueError("swatch labels must match the number of colors")

    x0, y0 = xy
    artists: list[object] = []
    if title:
        title_artist = ax.text(
            x0,
            y0 + height + label_offset * 2.1,
            title,
            ha="left",
            va="bottom",
            fontsize=title_fontsize,
            fontweight="bold",
            color=textcolor,
            zorder=8,
        )
        artists.append(title_artist)

    for index, color in enumerate(colors):
        if orientation == "horizontal":
            x = x0 + index * (width + gap)
            y = y0
            label_x = x + width / 2
            label_y = y - label_offset
            label_ha = "center"
            label_va = "top"
        else:
            x = x0
            y = y0 - index * (height + gap)
            label_x = x + width + label_offset
            label_y = y + height / 2
            label_ha = "left"
            label_va = "center"
        patch = Rectangle(
            (x, y),
            width,
            height,
            facecolor=color,
            edgecolor=edgecolor,
            linewidth=linewidth,
            zorder=7,
        )
        ax.add_patch(patch)
        artists.append(patch)
        if labels is not None:
            label_artist = ax.text(
                label_x,
                label_y,
                labels[index],
                ha=label_ha,
                va=label_va,
                fontsize=fontsize,
                color=textcolor,
                zorder=8,
            )
            artists.append(label_artist)

    return artists


def draw_numbered_markers(
    ax: Axes,
    positions: Sequence[tuple[float, float]],
    labels: Sequence[str] | None = None,
    *,
    radius: float = 0.13,
    facecolor: str = DEFAULT_PALETTE["blue"],
    edgecolor: str = "#ffffff",
    textcolor: str = "#ffffff",
    linewidth: float = 0.8,
    fontsize: float = 6.4,
    fontweight: str = "bold",
    zorder: int = 8,
) -> list[object]:
    """Draw compact numbered or lettered circular markers.

    Use these for step labels, highlighted sites, inset references, or any
    reference figure that uses small badges to connect objects with caption
    descriptions.
    """

    if not positions:
        raise ValueError("numbered markers require at least one position")
    if radius <= 0:
        raise ValueError("numbered marker radius must be positive")
    marker_labels = [str(index + 1) for index in range(len(positions))] if labels is None else list(labels)
    if len(marker_labels) != len(positions):
        raise ValueError("numbered marker labels must match the number of positions")

    artists: list[object] = []
    for (x, y), label in zip(positions, marker_labels):
        marker = Circle(
            (x, y),
            radius=radius,
            facecolor=facecolor,
            edgecolor=edgecolor,
            linewidth=linewidth,
            zorder=zorder,
        )
        ax.add_patch(marker)
        text = ax.text(
            x,
            y,
            label,
            ha="center",
            va="center",
            fontsize=fontsize,
            fontweight=fontweight,
            color=textcolor,
            zorder=zorder + 1,
        )
        artists.extend([marker, text])
    return artists


def draw_network_diagram(
    ax: Axes,
    nodes: dict[str, tuple[float, float]],
    edges: Sequence[tuple[str, str]],
    *,
    node_labels: dict[str, str] | None = None,
    node_color: str = "#E8F1FB",
    node_edgecolor: str = DEFAULT_PALETTE["blue"],
    edge_color: str = DEFAULT_PALETTE["dark"],
    node_radius: float = 0.22,
    linewidth: float = 1.0,
    fontsize: float = 7.0,
    arrows: bool = False,
) -> None:
    """Draw a small manually positioned network diagram for schematics."""

    labels = node_labels or {}
    for source, target in edges:
        if source not in nodes or target not in nodes:
            raise KeyError(f"Unknown network edge endpoint: {source!r} -> {target!r}")
        start = nodes[source]
        end = nodes[target]
        if arrows:
            draw_arrow(ax, start, end, color=edge_color, linewidth=linewidth, mutation_scale=9)
        else:
            ax.plot(
                [start[0], end[0]],
                [start[1], end[1]],
                color=edge_color,
                linewidth=linewidth,
                solid_capstyle="round",
                zorder=1,
            )

    for node_id, position in nodes.items():
        ax.add_patch(
            Circle(
                position,
                radius=node_radius,
                facecolor=node_color,
                edgecolor=node_edgecolor,
                linewidth=linewidth,
                zorder=3,
            )
        )
        ax.text(
            position[0],
            position[1],
            labels.get(node_id, node_id),
            ha="center",
            va="center",
            fontsize=fontsize,
            color=DEFAULT_PALETTE["dark"],
            zorder=4,
        )


def _networkx_layout_positions(graph: Any, layout: str, seed: int | None) -> Mapping[Any, tuple[float, float]]:
    """Return raw networkx layout positions for a graph."""

    try:
        import networkx as nx
    except ImportError as exc:  # pragma: no cover - exercised only in minimal installs.
        raise ImportError("draw_networkx_graph requires networkx; install with `pip install networkx`") from exc

    if layout == "spring":
        return nx.spring_layout(graph, seed=seed)
    if layout == "kamada_kawai":
        return nx.kamada_kawai_layout(graph)
    if layout == "circular":
        return nx.circular_layout(graph)
    if layout == "shell":
        return nx.shell_layout(graph)
    if layout == "spectral":
        return nx.spectral_layout(graph)
    raise ValueError("layout must be one of: spring, kamada_kawai, circular, shell, spectral")


def _scale_layout_positions(
    positions: Mapping[Any, Sequence[float]],
    bounds: tuple[float, float, float, float],
    *,
    padding: float,
) -> dict[Any, tuple[float, float]]:
    """Scale arbitrary layout coordinates into a manuscript canvas box."""

    if not positions:
        raise ValueError("networkx graph must contain at least one node")
    x0, y0, width, height = bounds
    if width <= 0 or height <= 0:
        raise ValueError("networkx layout bounds width and height must be positive")
    if padding < 0:
        raise ValueError("networkx layout padding cannot be negative")
    if padding * 2 >= min(width, height):
        raise ValueError("networkx layout padding is too large for the bounds")

    nodes = tuple(positions)
    array = np.asarray([positions[node][:2] for node in nodes], dtype=float)
    min_xy = array.min(axis=0)
    max_xy = array.max(axis=0)
    span = max_xy - min_xy
    drawable_width = width - 2 * padding
    drawable_height = height - 2 * padding
    scaled: dict[Any, tuple[float, float]] = {}
    for node, xy in zip(nodes, array):
        if span[0] == 0:
            sx = x0 + width / 2
        else:
            sx = x0 + padding + ((xy[0] - min_xy[0]) / span[0]) * drawable_width
        if span[1] == 0:
            sy = y0 + height / 2
        else:
            sy = y0 + padding + ((xy[1] - min_xy[1]) / span[1]) * drawable_height
        scaled[node] = (float(sx), float(sy))
    return scaled


def _resolve_node_style(value: str | Mapping[Any, str], node: Any, default: str) -> str:
    """Resolve node color inputs that may be scalar or per-node mappings."""

    if isinstance(value, Mapping):
        return value.get(node, default)
    return value


def draw_networkx_graph(
    ax: Axes,
    graph: Any,
    *,
    bounds: tuple[float, float, float, float] = (0.8, 0.8, 3.4, 2.2),
    layout: str = "spring",
    positions: Mapping[Any, tuple[float, float]] | None = None,
    seed: int | None = 7,
    node_labels: Mapping[Any, str] | None = None,
    label_attr: str = "label",
    node_color: str | Mapping[Any, str] = "#E8F1FB",
    node_edgecolor: str | Mapping[Any, str] = DEFAULT_PALETTE["blue"],
    edge_color: str = DEFAULT_PALETTE["dark"],
    node_radius: float = 0.22,
    linewidth: float = 1.0,
    fontsize: float = 7.0,
    arrows: bool | None = None,
    padding: float = 0.18,
    zorder: int = 3,
) -> list[object]:
    """Draw a networkx graph using automatic or supplied layout positions.

    Use this when a workflow, citation map, reaction network, or mechanism
    graph already exists as a networkx object. For exact reference redraws,
    prefer `positions` or the lower-level `draw_network_diagram()`.
    """

    if node_radius <= 0:
        raise ValueError("networkx node_radius must be positive")
    if linewidth < 0:
        raise ValueError("networkx linewidth cannot be negative")

    raw_positions = positions if positions is not None else _networkx_layout_positions(graph, layout, seed)
    scaled_positions = _scale_layout_positions(raw_positions, bounds, padding=padding)
    graph_nodes = tuple(graph.nodes)
    if set(graph_nodes) != set(scaled_positions):
        missing = sorted(str(node) for node in set(graph_nodes).difference(scaled_positions))
        if missing:
            raise KeyError(f"Missing positions for networkx node(s): {', '.join(missing)}")

    label_map = dict(node_labels or {})
    is_directed = bool(getattr(graph, "is_directed", lambda: False)())
    draw_arrows = is_directed if arrows is None else arrows
    artists: list[object] = []

    for source, target in graph.edges:
        if source not in scaled_positions or target not in scaled_positions:
            raise KeyError(f"Unknown networkx edge endpoint: {source!r} -> {target!r}")
        start = scaled_positions[source]
        end = scaled_positions[target]
        if draw_arrows:
            arrow_artists = draw_arrow(
                ax,
                start,
                end,
                color=edge_color,
                linewidth=linewidth,
                mutation_scale=9,
                zorder=zorder - 1,
            )
            artists.append(arrow_artists)
        else:
            (line,) = ax.plot(
                [start[0], end[0]],
                [start[1], end[1]],
                color=edge_color,
                linewidth=linewidth,
                solid_capstyle="round",
                zorder=zorder - 1,
            )
            artists.append(line)

    for node in graph_nodes:
        position = scaled_positions[node]
        face = _resolve_node_style(node_color, node, "#E8F1FB")
        edge = _resolve_node_style(node_edgecolor, node, DEFAULT_PALETTE["blue"])
        node_patch = Circle(
            position,
            radius=node_radius,
            facecolor=face,
            edgecolor=edge,
            linewidth=linewidth,
            zorder=zorder,
        )
        ax.add_patch(node_patch)
        artists.append(node_patch)

        if node in label_map:
            label = label_map[node]
        else:
            label = graph.nodes[node].get(label_attr, str(node)) if hasattr(graph, "nodes") else str(node)
        text = ax.text(
            position[0],
            position[1],
            str(label),
            ha="center",
            va="center",
            fontsize=fontsize,
            color=DEFAULT_PALETTE["dark"],
            zorder=zorder + 1,
        )
        artists.append(text)

    return artists


def _trim_segment_to_box(
    start: tuple[float, float],
    end: tuple[float, float],
    box_size: tuple[float, float],
    padding: float,
) -> tuple[tuple[float, float], tuple[float, float]]:
    """Return a line segment shortened so it starts and ends outside boxes."""

    start_array = np.asarray(start, dtype=float)
    end_array = np.asarray(end, dtype=float)
    vector = end_array - start_array
    distance = float(np.hypot(vector[0], vector[1]))
    if distance == 0:
        raise ValueError("cycle arrows require distinct node positions")

    direction = vector / distance
    half_width = box_size[0] / 2 + padding
    half_height = box_size[1] / 2 + padding

    def boundary_distance(dx: float, dy: float) -> float:
        candidates: list[float] = []
        if abs(dx) > 1e-12:
            candidates.append(half_width / abs(dx))
        if abs(dy) > 1e-12:
            candidates.append(half_height / abs(dy))
        return min(candidates) if candidates else 0.0

    start_offset = boundary_distance(float(direction[0]), float(direction[1]))
    end_offset = boundary_distance(float(direction[0]), float(direction[1]))
    if start_offset + end_offset >= distance:
        start_offset = end_offset = max(distance * 0.22, 0.0)

    trimmed_start = start_array + direction * start_offset
    trimmed_end = end_array - direction * end_offset
    return (float(trimmed_start[0]), float(trimmed_start[1])), (float(trimmed_end[0]), float(trimmed_end[1]))


def draw_mechanism_cycle(
    ax: Axes,
    states: Sequence[dict | str],
    *,
    center: tuple[float, float] = (5.0, 3.0),
    radius: tuple[float, float] = (2.1, 1.35),
    node_size: tuple[float, float] = (1.18, 0.5),
    start_angle: float = 90.0,
    clockwise: bool = True,
    arrow_rad: float = 0.16,
    node_facecolor: str = "#F8FBFD",
    node_edgecolor: str = DEFAULT_PALETTE["blue"],
    arrow_color: str = DEFAULT_PALETTE["dark"],
    textcolor: str = DEFAULT_PALETTE["dark"],
    linewidth: float = 1.1,
    fontsize: float = 7.2,
    step_fontsize: float = 6.0,
    center_label: str = "",
    center_label_color: str = "#5f6368",
    show_step_labels: bool = True,
) -> list[object]:
    """Draw a reusable circular mechanism, pathway, or catalytic cycle diagram.

    Each state may be a plain string or a dictionary with keys such as
    ``label``, ``sublabel``, ``facecolor``, ``edgecolor``, ``textcolor``,
    ``arrow_label``, ``arrow_color``, ``position``, and ``angle``.
    """

    if len(states) < 2:
        raise ValueError("mechanism cycle requires at least two states")
    if radius[0] <= 0 or radius[1] <= 0:
        raise ValueError("mechanism cycle radius values must be positive")
    if node_size[0] <= 0 or node_size[1] <= 0:
        raise ValueError("mechanism cycle node size values must be positive")

    direction = -1 if clockwise else 1
    node_centers: list[tuple[float, float]] = []
    normalized_states: list[dict] = []
    for index, state in enumerate(states):
        item = {"label": str(state)} if isinstance(state, str) else dict(state)
        label = str(item.get("label", ""))
        sublabel = str(item.get("sublabel", ""))
        if sublabel:
            label = f"{label}\n{sublabel}" if label else sublabel
        item["resolved_label"] = label
        angle = float(item.get("angle", start_angle + direction * 360.0 * index / len(states)))
        if "position" in item:
            x, y = item["position"]
            position = (float(x), float(y))
        else:
            radians = np.deg2rad(angle)
            position = (center[0] + radius[0] * np.cos(radians), center[1] + radius[1] * np.sin(radians))
        node_centers.append(position)
        normalized_states.append(item)

    artists: list[object] = []
    arrow_direction = -1 if clockwise else 1
    for index, state in enumerate(normalized_states):
        next_index = (index + 1) % len(normalized_states)
        start, end = _trim_segment_to_box(node_centers[index], node_centers[next_index], node_size, padding=0.04)
        arrow = FancyArrowPatch(
            start,
            end,
            arrowstyle="-|>",
            mutation_scale=10.5,
            linewidth=float(state.get("arrow_linewidth", linewidth)),
            color=state.get("arrow_color", arrow_color),
            connectionstyle=f"arc3,rad={arrow_direction * arrow_rad}",
            shrinkA=0,
            shrinkB=0,
            zorder=4,
        )
        ax.add_patch(arrow)
        artists.append(arrow)

        arrow_label = str(state.get("arrow_label", ""))
        if show_step_labels and arrow_label:
            midpoint = ((start[0] + end[0]) / 2, (start[1] + end[1]) / 2)
            label_artist = ax.text(
                midpoint[0],
                midpoint[1],
                arrow_label,
                ha="center",
                va="center",
                fontsize=step_fontsize,
                color=state.get("arrow_color", arrow_color),
                bbox={
                    "boxstyle": "round,pad=0.12",
                    "facecolor": "#ffffff",
                    "edgecolor": "none",
                    "alpha": 1.0,
                },
                zorder=7,
            )
            artists.append(label_artist)

    node_width, node_height = node_size
    for position, state in zip(node_centers, normalized_states):
        x = position[0] - node_width / 2
        y = position[1] - node_height / 2
        patch = draw_box(
            ax,
            (x, y),
            node_width,
            node_height,
            state.get("resolved_label", ""),
            facecolor=state.get("facecolor", node_facecolor),
            edgecolor=state.get("edgecolor", node_edgecolor),
            textcolor=state.get("textcolor", textcolor),
            radius=float(state.get("radius", 0.08)),
            linewidth=float(state.get("linewidth", linewidth)),
            fontsize=float(state.get("fontsize", fontsize)),
            alpha=float(state.get("alpha", 1.0)),
            zorder=6,
        )
        artists.append(patch)

    if center_label:
        center_artist = ax.text(
            center[0],
            center[1],
            center_label,
            ha="center",
            va="center",
            fontsize=fontsize,
            color=center_label_color,
            linespacing=1.15,
            zorder=8,
        )
        artists.append(center_artist)

    return artists


def draw_process_diagram(
    ax: Axes,
    steps: Sequence[dict],
    *,
    y: float = 3.0,
    box_size: tuple[float, float] = (1.55, 0.75),
    gap: float = 0.62,
) -> None:
    """Draw a horizontal process diagram from a sequence of step dictionaries."""

    width, height = box_size
    total_width = len(steps) * width + (len(steps) - 1) * gap
    start_x = (10.0 - total_width) / 2
    previous_right: tuple[float, float] | None = None

    for index, step in enumerate(steps):
        x = start_x + index * (width + gap)
        center_y = y
        draw_box(
            ax,
            (x, center_y - height / 2),
            width,
            height,
            step.get("label", ""),
            facecolor=step.get("facecolor", "#ffffff"),
            edgecolor=step.get("edgecolor", DEFAULT_PALETTE["dark"]),
            textcolor=step.get("textcolor", DEFAULT_PALETTE["dark"]),
            fontsize=step.get("fontsize", 7.5),
        )
        if previous_right is not None:
            draw_arrow(
                ax,
                previous_right,
                (x - 0.05, center_y),
                color=step.get("arrowcolor", DEFAULT_PALETTE["dark"]),
            )
        previous_right = (x + width + 0.05, center_y)


def draw_reaction_scheme(
    ax: Axes,
    species: Sequence[dict | str],
    *,
    origin: tuple[float, float] = (1.0, 3.0),
    species_size: tuple[float, float] = (1.2, 0.55),
    gap: float = 0.55,
    arrow_labels: Sequence[str | dict] = (),
    species_facecolor: str = "#F8FBFD",
    species_edgecolor: str = DEFAULT_PALETTE["blue"],
    arrow_color: str = DEFAULT_PALETTE["dark"],
    textcolor: str = DEFAULT_PALETTE["dark"],
    linewidth: float = 1.0,
    fontsize: float = 7.0,
    condition_offset: float = 0.22,
    step_offset: float = 0.2,
) -> list[object]:
    """Draw a linear reaction or transformation scheme with editable labels.

    Species may be plain strings or dictionaries with keys such as ``label``,
    ``sublabel``, ``facecolor``, ``edgecolor``, and ``textcolor``. Arrow labels
    may be strings or dictionaries with ``condition`` and ``step`` entries.
    """

    if len(species) < 2:
        raise ValueError("reaction scheme requires at least two species")
    if species_size[0] <= 0 or species_size[1] <= 0:
        raise ValueError("reaction scheme species_size values must be positive")
    if gap <= 0:
        raise ValueError("reaction scheme gap must be positive")
    if arrow_labels and len(arrow_labels) != len(species) - 1:
        raise ValueError("reaction scheme arrow_labels must match transitions")

    width, height = species_size
    x0, center_y = origin
    artists: list[object] = []

    normalized_species: list[dict] = []
    for item in species:
        spec = {"label": str(item)} if isinstance(item, str) else dict(item)
        label = str(spec.get("label", ""))
        sublabel = str(spec.get("sublabel", ""))
        spec["resolved_label"] = f"{label}\n{sublabel}" if sublabel and label else (sublabel or label)
        normalized_species.append(spec)

    normalized_arrows: list[dict] = []
    for item in arrow_labels or [{} for _ in range(len(species) - 1)]:
        if isinstance(item, str):
            normalized_arrows.append({"condition": item})
        else:
            normalized_arrows.append(dict(item))

    for index, spec in enumerate(normalized_species):
        x = x0 + index * (width + gap)
        patch = draw_box(
            ax,
            (x, center_y - height / 2),
            width,
            height,
            spec.get("resolved_label", ""),
            facecolor=spec.get("facecolor", species_facecolor),
            edgecolor=spec.get("edgecolor", species_edgecolor),
            textcolor=spec.get("textcolor", textcolor),
            radius=float(spec.get("radius", 0.07)),
            linewidth=float(spec.get("linewidth", linewidth)),
            fontsize=float(spec.get("fontsize", fontsize)),
            alpha=float(spec.get("alpha", 1.0)),
            zorder=6,
        )
        artists.append(patch)

    for index, arrow_spec in enumerate(normalized_arrows):
        start = (x0 + (index + 1) * width + index * gap + 0.04, center_y)
        end = (x0 + (index + 1) * (width + gap) - 0.04, center_y)
        color = str(arrow_spec.get("color", arrow_color))
        arrow = draw_arrow(
            ax,
            start,
            end,
            color=color,
            linewidth=float(arrow_spec.get("linewidth", linewidth)),
            mutation_scale=float(arrow_spec.get("mutation_scale", 10.0)),
            zorder=5,
        )
        artists.append(arrow)

        condition = str(arrow_spec.get("condition", ""))
        if condition:
            condition_text = ax.text(
                (start[0] + end[0]) / 2,
                center_y + condition_offset,
                condition,
                ha="center",
                va="bottom",
                fontsize=float(arrow_spec.get("condition_fontsize", fontsize - 0.5)),
                color=color,
                zorder=8,
            )
            artists.append(condition_text)

        step = str(arrow_spec.get("step", ""))
        if step:
            step_text = ax.text(
                (start[0] + end[0]) / 2,
                center_y - step_offset,
                step,
                ha="center",
                va="top",
                fontsize=float(arrow_spec.get("step_fontsize", fontsize - 1.0)),
                color=str(arrow_spec.get("step_color", "#5f6368")),
                zorder=8,
            )
            artists.append(step_text)

    return artists


def add_panel_label(ax: Axes, label: str, x: float, y: float) -> None:
    """Add bold journal-style panel labels such as a, b, or c."""

    ax.text(x, y, label, ha="left", va="top", fontsize=10, fontweight="bold")


def _text_display_label(text: Text, *, max_length: int = 80) -> str:
    label = " ".join(str(text.get_text()).split())
    if len(label) > max_length:
        return f"{label[: max_length - 1]}..."
    return label


def _padded_bbox(bbox: Bbox, padding_px: float) -> Bbox:
    if padding_px <= 0:
        return bbox
    return Bbox.from_extents(
        bbox.x0 - padding_px,
        bbox.y0 - padding_px,
        bbox.x1 + padding_px,
        bbox.y1 + padding_px,
    )


def _bbox_overlap_area(first: Bbox, second: Bbox) -> float:
    x0 = max(first.x0, second.x0)
    y0 = max(first.y0, second.y0)
    x1 = min(first.x1, second.x1)
    y1 = min(first.y1, second.y1)
    if x1 <= x0 or y1 <= y0:
        return 0.0
    return float((x1 - x0) * (y1 - y0))


def _bbox_is_inside(outer: Bbox, inner: Bbox, *, tolerance_px: float = 1.0) -> bool:
    return (
        inner.x0 >= outer.x0 - tolerance_px
        and inner.y0 >= outer.y0 - tolerance_px
        and inner.x1 <= outer.x1 + tolerance_px
        and inner.y1 <= outer.y1 + tolerance_px
    )


def inspect_text_layout(
    fig: plt.Figure,
    *,
    min_gap_px: float = 0.0,
    ignore_texts: Sequence[str] = (),
) -> TextLayoutCheck:
    """Inspect visible text labels for rendered overlap or clipping.

    The check runs on the actual Matplotlib renderer, so it reflects final
    font size, figure DPI, rotation, and multiline labels. Use it before
    manuscript delivery when a reference redraw has many labels, legends, or
    annotations.
    """

    if min_gap_px < 0:
        raise ValueError("min_gap_px must be non-negative")

    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    ignored = set(ignore_texts)
    text_boxes: list[tuple[str, Bbox]] = []
    clipped_texts: list[str] = []
    figure_bbox = fig.bbox

    for text in fig.findobj(match=Text):
        if not text.get_visible():
            continue
        label = _text_display_label(text)
        if not label or label in ignored:
            continue
        try:
            bbox = Text.get_window_extent(text, renderer=renderer)
        except (RuntimeError, ValueError):
            continue
        if bbox.width <= 0 or bbox.height <= 0:
            continue
        if not _bbox_is_inside(figure_bbox, bbox):
            clipped_texts.append(label)
        text_boxes.append((label, _padded_bbox(bbox, min_gap_px)))

    overlaps: list[TextOverlap] = []
    for index, (first_label, first_bbox) in enumerate(text_boxes):
        for second_label, second_bbox in text_boxes[index + 1 :]:
            area = _bbox_overlap_area(first_bbox, second_bbox)
            if area > 0:
                overlaps.append(TextOverlap(first_label, second_label, round(area, 2)))

    return TextLayoutCheck(
        text_count=len(text_boxes),
        overlap_count=len(overlaps),
        clipped_text_count=len(clipped_texts),
        overlaps=tuple(overlaps),
        clipped_texts=tuple(clipped_texts),
    )


def save_figure(
    fig: plt.Figure,
    output_stem: str | Path = "figure_output",
    *,
    formats: Sequence[str] = ("pdf", "svg", "png", "eps"),
    dpi: int = 600,
) -> list[Path]:
    """Save a figure to vector and high-resolution raster formats."""

    output_paths = figure_export_paths(output_stem, formats)
    Path(output_stem).parent.mkdir(parents=True, exist_ok=True)
    saved_paths: list[Path] = []
    for path in output_paths:
        fig.savefig(path, dpi=dpi)
        saved_paths.append(path)
    return saved_paths


def save_figure_from_spec(fig: plt.Figure, spec: FigureSpec) -> list[Path]:
    """Save a figure using export settings stored in a FigureSpec."""

    return save_figure(fig, spec.output_stem, formats=spec.formats, dpi=spec.dpi)


def verify_exported_files(
    output_stem: str | Path,
    *,
    formats: Sequence[str] = ("pdf", "svg", "png"),
    min_size_bytes: int = 1024,
) -> list[ExportCheck]:
    """Verify that exported figure files exist and are not suspiciously small."""

    checks: list[ExportCheck] = []
    for path in figure_export_paths(output_stem, formats):
        exists = path.exists()
        size = path.stat().st_size if exists else 0
        ok = exists and size >= min_size_bytes
        if not exists:
            message = "missing"
        elif size < min_size_bytes:
            message = f"too small ({size} bytes)"
        else:
            message = "ok"
        checks.append(ExportCheck(path=path, exists=exists, size_bytes=size, ok=ok, message=message))
    return checks


def assert_exported_files(
    output_stem: str | Path,
    *,
    formats: Sequence[str] = ("pdf", "svg", "png"),
    min_size_bytes: int = 1024,
) -> list[ExportCheck]:
    """Raise AssertionError if any expected export is missing or too small."""

    checks = verify_exported_files(output_stem, formats=formats, min_size_bytes=min_size_bytes)
    failures = [check for check in checks if not check.ok]
    if failures:
        details = ", ".join(f"{check.path}: {check.message}" for check in failures)
        raise AssertionError(f"Figure export verification failed: {details}")
    return checks
