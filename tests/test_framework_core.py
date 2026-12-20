from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pytest
from matplotlib.patches import Arc, Circle, Ellipse, PathPatch

from sci_plot_framework import (
    FIGURE_PRESETS,
    EXPORT_PROFILES,
    FigureSpec,
    FigureStyle,
    PanelLayoutSpec,
    PanelRegion,
    add_reference_image,
    add_trace_grid,
    annotate_significance,
    annotate_spectrum_peaks,
    assert_exported_files,
    build_panel_layout,
    choose_text_color,
    create_figure_from_spec,
    create_panel_axes,
    create_plot_figure_from_spec,
    describe_figure_spec,
    contrast_passes,
    contrast_ratio,
    curate_palette,
    draw_arrow,
    draw_axis_break,
    draw_box,
    draw_charge_carriers,
    draw_colorbar,
    draw_color_swatches,
    draw_core_shell_particle,
    draw_cross_section,
    draw_crystal_unit_cell,
    draw_curly_brace,
    draw_curved_arrow,
    draw_dimension_arrow,
    draw_energy_levels,
    draw_energy_profile,
    draw_flow_channel,
    draw_freeform_path,
    draw_gradient_region,
    draw_group_bracket,
    draw_highlight_marker,
    draw_image_panel,
    draw_inset_connector,
    draw_interface_transport,
    draw_liquid_droplet,
    draw_legend_key,
    draw_material_flake,
    draw_mechanism_cycle,
    draw_network_diagram,
    draw_networkx_graph,
    draw_numbered_markers,
    draw_panel_grid,
    draw_panel_layout,
    draw_particle_cluster,
    draw_particle_lattice,
    draw_phase_regions,
    draw_porous_layer,
    draw_process_diagram,
    draw_reference_rect_guides,
    draw_region_label,
    draw_reaction_scheme,
    draw_reaction_vessel,
    draw_rough_surface,
    draw_sample_series,
    figure_export_paths,
    get_figure_preset,
    get_export_profile,
    get_panel_region,
    get_palette_color,
    hex_to_rgb,
    inspect_text_layout,
    list_export_profiles,
    list_figure_presets,
    make_figure_spec,
    normalize_export_formats,
    panel_region_to_figure_bounds,
    plot_bar_series,
    plot_box_series,
    plot_confidence_band,
    plot_errorbar_series,
    plot_grouped_bar_series,
    plot_heatmap_matrix,
    plot_histogram_series,
    plot_line_series,
    plot_radar_series,
    plot_scatter_series,
    plot_stacked_bar_series,
    plot_violin_series,
    save_figure,
    set_publication_style,
    style_data_axes,
    draw_span_annotations,
    draw_text_label,
    draw_timeline,
    draw_vector_field,
    draw_wavy_arrow,
    draw_zoom_inset,
    relative_luminance,
    verify_exported_files,
)


def test_create_figure_from_spec_sets_canvas_limits():
    spec = FigureSpec(title="test", width=3.0, height=2.0, xlim=(1, 5), ylim=(-2, 2))
    fig, ax = create_figure_from_spec(spec)

    assert tuple(ax.get_xlim()) == (1.0, 5.0)
    assert tuple(ax.get_ylim()) == (-2.0, 2.0)
    assert not ax.axison
    plt.close(fig)


def test_reference_image_and_trace_grid_helpers(tmp_path: Path):
    image_path = tmp_path / "reference.png"
    plt.imsave(image_path, np.ones((8, 12, 3)))
    fig, ax = create_figure_from_spec(FigureSpec(title="trace", xlim=(0, 4), ylim=(0, 3)))

    image_artist = add_reference_image(ax, image_path, alpha=0.2)
    add_trace_grid(ax, x_step=1, y_step=1, label=True)

    assert image_artist in ax.images
    assert image_artist.get_alpha() == 0.2
    assert len(ax.lines) == 9
    assert len(ax.texts) == 9
    plt.close(fig)


def test_image_panel_draws_raster_frame_title_and_scale_bar():
    fig, ax = create_figure_from_spec(FigureSpec(title="image panel"))
    image = np.linspace(0, 1, 100).reshape(10, 10)

    artists = draw_image_panel(ax, image, (1, 1), 2, 1.2, title="SEM", cmap="gray", scale_bar=(0.6, "100 nm"))

    assert len(artists) == 5
    assert len(ax.images) == 1
    assert len(ax.patches) == 1
    assert len(ax.lines) == 1
    assert [text.get_text() for text in ax.texts] == ["SEM", "100 nm"]
    plt.close(fig)


def test_image_panel_rejects_invalid_scale_bar():
    fig, ax = create_figure_from_spec(FigureSpec(title="image panel"))
    image = np.ones((5, 5))

    with pytest.raises(ValueError):
        draw_image_panel(ax, image, (1, 1), 1, 1, scale_bar=(0, "bad"))
    with pytest.raises(ValueError):
        draw_image_panel(ax, image, (1, 1), 1, 1, scale_bar=(1.0, "too long"))
    plt.close(fig)


def test_colorbar_draws_gradient_frame_ticks_and_label():
    fig, ax = create_figure_from_spec(FigureSpec(title="colorbar"))

    artists = draw_colorbar(ax, (1, 1), 0.25, 1.5, label="I", tick_labels=("low", "high"))

    assert len(artists) == 7
    assert len(ax.images) == 1
    assert len(ax.patches) == 1
    assert len(ax.lines) == 2
    assert [text.get_text() for text in ax.texts] == ["low", "high", "I"]
    plt.close(fig)


def test_gradient_region_draws_clipped_field_border_and_label():
    fig, ax = create_figure_from_spec(FigureSpec(title="gradient"))

    artists = draw_gradient_region(
        ax,
        (1, 4, 1, 2.5),
        ("#E8F1FB", "#FCEBEA", "#DDF3F0"),
        direction="diagonal",
        clip_shape="rounded",
        edgecolor="#3B6FB6",
        label="field",
        textcolor="auto",
    )
    ellipse_artists = draw_gradient_region(
        ax,
        (5, 7, 1, 2.5),
        ("white", "navy"),
        direction="radial",
        clip_shape="ellipse",
        label="radial",
    )

    assert len(artists) == 3
    assert len(ellipse_artists) == 3
    assert len(ax.images) == 2
    assert artists[-1].get_text() == "field"
    assert isinstance(ellipse_artists[1], Ellipse)
    plt.close(fig)


def test_gradient_region_rejects_invalid_inputs():
    fig, ax = create_figure_from_spec(FigureSpec(title="gradient validation"))

    with pytest.raises(ValueError, match="direction"):
        draw_gradient_region(ax, (0, 1, 0, 1), ("#FFFFFF", "#000000"), direction="sideways")
    with pytest.raises(ValueError, match="clip_shape"):
        draw_gradient_region(ax, (0, 1, 0, 1), ("#FFFFFF", "#000000"), clip_shape="capsule")
    with pytest.raises(ValueError, match="at least two"):
        draw_gradient_region(ax, (0, 1, 0, 1), ("#FFFFFF",))
    with pytest.raises(ValueError, match="alpha"):
        draw_gradient_region(ax, (0, 1, 0, 1), ("#FFFFFF", "#000000"), alpha=1.2)
    with pytest.raises(ValueError, match="resolution"):
        draw_gradient_region(ax, (0, 1, 0, 1), ("#FFFFFF", "#000000"), resolution=1)
    with pytest.raises(ValueError, match="positive width and height"):
        draw_gradient_region(ax, (1, 1, 0, 1), ("#FFFFFF", "#000000"))
    plt.close(fig)


def test_colorbar_rejects_invalid_geometry_and_range():
    fig, ax = create_figure_from_spec(FigureSpec(title="colorbar"))

    with pytest.raises(ValueError):
        draw_colorbar(ax, (1, 1), 0, 1)
    with pytest.raises(ValueError):
        draw_colorbar(ax, (1, 1), 1, 1, vmin=1, vmax=1)
    with pytest.raises(ValueError):
        draw_colorbar(ax, (1, 1), 1, 1, orientation="diagonal")
    with pytest.raises(ValueError):
        draw_colorbar(ax, (1, 1), 1, 1, tick_count=1)
    plt.close(fig)


def test_inset_connector_draws_boxes_and_lines():
    fig, ax = create_figure_from_spec(FigureSpec(title="inset"))

    artists = draw_inset_connector(ax, (1, 1, 1, 0.5), (3, 2, 1.2, 0.8))

    assert len(artists) == 4
    assert len(ax.patches) == 2
    assert len(ax.lines) == 2
    plt.close(fig)


def test_inset_connector_rejects_invalid_geometry_and_corners():
    fig, ax = create_figure_from_spec(FigureSpec(title="inset"))

    with pytest.raises(ValueError):
        draw_inset_connector(ax, (1, 1, 0, 0.5), (3, 2, 1, 1))
    with pytest.raises(ValueError):
        draw_inset_connector(ax, (1, 1, 1, 0.5), (3, 2, 1, 1), source_corners=("bad",))
    with pytest.raises(ValueError):
        draw_inset_connector(
            ax,
            (1, 1, 1, 0.5),
            (3, 2, 1, 1),
            source_corners=("top_right", "bottom_right"),
            target_corners=("top_left",),
        )
    plt.close(fig)


def test_zoom_inset_draws_target_image_roi_and_connectors():
    fig, ax = create_figure_from_spec(FigureSpec(title="zoom inset"))
    image = np.linspace(0, 1, 64).reshape(8, 8)

    artists = draw_zoom_inset(
        ax,
        image,
        (0.8, 0.7, 0.9, 0.5),
        (3.0, 1.4, 1.5, 1.0),
        title="Magnified",
        cmap="gray",
        scale_bar=(0.45, "50 nm"),
    )

    assert len(artists) == 8
    assert len(ax.images) == 1
    assert len(ax.patches) == 2
    assert len(ax.lines) == 3
    assert [text.get_text() for text in ax.texts] == ["Magnified", "50 nm"]
    plt.close(fig)


def test_zoom_inset_rejects_invalid_rectangles():
    fig, ax = create_figure_from_spec(FigureSpec(title="zoom inset"))
    image = np.ones((5, 5))

    with pytest.raises(ValueError):
        draw_zoom_inset(ax, image, (1, 1, 0, 1), (2, 2, 1, 1))
    with pytest.raises(ValueError):
        draw_zoom_inset(ax, image, (1, 1, 1, 1), (2, 2, -1, 1))
    plt.close(fig)


def test_trace_grid_rejects_non_positive_steps():
    fig, ax = create_figure_from_spec(FigureSpec(title="trace"))

    with pytest.raises(ValueError):
        add_trace_grid(ax, x_step=0)
    with pytest.raises(ValueError):
        add_trace_grid(ax, y_step=-1)
    plt.close(fig)


def test_draw_basic_components_adds_artists():
    fig, ax = create_figure_from_spec(FigureSpec(title="components"))

    draw_box(ax, (1, 1), 2, 1, "Box")
    draw_arrow(ax, (3.2, 1.5), (4.4, 1.5))
    draw_process_diagram(
        ax,
        [
            {"label": "A", "facecolor": "#EEF5FF"},
            {"label": "B", "facecolor": "#EFFAF4"},
        ],
        y=4.0,
        box_size=(1.0, 0.5),
        gap=0.5,
    )

    assert len(ax.patches) >= 4
    assert len(ax.texts) >= 3
    plt.close(fig)


def test_box_region_and_phase_labels_support_auto_text_color():
    fig, ax = create_figure_from_spec(FigureSpec(title="auto text"))

    draw_box(ax, (1, 1), 1.2, 0.5, "dark", facecolor="#202124", textcolor="auto")
    draw_region_label(ax, (2.5, 1), 1.2, 0.5, "light", facecolor="#E8F1FB", textcolor="auto")
    draw_phase_regions(
        ax,
        [
            {
                "label": "phase",
                "vertices": [(4, 1), (5, 1), (5, 1.6), (4, 1.6)],
                "color": "#3B6FB6",
                "textcolor": "auto",
            }
        ],
    )

    assert [text.get_color() for text in ax.texts] == ["#FFFFFF", "#202124", "#FFFFFF"]
    plt.close(fig)


def test_text_label_supports_plain_boxed_and_rotated_text():
    fig, ax = create_figure_from_spec(FigureSpec(title="labels"))

    plain = draw_text_label(ax, (1, 1), "plain")
    boxed = draw_text_label(ax, (2, 2), "boxed", boxed=True, facecolor="#F8FBFD", rotation=45)

    assert plain.get_text() == "plain"
    assert boxed.get_text() == "boxed"
    assert boxed.get_bbox_patch() is not None
    assert boxed.get_rotation() == 45
    assert len(ax.texts) == 2
    plt.close(fig)


def test_phase_regions_draw_polygons_and_labels():
    fig, ax = create_figure_from_spec(FigureSpec(title="phase regions"))

    artists = draw_phase_regions(
        ax,
        [
            {"label": "Phase A", "vertices": [(0, 0), (1, 0), (1, 1), (0, 1)], "color": "#E8F1FB"},
            {"label": "Phase B", "vertices": [(1, 0), (2, 0), (2, 1), (1, 1)], "color": "#E8F6F2"},
        ],
    )

    assert len(artists) == 4
    assert len(ax.patches) == 2
    assert [text.get_text() for text in ax.texts] == ["Phase A", "Phase B"]
    plt.close(fig)


def test_phase_regions_reject_invalid_region_data():
    fig, ax = create_figure_from_spec(FigureSpec(title="phase regions"))

    with pytest.raises(ValueError, match="at least one"):
        draw_phase_regions(ax, [])
    with pytest.raises(ValueError, match="at least three"):
        draw_phase_regions(ax, [{"label": "bad", "vertices": [(0, 0), (1, 1)]}])
    plt.close(fig)


def test_reaction_vessel_draws_liquid_markers_electrodes_and_labels():
    fig, ax = create_figure_from_spec(FigureSpec(title="reaction vessel"))

    artists = draw_reaction_vessel(
        ax,
        (1.0, 1.0),
        1.2,
        1.4,
        liquid_level=0.55,
        liquid_color="#202124",
        liquid_label="soln",
        label="cell",
        bubbles=[(0.28, 0.45, 0.035)],
        particles=[{"x": 0.68, "y": 0.28, "radius": 0.04, "label": "C"}],
        electrodes=[{"x": 0.35, "bottom": 0.2, "top": 1.08, "label": "WE"}],
    )

    assert len(artists) == 10
    assert len(ax.patches) == 5
    assert len(ax.lines) == 1
    assert [text.get_text() for text in ax.texts] == ["C", "WE", "soln", "cell"]
    assert ax.texts[2].get_color() == "#FFFFFF"
    plt.close(fig)


def test_reaction_vessel_rejects_invalid_geometry_markers_and_electrodes():
    fig, ax = create_figure_from_spec(FigureSpec(title="reaction vessel"))

    with pytest.raises(ValueError, match="width and height"):
        draw_reaction_vessel(ax, (1, 1), 0, 1)
    with pytest.raises(ValueError, match="liquid_level"):
        draw_reaction_vessel(ax, (1, 1), 1, 1, liquid_level=1.2)
    with pytest.raises(ValueError, match="liquid_alpha"):
        draw_reaction_vessel(ax, (1, 1), 1, 1, liquid_alpha=-0.1)
    with pytest.raises(ValueError, match="markers"):
        draw_reaction_vessel(ax, (1, 1), 1, 1, bubbles=[(0.2,)])
    with pytest.raises(ValueError, match="coordinates"):
        draw_reaction_vessel(ax, (1, 1), 1, 1, particles=[(1.2, 0.3)])
    with pytest.raises(ValueError, match="radius"):
        draw_reaction_vessel(ax, (1, 1), 1, 1, bubbles=[(0.2, 0.3, 0)])
    with pytest.raises(ValueError, match="electrode x"):
        draw_reaction_vessel(ax, (1, 1), 1, 1, electrodes=[{"x": -0.1}])
    with pytest.raises(ValueError, match="electrode width"):
        draw_reaction_vessel(ax, (1, 1), 1, 1, electrodes=[{"width": 0}])
    with pytest.raises(ValueError, match="below top"):
        draw_reaction_vessel(ax, (1, 1), 1, 1, electrodes=[{"bottom": 0.8, "top": 0.5}])
    plt.close(fig)


def test_flow_channel_draws_streamlines_particles_and_labels():
    fig, ax = create_figure_from_spec(FigureSpec(title="flow channel"))

    artists = draw_flow_channel(
        ax,
        (1.0, 1.0),
        2.0,
        0.6,
        streamlines=2,
        particles=[{"x": 0.45, "y": 0.5, "radius": 0.05, "label": "P"}],
        label="flow",
        inlet_label="in",
        outlet_label="out",
    )

    assert len(artists) == 8
    assert len(ax.patches) == 4
    assert [text.get_text() for text in ax.texts] == ["P", "flow", "in", "out"]
    plt.close(fig)


def test_flow_channel_rejects_invalid_geometry_direction_and_particles():
    fig, ax = create_figure_from_spec(FigureSpec(title="flow channel"))

    with pytest.raises(ValueError, match="width and height"):
        draw_flow_channel(ax, (1, 1), 0, 1)
    with pytest.raises(ValueError, match="direction"):
        draw_flow_channel(ax, (1, 1), 1, 1, direction="diagonal")
    with pytest.raises(ValueError, match="linewidth"):
        draw_flow_channel(ax, (1, 1), 1, 1, linewidth=-0.1)
    with pytest.raises(ValueError, match="streamlines"):
        draw_flow_channel(ax, (1, 1), 1, 1, streamlines=-1)
    with pytest.raises(ValueError, match="particle_radius"):
        draw_flow_channel(ax, (1, 1), 1, 1, particle_radius=0)
    with pytest.raises(ValueError, match="particles"):
        draw_flow_channel(ax, (1, 1), 1, 1, particles=[(0.5,)])
    with pytest.raises(ValueError, match="coordinates"):
        draw_flow_channel(ax, (1, 1), 1, 1, particles=[(1.2, 0.5)])
    with pytest.raises(ValueError, match="radius"):
        draw_flow_channel(ax, (1, 1), 1, 1, particles=[(0.5, 0.5, 0)])
    plt.close(fig)


def test_particle_lattice_draws_highlight_and_defect_sites():
    fig, ax = create_figure_from_spec(FigureSpec(title="lattice"))

    particles = draw_particle_lattice(
        ax,
        (1, 1),
        rows=2,
        cols=3,
        particle_color="#AABBCC",
        defect_sites=[(1, 1)],
        defect_color="#FF0000",
        highlight_sites=[(0, 2)],
        highlight_color="#00FF00",
    )

    assert len(particles) == 6
    assert len(ax.patches) == 6
    assert particles[4].get_facecolor()[:3] == pytest.approx(hex_to_rgb("#FF0000"))
    assert particles[2].get_facecolor()[:3] == pytest.approx(hex_to_rgb("#00FF00"))
    plt.close(fig)


def test_core_shell_particle_draws_shell_core_ligands_and_labels():
    fig, ax = create_figure_from_spec(FigureSpec(title="core shell"))

    artists = draw_core_shell_particle(
        ax,
        (2.0, 2.0),
        0.35,
        shell_thickness=0.15,
        core_color="#202124",
        shell_color="#E8F1FB",
        core_label="C",
        shell_label="S",
        ligand_count=6,
    )

    assert len(artists) == 10
    assert len(ax.patches) == 2
    assert len(ax.lines) == 6
    assert [text.get_text() for text in ax.texts] == ["C", "S"]
    assert [text.get_color() for text in ax.texts] == ["#FFFFFF", "#202124"]
    plt.close(fig)


def test_core_shell_particle_supports_no_shell_and_rejects_invalid_geometry():
    fig, ax = create_figure_from_spec(FigureSpec(title="core shell"))

    artists = draw_core_shell_particle(ax, (1.0, 1.0), 0.25, shell_thickness=0, ligand_count=0, core_label="core")

    assert len(artists) == 2
    assert len(ax.patches) == 1
    with pytest.raises(ValueError, match="core_radius"):
        draw_core_shell_particle(ax, (1, 1), 0)
    with pytest.raises(ValueError, match="shell_thickness"):
        draw_core_shell_particle(ax, (1, 1), 0.2, shell_thickness=-0.1)
    with pytest.raises(ValueError, match="ligand_count"):
        draw_core_shell_particle(ax, (1, 1), 0.2, ligand_count=-1)
    with pytest.raises(ValueError, match="ligand_length"):
        draw_core_shell_particle(ax, (1, 1), 0.2, ligand_length=-0.1)
    plt.close(fig)


def test_particle_cluster_draws_default_and_custom_particles():
    fig, ax = create_figure_from_spec(FigureSpec(title="particle cluster"))

    default_artists = draw_particle_cluster(ax, (1.0, 1.0), scale=0.5, label="cluster")
    custom_artists = draw_particle_cluster(
        ax,
        (2.0, 1.0),
        [
            (-0.1, 0.0, 0.08),
            {"offset": (0.08, 0.02), "radius": 0.07, "label": "*", "color": "#202124"},
        ],
        scale=0.8,
        highlight_indices=(0,),
    )

    assert len(default_artists) == 8
    assert len(custom_artists) == 3
    assert len(ax.patches) == 9
    assert ax.patches[7].get_facecolor()[:3] == pytest.approx(hex_to_rgb("#E6A23C"))
    assert [text.get_text() for text in ax.texts] == ["cluster", "*"]
    assert ax.texts[1].get_color() == "#FFFFFF"
    plt.close(fig)


def test_particle_cluster_rejects_invalid_inputs():
    fig, ax = create_figure_from_spec(FigureSpec(title="particle cluster"))

    with pytest.raises(ValueError, match="scale"):
        draw_particle_cluster(ax, (1, 1), scale=0)
    with pytest.raises(ValueError, match="default_radius"):
        draw_particle_cluster(ax, (1, 1), default_radius=0)
    with pytest.raises(ValueError, match="at least one"):
        draw_particle_cluster(ax, (1, 1), [])
    with pytest.raises(ValueError, match="tuples"):
        draw_particle_cluster(ax, (1, 1), [(0.1,)])
    with pytest.raises(ValueError, match="radius"):
        draw_particle_cluster(ax, (1, 1), [(0.1, 0.1, 0)])
    with pytest.raises(ValueError, match="offset"):
        draw_particle_cluster(ax, (1, 1), [{"offset": (0.1,)}])
    with pytest.raises(ValueError, match="offset"):
        draw_particle_cluster(ax, (1, 1), [{"offset": 0.1}])
    with pytest.raises(ValueError, match="colors"):
        draw_particle_cluster(ax, (1, 1), colors=[])
    plt.close(fig)


def test_liquid_droplet_draws_body_highlight_contact_line_and_angle():
    fig, ax = create_figure_from_spec(FigureSpec(title="droplet"))

    artists = draw_liquid_droplet(
        ax,
        (1.0, 1.0),
        width=0.6,
        height=0.7,
        label="H2O",
        contact_line=True,
        contact_angle=65,
    )
    pendant_artists = draw_liquid_droplet(ax, (2.0, 1.0), shape="pendant", highlight=False)

    assert len(artists) == 5
    assert isinstance(artists[0], PathPatch)
    assert isinstance(artists[2], Ellipse)
    assert isinstance(artists[-1], Arc)
    assert len(pendant_artists) == 1
    assert len(ax.lines) == 1
    assert [text.get_text() for text in ax.texts] == ["H2O"]
    plt.close(fig)


def test_liquid_droplet_rejects_invalid_inputs():
    fig, ax = create_figure_from_spec(FigureSpec(title="droplet"))

    with pytest.raises(ValueError, match="width"):
        draw_liquid_droplet(ax, (1, 1), width=0)
    with pytest.raises(ValueError, match="height"):
        draw_liquid_droplet(ax, (1, 1), height=0)
    with pytest.raises(ValueError, match="linewidth"):
        draw_liquid_droplet(ax, (1, 1), linewidth=-0.1)
    with pytest.raises(ValueError, match="alpha"):
        draw_liquid_droplet(ax, (1, 1), alpha=1.2)
    with pytest.raises(ValueError, match="shape"):
        draw_liquid_droplet(ax, (1, 1), shape="blob")
    with pytest.raises(ValueError, match="contact_angle"):
        draw_liquid_droplet(ax, (1, 1), contact_angle=180)
    with pytest.raises(ValueError, match="angle_radius"):
        draw_liquid_droplet(ax, (1, 1), angle_radius=0)
    plt.close(fig)


def test_sample_series_draws_mixed_markers_labels_and_connectors():
    fig, ax = create_figure_from_spec(FigureSpec(title="sample series"))

    artists = draw_sample_series(
        ax,
        [
            {"label": "S1", "shape": "circle", "facecolor": "#E8F1FB"},
            {"label": "S2", "shape": "droplet", "facecolor": "#DDF3F0"},
            {"label": "S3", "inner_label": "+", "facecolor": "#FFF4DE"},
        ],
        origin=(1.0, 1.0),
        connector=True,
    )
    vertical_artists = draw_sample_series(
        ax,
        ["A", "B"],
        origin=(3.0, 1.2),
        direction="vertical",
        default_shape="ellipse",
        label_position="above",
    )

    assert len(artists) == 10
    assert len(vertical_artists) == 4
    assert [text.get_text() for text in ax.texts] == ["S1", "S2", "+", "S3", "A", "B"]
    assert len(ax.lines) == 0
    assert len(ax.patches) == 8
    plt.close(fig)


def test_sample_series_rejects_invalid_inputs():
    fig, ax = create_figure_from_spec(FigureSpec(title="sample series"))

    with pytest.raises(ValueError, match="at least one"):
        draw_sample_series(ax, [])
    with pytest.raises(ValueError, match="item_size"):
        draw_sample_series(ax, ["A"], item_size=(0, 1))
    with pytest.raises(ValueError, match="gap"):
        draw_sample_series(ax, ["A"], gap=-0.1)
    with pytest.raises(ValueError, match="direction"):
        draw_sample_series(ax, ["A"], direction="diagonal")
    with pytest.raises(ValueError, match="label_position"):
        draw_sample_series(ax, ["A"], label_position="right")
    with pytest.raises(ValueError, match="shape"):
        draw_sample_series(ax, [{"shape": "triangle"}])
    plt.close(fig)


def test_particle_lattice_rejects_invalid_geometry():
    fig, ax = create_figure_from_spec(FigureSpec(title="lattice"))

    with pytest.raises(ValueError, match="positive"):
        draw_particle_lattice(ax, (1, 1), rows=0, cols=3)
    with pytest.raises(ValueError, match="positive"):
        draw_particle_lattice(ax, (1, 1), rows=2, cols=3, spacing=(0, 0.2))
    with pytest.raises(ValueError, match="positive"):
        draw_particle_lattice(ax, (1, 1), rows=2, cols=3, radius=0)
    plt.close(fig)


def test_crystal_unit_cell_draws_faces_points_basis_and_labels():
    fig, ax = create_figure_from_spec(FigureSpec(title="unit cell"))

    artists = draw_crystal_unit_cell(
        ax,
        (1.0, 1.0),
        size=(1.0, 0.7),
        offset=(0.25, 0.2),
        basis_points=[{"a": 0.5, "b": 0.5, "c": 0.5, "label": "B", "color": "#D95F59"}],
    )

    assert len(artists) == 21
    assert len(ax.patches) == 12
    assert len(ax.lines) == 5
    assert [text.get_text() for text in ax.texts] == ["B", "a", "b", "c"]
    plt.close(fig)


def test_crystal_unit_cell_rejects_invalid_geometry_and_basis_points():
    fig, ax = create_figure_from_spec(FigureSpec(title="unit cell"))

    with pytest.raises(ValueError, match="size"):
        draw_crystal_unit_cell(ax, (1, 1), size=(0, 1))
    with pytest.raises(ValueError, match="offset"):
        draw_crystal_unit_cell(ax, (1, 1), offset=(-0.1, 0.2))
    with pytest.raises(ValueError, match="linewidth"):
        draw_crystal_unit_cell(ax, (1, 1), linewidth=-0.1)
    with pytest.raises(ValueError, match="point_radius"):
        draw_crystal_unit_cell(ax, (1, 1), point_radius=0)
    with pytest.raises(ValueError, match="facecolors"):
        draw_crystal_unit_cell(ax, (1, 1), facecolors=["#ffffff"])
    with pytest.raises(ValueError, match="labels"):
        draw_crystal_unit_cell(ax, (1, 1), labels=("a", "b"))
    with pytest.raises(ValueError, match="basis points"):
        draw_crystal_unit_cell(ax, (1, 1), basis_points=[(0.5, 0.5)])
    with pytest.raises(ValueError, match="between 0 and 1"):
        draw_crystal_unit_cell(ax, (1, 1), basis_points=[(1.2, 0.5, 0.5)])
    with pytest.raises(ValueError, match="radius"):
        draw_crystal_unit_cell(ax, (1, 1), basis_points=[(0.5, 0.5, 0.5, 0)])
    plt.close(fig)


def test_material_flake_draws_layers_sites_and_label():
    fig, ax = create_figure_from_spec(FigureSpec(title="material flake"))

    artists = draw_material_flake(
        ax,
        (1.0, 1.0),
        size=(1.4, 0.7),
        layers=2,
        sites=[(0.32, 0.55, 0.05), {"x": 0.7, "y": 0.38, "radius": 0.045, "label": "*"}],
        facecolor="#202124",
        label="MXene",
    )

    assert len(artists) == 6
    assert len(ax.patches) == 4
    assert [text.get_text() for text in ax.texts] == ["*", "MXene"]
    assert ax.texts[-1].get_color() == "#FFFFFF"
    plt.close(fig)


def test_material_flake_rejects_invalid_geometry_vertices_and_sites():
    fig, ax = create_figure_from_spec(FigureSpec(title="material flake"))

    with pytest.raises(ValueError, match="size"):
        draw_material_flake(ax, (1, 1), size=(0, 1))
    with pytest.raises(ValueError, match="layers"):
        draw_material_flake(ax, (1, 1), layers=0)
    with pytest.raises(ValueError, match="linewidth"):
        draw_material_flake(ax, (1, 1), linewidth=-0.1)
    with pytest.raises(ValueError, match="alpha"):
        draw_material_flake(ax, (1, 1), alpha=1.2)
    with pytest.raises(ValueError, match="vertices"):
        draw_material_flake(ax, (1, 1), vertices=[(0.2, 0.2), (0.4, 0.4)])
    with pytest.raises(ValueError, match="between 0 and 1"):
        draw_material_flake(ax, (1, 1), vertices=[(0, 0), (1.2, 0.5), (0.2, 1)])
    with pytest.raises(ValueError, match="sites"):
        draw_material_flake(ax, (1, 1), sites=[(0.2,)])
    with pytest.raises(ValueError, match="coordinates"):
        draw_material_flake(ax, (1, 1), sites=[(1.2, 0.4)])
    with pytest.raises(ValueError, match="radius"):
        draw_material_flake(ax, (1, 1), sites=[(0.2, 0.4, 0)])
    plt.close(fig)


def test_porous_layer_draws_default_and_custom_pores_with_label():
    fig, ax = create_figure_from_spec(FigureSpec(title="porous layer"))

    artists = draw_porous_layer(
        ax,
        (1.0, 1.0),
        2.0,
        0.8,
        pores=[
            (0.2, 0.35, 0.08),
            (0.55, 0.62, 0.12, 0.08),
            {"x": 0.82, "y": 0.4, "radius": 0.07, "color": "#F8FBFD"},
        ],
        facecolor="#202124",
        label="porous",
    )

    assert len(artists) == 5
    assert len(ax.patches) == 4
    assert ax.texts[0].get_text() == "porous"
    assert ax.texts[0].get_color() == "#FFFFFF"
    plt.close(fig)


def test_porous_layer_rejects_invalid_geometry_and_pores():
    fig, ax = create_figure_from_spec(FigureSpec(title="porous layer"))

    with pytest.raises(ValueError, match="width and height"):
        draw_porous_layer(ax, (1, 1), 0, 1)
    with pytest.raises(ValueError, match="linewidth"):
        draw_porous_layer(ax, (1, 1), 1, 1, pore_linewidth=-0.1)
    with pytest.raises(ValueError, match="tuples"):
        draw_porous_layer(ax, (1, 1), 1, 1, pores=[(0.2, 0.2)])
    with pytest.raises(ValueError, match="between 0 and 1"):
        draw_porous_layer(ax, (1, 1), 1, 1, pores=[(1.2, 0.2, 0.1)])
    with pytest.raises(ValueError, match="radius"):
        draw_porous_layer(ax, (1, 1), 1, 1, pores=[(0.2, 0.2, 0)])
    plt.close(fig)


def test_rough_surface_draws_profile_sites_and_label():
    fig, ax = create_figure_from_spec(FigureSpec(title="rough surface"))

    artists = draw_rough_surface(
        ax,
        (1.0, 1.0),
        2.0,
        0.6,
        surface_points=[(0.0, 1.0), (0.35, 1.2), (0.7, 0.92), (1.0, 1.08)],
        sites=[(0.25, 1.18, 0.05), {"x": 0.72, "y": 1.02, "radius": 0.045, "label": "*"}],
        facecolor="#202124",
        label="surface",
    )

    assert len(artists) == 6
    assert len(ax.patches) == 3
    assert len(ax.lines) == 1
    assert [text.get_text() for text in ax.texts] == ["*", "surface"]
    assert ax.texts[-1].get_color() == "#FFFFFF"
    plt.close(fig)


def test_rough_surface_rejects_invalid_geometry_profile_and_sites():
    fig, ax = create_figure_from_spec(FigureSpec(title="rough surface"))

    with pytest.raises(ValueError, match="width and height"):
        draw_rough_surface(ax, (1, 1), 0, 1)
    with pytest.raises(ValueError, match="roughness"):
        draw_rough_surface(ax, (1, 1), 1, 1, roughness=-0.1)
    with pytest.raises(ValueError, match="samples"):
        draw_rough_surface(ax, (1, 1), 1, 1, samples=1)
    with pytest.raises(ValueError, match="at least two"):
        draw_rough_surface(ax, (1, 1), 1, 1, surface_points=[(0.0, 1.0)])
    with pytest.raises(ValueError, match="must increase"):
        draw_rough_surface(ax, (1, 1), 1, 1, surface_points=[(0.5, 1.0), (0.2, 1.0)])
    with pytest.raises(ValueError, match="between 0 and 1"):
        draw_rough_surface(ax, (1, 1), 1, 1, sites=[(1.2, 1.0)])
    with pytest.raises(ValueError, match="radius"):
        draw_rough_surface(ax, (1, 1), 1, 1, sites=[(0.5, 1.0, 0)])
    plt.close(fig)


def test_cross_section_draws_layers_labels_and_thickness_marks():
    fig, ax = create_figure_from_spec(FigureSpec(title="cross section"))

    artists = draw_cross_section(
        ax,
        (1, 1),
        2.0,
        [
            {"label": "Substrate", "thickness": 0.4, "thickness_label": "100 nm", "color": "#E8F1FB"},
            {"label": "Film", "thickness": 0.2, "thickness_label": "20 nm", "color": "#E8F6F2"},
        ],
    )

    assert len(artists) == 8
    assert len(ax.patches) == 2
    assert len(ax.lines) == 2
    assert [text.get_text() for text in ax.texts] == ["Substrate", "100 nm", "Film", "20 nm"]
    plt.close(fig)


def test_cross_section_supports_auto_layer_text_color():
    fig, ax = create_figure_from_spec(FigureSpec(title="cross section"))

    draw_cross_section(
        ax,
        (1, 1),
        2.0,
        [
            {"label": "Dark", "thickness": 0.3, "color": "#202124"},
            {"label": "Light", "thickness": 0.3, "color": "#E8F1FB"},
        ],
        textcolor="auto",
        show_thickness=False,
    )

    assert [text.get_color() for text in ax.texts] == ["#FFFFFF", "#202124"]
    plt.close(fig)


def test_cross_section_rejects_invalid_layers():
    fig, ax = create_figure_from_spec(FigureSpec(title="cross section"))

    with pytest.raises(ValueError, match="width"):
        draw_cross_section(ax, (1, 1), 0, [{"label": "A", "thickness": 1}])
    with pytest.raises(ValueError, match="at least one"):
        draw_cross_section(ax, (1, 1), 1, [])
    with pytest.raises(ValueError, match="thickness"):
        draw_cross_section(ax, (1, 1), 1, [{"label": "A", "thickness": 0}])
    plt.close(fig)


def test_interface_transport_draws_layered_transport_schematic():
    fig, ax = create_figure_from_spec(FigureSpec(title="interface transport"))

    artists = draw_interface_transport(
        ax,
        (1.0, 1.0),
        2.4,
        [
            {"label": "Substrate", "thickness": 0.35, "color": "#E8F1FB"},
            {"label": "Membrane", "thickness": 0.25, "color": "#E8F6F2"},
            {"label": "Electrolyte", "thickness": 0.3, "color": "#FFF4DE"},
        ],
        transport_arrows=[
            {"start": (0.22, 0.12), "end": (0.22, 0.88), "label": "Li+"},
            {"start": (0.78, 0.82), "end": (0.55, 0.22), "label": "e-", "rad": -0.18},
        ],
        particles=[
            {"position": (0.22, 0.52), "label": "+"},
            {"position": (0.78, 0.72), "color": "#D95F59"},
        ],
        interface_labels=[{"y": 0.39, "label": "interface"}],
    )

    assert len(artists) == 15
    assert len(ax.patches) == 7
    assert len(ax.lines) == 1
    assert [text.get_text() for text in ax.texts] == [
        "Substrate",
        "Membrane",
        "Electrolyte",
        "Li+",
        "e-",
        "+",
        "interface",
    ]
    plt.close(fig)


def test_interface_transport_supports_auto_layer_and_particle_text_color():
    fig, ax = create_figure_from_spec(FigureSpec(title="interface transport"))

    draw_interface_transport(
        ax,
        (1.0, 1.0),
        2.0,
        [
            {"label": "Dark", "thickness": 0.4, "color": "#202124"},
            {"label": "Light", "thickness": 0.4, "color": "#E8F1FB"},
        ],
        particles=[
            {"position": (0.25, 0.5), "label": "+", "color": "#202124", "textcolor": "auto"},
            {"position": (0.75, 0.5), "label": "-", "color": "#E8F1FB", "textcolor": "auto"},
        ],
    )

    assert [text.get_color() for text in ax.texts] == ["#FFFFFF", "#202124", "#FFFFFF", "#202124"]
    plt.close(fig)


def test_interface_transport_rejects_invalid_relative_coordinates():
    fig, ax = create_figure_from_spec(FigureSpec(title="interface transport"))
    layers = [{"label": "A", "thickness": 0.4}, {"label": "B", "thickness": 0.4}]

    with pytest.raises(ValueError, match="width"):
        draw_interface_transport(ax, (1, 1), 0, layers)
    with pytest.raises(ValueError, match="at least one"):
        draw_interface_transport(ax, (1, 1), 1, [])
    with pytest.raises(ValueError, match="between 0 and 1"):
        draw_interface_transport(ax, (1, 1), 1, layers, transport_arrows=[{"start": (-0.1, 0.2), "end": (0.5, 0.5)}])
    with pytest.raises(ValueError, match="between 0 and 1"):
        draw_interface_transport(ax, (1, 1), 1, layers, particles=[{"position": (0.5, 1.2)}])
    with pytest.raises(ValueError, match="side"):
        draw_interface_transport(ax, (1, 1), 1, layers, interface_labels=[{"y": 0.5, "side": "top"}])
    plt.close(fig)


def test_curved_arrow_draws_arrow_and_optional_label():
    fig, ax = create_figure_from_spec(FigureSpec(title="curved arrow"))

    artists = draw_curved_arrow(ax, (1, 1), (2, 2), label="loop", rad=0.35)

    assert len(artists) == 2
    assert len(ax.patches) == 1
    assert ax.texts[0].get_text() == "loop"
    plt.close(fig)


def test_curved_arrow_rejects_zero_length_arrow():
    fig, ax = create_figure_from_spec(FigureSpec(title="curved arrow"))

    with pytest.raises(ValueError):
        draw_curved_arrow(ax, (1, 1), (1, 1))
    plt.close(fig)


def test_wavy_arrow_draws_wave_arrowhead_and_label():
    fig, ax = create_figure_from_spec(FigureSpec(title="wavy arrow"))

    artists = draw_wavy_arrow(ax, (1, 1), (2.4, 1.0), label="light", amplitude=0.05, wavelength=0.28)

    assert len(artists) == 3
    assert len(ax.lines) == 1
    assert len(ax.patches) == 1
    assert ax.texts[0].get_text() == "light"
    plt.close(fig)


def test_wavy_arrow_rejects_invalid_geometry_and_style():
    fig, ax = create_figure_from_spec(FigureSpec(title="wavy arrow"))

    with pytest.raises(ValueError, match="different"):
        draw_wavy_arrow(ax, (1, 1), (1, 1))
    with pytest.raises(ValueError, match="amplitude"):
        draw_wavy_arrow(ax, (1, 1), (2, 1), amplitude=-0.1)
    with pytest.raises(ValueError, match="wavelength"):
        draw_wavy_arrow(ax, (1, 1), (2, 1), wavelength=0)
    with pytest.raises(ValueError, match="linewidth"):
        draw_wavy_arrow(ax, (1, 1), (2, 1), linewidth=-0.1)
    with pytest.raises(ValueError, match="samples"):
        draw_wavy_arrow(ax, (1, 1), (2, 1), samples=4)
    plt.close(fig)


def test_vector_field_draws_scaled_and_colormapped_arrows():
    fig, ax = create_figure_from_spec(FigureSpec(title="vector field"))

    arrows = draw_vector_field(
        ax,
        [(1, 1), (1.5, 1), (2, 1)],
        [(0.3, 0.0), (0.0, 0.5), (-0.4, 0.3)],
        scale=0.8,
        cmap="viridis",
        normalize=True,
    )

    assert len(arrows) == 3
    assert len(ax.patches) == 3
    assert all(arrow in ax.patches for arrow in arrows)
    plt.close(fig)


def test_vector_field_skips_short_vectors_and_rejects_invalid_inputs():
    fig, ax = create_figure_from_spec(FigureSpec(title="vector field"))

    arrows = draw_vector_field(ax, [(1, 1), (2, 1)], [(0, 0), (0.2, 0)], min_length=0.05)

    assert len(arrows) == 1
    with pytest.raises(ValueError, match="at least one"):
        draw_vector_field(ax, [], [])
    with pytest.raises(ValueError, match="same length"):
        draw_vector_field(ax, [(1, 1)], [(1, 0), (0, 1)])
    with pytest.raises(ValueError, match="scale"):
        draw_vector_field(ax, [(1, 1)], [(1, 0)], scale=0)
    with pytest.raises(ValueError, match="min_length"):
        draw_vector_field(ax, [(1, 1)], [(1, 0)], min_length=-0.1)
    with pytest.raises(ValueError, match="magnitude_range"):
        draw_vector_field(ax, [(1, 1)], [(1, 0)], magnitude_range=(1, 1))
    plt.close(fig)


def test_panel_grid_returns_layout_metadata_and_labels():
    fig, ax = create_figure_from_spec(FigureSpec(title="panel grid"))

    panels = draw_panel_grid(ax, (1, 1), rows=2, cols=2, panel_size=(1.5, 1.0), gap=(0.2, 0.3), labels=("a", "b", "c", "d"))

    assert len(panels) == 4
    assert panels[0]["xy"] == (1.0, 2.3)
    assert panels[0]["center"] == (1.75, 2.8)
    assert panels[0]["inner_rect"] == pytest.approx((1.08, 2.38, 1.34, 0.84))
    assert isinstance(panels[0]["region"], PanelRegion)
    assert panels[3]["row"] == 1
    assert panels[3]["col"] == 1
    assert len(ax.patches) == 4
    assert [text.get_text() for text in ax.texts] == ["a", "b", "c", "d"]
    plt.close(fig)


def test_panel_layout_spec_computes_regions_and_lookup():
    spec = PanelLayoutSpec(
        origin=(0.5, 0.7),
        rows=2,
        cols=3,
        panel_size=(1.0, 0.8),
        gap=(0.2, 0.1),
        labels=("a", "b", "c", "d", "e", "f"),
        padding=(0.1, 0.05, 0.15, 0.2),
    )

    regions = build_panel_layout(spec)
    panel_b = get_panel_region(regions, "b")
    panel_4 = get_panel_region(regions, 4)

    assert len(regions) == 6
    assert regions[0].xy == pytest.approx((0.5, 1.6))
    assert regions[0].inner_rect == pytest.approx((0.6, 1.65, 0.75, 0.55))
    assert panel_b.index == 1
    assert panel_b.center == pytest.approx((2.2, 2.0))
    assert panel_4.label == "e"
    with pytest.raises(KeyError):
        get_panel_region(regions, "z")


def test_draw_panel_layout_draws_regions_without_dict_wrapper():
    fig, ax = create_figure_from_spec(FigureSpec(title="panel layout"))
    spec = PanelLayoutSpec(origin=(1, 1), rows=1, cols=2, panel_size=(1.2, 0.8), labels=("a", "b"))

    regions = draw_panel_layout(ax, spec, facecolor="#F8FBFD")

    assert len(regions) == 2
    assert len(ax.patches) == 2
    assert [text.get_text() for text in ax.texts] == ["a", "b"]
    assert ax.patches[0].get_facecolor()[:3] == pytest.approx(hex_to_rgb("#F8FBFD"))
    plt.close(fig)


def test_panel_region_to_figure_bounds_and_create_panel_axes():
    fig, ax = create_figure_from_spec(FigureSpec(title="panel axes", xlim=(0, 10), ylim=(0, 6)))
    regions = build_panel_layout(
        PanelLayoutSpec(
            origin=(1, 1),
            rows=1,
            cols=1,
            panel_size=(3, 2),
            padding=(0.3, 0.2, 0.3, 0.2),
        )
    )
    region = regions[0]

    inner_bounds = panel_region_to_figure_bounds(ax, region)
    full_bounds = panel_region_to_figure_bounds(ax, region, use_inner=False)
    plot_ax = create_panel_axes(ax, region)

    assert all(0 < value < 1 for value in inner_bounds)
    assert full_bounds[2] > inner_bounds[2]
    assert full_bounds[3] > inner_bounds[3]
    assert plot_ax in fig.axes
    assert tuple(plot_ax.get_position().bounds) == pytest.approx(inner_bounds)
    plt.close(fig)


def test_panel_grid_rejects_invalid_geometry():
    fig, ax = create_figure_from_spec(FigureSpec(title="panel grid"))

    with pytest.raises(ValueError):
        draw_panel_grid(ax, (1, 1), rows=0, cols=1, panel_size=(1, 1))
    with pytest.raises(ValueError):
        draw_panel_grid(ax, (1, 1), rows=1, cols=1, panel_size=(0, 1))
    with pytest.raises(ValueError):
        build_panel_layout(PanelLayoutSpec(origin=(0, 0), rows=1, cols=1, panel_size=(1, 1), gap=(-0.1, 0.1)))
    with pytest.raises(ValueError):
        build_panel_layout(PanelLayoutSpec(origin=(0, 0), rows=1, cols=1, panel_size=(1, 1), padding=(0.6, 0, 0.6, 0)))
    plt.close(fig)


def test_dimension_arrow_draws_extension_lines_arrow_and_label():
    fig, ax = create_figure_from_spec(FigureSpec(title="dimension"))

    artists = draw_dimension_arrow(ax, (1, 1), (3, 1), "2 um", offset=0.3)

    assert len(artists) == 4
    assert len(ax.lines) == 2
    assert len(ax.patches) == 1
    assert ax.texts[0].get_text() == "2 um"
    plt.close(fig)


def test_dimension_arrow_rejects_zero_length_measurement():
    fig, ax = create_figure_from_spec(FigureSpec(title="dimension"))

    with pytest.raises(ValueError):
        draw_dimension_arrow(ax, (1, 1), (1, 1), "0")
    plt.close(fig)


def test_energy_profile_draws_curve_fill_axes_and_labels():
    fig, ax = create_figure_from_spec(FigureSpec(title="energy"))

    artists = draw_energy_profile(
        ax,
        [(1.0, 1.5), (2.0, 2.2), (3.0, 1.7)],
        state_labels=("R", "TS", "P"),
        baseline=1.0,
    )

    assert len(artists) == 9
    assert len(ax.lines) == 1
    assert len(ax.collections) == 1
    assert len(ax.patches) == 2
    assert [text.get_text() for text in ax.texts[-3:]] == ["R", "TS", "P"]
    plt.close(fig)


def test_energy_profile_rejects_invalid_inputs():
    fig, ax = create_figure_from_spec(FigureSpec(title="energy"))

    with pytest.raises(ValueError, match="at least two"):
        draw_energy_profile(ax, [(1.0, 1.2)])
    with pytest.raises(ValueError, match="state_labels"):
        draw_energy_profile(ax, [(1.0, 1.2), (2.0, 1.8)], state_labels=("R",))
    plt.close(fig)


def test_energy_levels_draws_axis_levels_references_and_group_labels():
    fig, ax = create_figure_from_spec(FigureSpec(title="energy levels"))

    artists = draw_energy_levels(
        ax,
        [
            {"x": 1.0, "energy": -4.1, "label": "CB", "color": "#3B6FB6"},
            {"x": 1.0, "energy": -6.0, "label": "VB", "color": "#D95F59"},
            {"x": 2.0, "energy": -5.0, "label": "HOMO", "label_side": "left"},
        ],
        group_labels=[(1.0, "TiO2"), {"x": 2.0, "label": "Dye"}],
        reference_lines=[{"energy": -4.44, "label": "NHE"}],
    )

    assert len(artists) == 12
    assert len(ax.lines) == 4
    assert len(ax.patches) == 1
    assert [text.get_text() for text in ax.texts] == ["Energy", "NHE", "CB", "VB", "HOMO", "TiO2", "Dye"]
    plt.close(fig)


def test_energy_levels_rejects_invalid_inputs():
    fig, ax = create_figure_from_spec(FigureSpec(title="energy levels"))

    with pytest.raises(ValueError, match="at least one"):
        draw_energy_levels(ax, [])
    with pytest.raises(ValueError, match="default_width"):
        draw_energy_levels(ax, [{"energy": 1}], default_width=0)
    with pytest.raises(ValueError, match="linewidth"):
        draw_energy_levels(ax, [{"energy": 1}], linewidth=-0.1)
    with pytest.raises(ValueError, match="label_side"):
        draw_energy_levels(ax, [{"energy": 1}], label_side="top")
    with pytest.raises(ValueError, match="energy or y"):
        draw_energy_levels(ax, [{"label": "bad"}])
    with pytest.raises(ValueError, match="width"):
        draw_energy_levels(ax, [{"energy": 1, "width": 0}])
    with pytest.raises(ValueError, match="label sides"):
        draw_energy_levels(ax, [{"energy": 1, "label_side": "top"}])
    plt.close(fig)


def test_group_bracket_draws_horizontal_and_vertical_labels():
    fig, ax = create_figure_from_spec(FigureSpec(title="bracket"))

    horizontal = draw_group_bracket(ax, (1, 2), (3, 2), "group", side="below")
    vertical = draw_group_bracket(ax, (4, 1), (4, 3), "set", orientation="vertical", side="right")

    assert len(horizontal) == 4
    assert len(vertical) == 4
    assert len(ax.lines) == 6
    assert [text.get_text() for text in ax.texts] == ["group", "set"]
    assert ax.texts[1].get_rotation() == 90
    plt.close(fig)


def test_group_bracket_rejects_invalid_inputs():
    fig, ax = create_figure_from_spec(FigureSpec(title="bracket"))

    with pytest.raises(ValueError):
        draw_group_bracket(ax, (1, 1), (2, 1), orientation="diagonal")
    with pytest.raises(ValueError):
        draw_group_bracket(ax, (1, 1), (1, 2), side="left")
    with pytest.raises(ValueError):
        draw_group_bracket(ax, (1, 1), (1, 2), orientation="horizontal")
    plt.close(fig)


def test_curly_brace_draws_horizontal_and_vertical_labels():
    fig, ax = create_figure_from_spec(FigureSpec(title="curly brace"))

    horizontal = draw_curly_brace(ax, (1, 2), (3, 2), "family", side="above")
    vertical = draw_curly_brace(ax, (4, 1), (4, 3), "stack", orientation="vertical", side="left")

    assert len(horizontal) == 2
    assert len(vertical) == 2
    assert len(ax.patches) == 2
    assert [text.get_text() for text in ax.texts] == ["family", "stack"]
    assert ax.texts[1].get_rotation() == 90
    plt.close(fig)


def test_curly_brace_rejects_invalid_inputs():
    fig, ax = create_figure_from_spec(FigureSpec(title="curly brace"))

    with pytest.raises(ValueError):
        draw_curly_brace(ax, (1, 1), (2, 1), orientation="diagonal")
    with pytest.raises(ValueError):
        draw_curly_brace(ax, (1, 1), (2, 1), side="left")
    with pytest.raises(ValueError):
        draw_curly_brace(ax, (1, 1), (2, 1), amplitude=0)
    with pytest.raises(ValueError):
        draw_curly_brace(ax, (1, 1), (1, 1), orientation="horizontal")
    with pytest.raises(ValueError):
        draw_curly_brace(ax, (1, 1), (1, 1), orientation="vertical", side="right")
    plt.close(fig)


def test_span_annotations_draw_multiple_horizontal_ranges():
    fig, ax = create_figure_from_spec(FigureSpec(title="spans"))

    artists = draw_span_annotations(
        ax,
        [
            {"start": 1.0, "end": 2.0, "label": "pre", "color": "#3B6FB6"},
            {"start": 2.0, "end": 3.4, "label": "post", "color": "#D95F59"},
        ],
        baseline=1.5,
        side="above",
    )

    assert len(artists) == 8
    assert len(ax.lines) == 6
    assert [text.get_text() for text in ax.texts] == ["pre", "post"]
    plt.close(fig)


def test_span_annotations_draw_vertical_ranges_and_reject_invalid_inputs():
    fig, ax = create_figure_from_spec(FigureSpec(title="spans"))

    artists = draw_span_annotations(
        ax,
        [{"start": 1.0, "end": 2.2, "label": "layer"}],
        baseline=4.0,
        orientation="vertical",
        side="right",
    )

    assert len(artists) == 4
    assert ax.texts[0].get_rotation() == 90
    with pytest.raises(ValueError):
        draw_span_annotations(ax, [], baseline=1.0)
    with pytest.raises(ValueError):
        draw_span_annotations(ax, [{"start": 1, "end": 2}], baseline=1.0, orientation="diagonal")
    with pytest.raises(ValueError):
        draw_span_annotations(ax, [{"start": 1, "end": 2}], baseline=1.0, side="left")
    with pytest.raises(ValueError):
        draw_span_annotations(ax, [{"start": 1, "end": 2}], baseline=1.0, tick_length=0)
    with pytest.raises(ValueError):
        draw_span_annotations(ax, [{"start": 1, "end": 1}], baseline=1.0)
    plt.close(fig)


def test_timeline_draws_axis_markers_labels_and_times():
    fig, ax = create_figure_from_spec(FigureSpec(title="timeline"))

    artists = draw_timeline(
        ax,
        (1, 1),
        (4, 1),
        [
            {"label": "Seed", "time": "0 h"},
            {"label": "Treat", "time": "2 h", "position": 0.5},
            {"label": "Image", "time": "6 h"},
        ],
    )

    assert len(artists) == 10
    assert len(ax.patches) == 4
    assert [text.get_text() for text in ax.texts] == ["Seed", "0 h", "Treat", "2 h", "Image", "6 h"]
    plt.close(fig)


def test_timeline_rejects_invalid_inputs():
    fig, ax = create_figure_from_spec(FigureSpec(title="timeline"))

    with pytest.raises(ValueError, match="orientation"):
        draw_timeline(ax, (1, 1), (4, 1), ["A"], orientation="diagonal")
    with pytest.raises(ValueError, match="at least one"):
        draw_timeline(ax, (1, 1), (4, 1), [])
    with pytest.raises(ValueError, match="different"):
        draw_timeline(ax, (1, 1), (1, 1), ["A"])
    with pytest.raises(ValueError, match="between 0 and 1"):
        draw_timeline(ax, (1, 1), (4, 1), [{"label": "A", "position": 1.2}])
    plt.close(fig)


def test_mechanism_cycle_draws_nodes_arrows_and_step_labels():
    fig, ax = create_figure_from_spec(FigureSpec(title="cycle"))

    artists = draw_mechanism_cycle(
        ax,
        [
            {"label": "A", "sublabel": "ads", "arrow_label": "e-"},
            {"label": "B", "arrow_label": "H+"},
            {"label": "C", "facecolor": "#E8F6F2", "arrow_label": "PT"},
            {"label": "D", "edgecolor": "#D95F59", "arrow_label": "des"},
        ],
        center=(5, 3),
        radius=(1.7, 1.0),
        center_label="Catalytic\ncycle",
    )

    assert len(artists) == 13
    assert len(ax.patches) == 8
    assert [text.get_text() for text in ax.texts] == [
        "e-",
        "H+",
        "PT",
        "des",
        "A\nads",
        "B",
        "C",
        "D",
        "Catalytic\ncycle",
    ]
    plt.close(fig)


def test_mechanism_cycle_accepts_manual_positions_and_rejects_invalid_inputs():
    fig, ax = create_figure_from_spec(FigureSpec(title="cycle"))

    artists = draw_mechanism_cycle(
        ax,
        [
            {"label": "left", "position": (3, 3)},
            {"label": "right", "position": (7, 3)},
        ],
        clockwise=False,
        show_step_labels=False,
    )

    assert len(artists) == 4
    with pytest.raises(ValueError, match="at least two"):
        draw_mechanism_cycle(ax, ["A"])
    with pytest.raises(ValueError, match="radius"):
        draw_mechanism_cycle(ax, ["A", "B"], radius=(0, 1))
    with pytest.raises(ValueError, match="node size"):
        draw_mechanism_cycle(ax, ["A", "B"], node_size=(1, -1))
    with pytest.raises(ValueError, match="distinct"):
        draw_mechanism_cycle(ax, [{"label": "A", "position": (1, 1)}, {"label": "B", "position": (1, 1)}])
    plt.close(fig)


def test_reaction_scheme_draws_species_arrows_conditions_and_steps():
    fig, ax = create_figure_from_spec(FigureSpec(title="reaction scheme"))

    artists = draw_reaction_scheme(
        ax,
        [
            {"label": "A", "sublabel": "reactant"},
            {"label": "B", "facecolor": "#E8F6F2"},
            "C",
        ],
        origin=(1, 3),
        arrow_labels=[
            {"condition": "hv", "step": "activation"},
            {"condition": "cat.", "step": "release", "color": "#D95F59"},
        ],
    )

    assert len(artists) == 9
    assert len(ax.patches) == 5
    assert [text.get_text() for text in ax.texts] == [
        "A\nreactant",
        "B",
        "C",
        "hv",
        "activation",
        "cat.",
        "release",
    ]
    plt.close(fig)


def test_reaction_scheme_and_mechanism_cycle_inherit_auto_text_color():
    fig, ax = create_figure_from_spec(FigureSpec(title="auto scheme"))

    draw_reaction_scheme(
        ax,
        [{"label": "A", "facecolor": "#202124"}, {"label": "B", "facecolor": "#E8F1FB"}],
        textcolor="auto",
    )
    draw_mechanism_cycle(
        ax,
        [{"label": "C", "facecolor": "#202124"}, {"label": "D", "facecolor": "#E8F1FB"}],
        textcolor="auto",
        center=(6, 3),
        radius=(1.0, 0.5),
    )

    assert "#FFFFFF" in [text.get_color() for text in ax.texts]
    assert "#202124" in [text.get_color() for text in ax.texts]
    plt.close(fig)


def test_reaction_scheme_rejects_invalid_inputs():
    fig, ax = create_figure_from_spec(FigureSpec(title="reaction scheme"))

    with pytest.raises(ValueError, match="at least two"):
        draw_reaction_scheme(ax, ["A"])
    with pytest.raises(ValueError, match="species_size"):
        draw_reaction_scheme(ax, ["A", "B"], species_size=(0, 1))
    with pytest.raises(ValueError, match="gap"):
        draw_reaction_scheme(ax, ["A", "B"], gap=0)
    with pytest.raises(ValueError, match="arrow_labels"):
        draw_reaction_scheme(ax, ["A", "B", "C"], arrow_labels=["one"])
    plt.close(fig)


def test_save_and_verify_exports(tmp_path: Path):
    fig, ax = create_figure_from_spec(FigureSpec(title="export"))
    draw_box(ax, (1, 1), 2, 1, "Export")

    output_stem = tmp_path / "unit_export"
    saved = save_figure(fig, output_stem, formats=(".PDF", "svg", "png", "pdf"), dpi=150)
    checks = assert_exported_files(output_stem, formats=("pdf", ".SVG", "png", "svg"), min_size_bytes=100)

    assert len(saved) == 3
    assert [path.suffix for path in saved] == [".pdf", ".svg", ".png"]
    assert all(path.exists() for path in saved)
    assert all(check.ok for check in checks)
    plt.close(fig)


def test_export_format_helpers_normalize_dedupe_and_validate(tmp_path: Path):
    assert normalize_export_formats((".PDF", "svg", ".png", "PDF")) == ("pdf", "svg", "png")
    assert normalize_export_formats("EPS") == ("eps",)
    assert figure_export_paths(tmp_path / "figure", (".PNG", "pdf")) == (
        tmp_path / "figure.png",
        tmp_path / "figure.pdf",
    )

    with pytest.raises(ValueError, match="at least one"):
        normalize_export_formats(())
    with pytest.raises(ValueError, match="Unsupported export format"):
        normalize_export_formats(("tiff",))


def test_figure_spec_description_reports_publication_metadata():
    spec = make_figure_spec(
        "Metadata test",
        preset="single_column",
        output_stem="outputs/metadata_test",
        formats=(".PDF", "svg", "png", "pdf"),
    )

    metadata = describe_figure_spec(spec)

    assert metadata["formats"] == ("pdf", "svg", "png")
    assert metadata["vector_formats"] == ("pdf", "svg")
    assert metadata["raster_formats"] == ("png",)
    assert metadata["size_inches"] == (get_figure_preset("single_column").width, get_figure_preset("single_column").height)
    assert metadata["size_pixels"] == (2010, 1440)
    assert metadata["export_paths"] == (
        "outputs\\metadata_test.pdf",
        "outputs\\metadata_test.svg",
        "outputs\\metadata_test.png",
    )


def test_verify_export_reports_missing_file(tmp_path: Path):
    checks = verify_exported_files(tmp_path / "missing", formats=("pdf",), min_size_bytes=100)

    assert checks[0].exists is False
    assert checks[0].ok is False
    assert checks[0].message == "missing"


def test_assert_export_raises_for_missing_file(tmp_path: Path):
    with pytest.raises(AssertionError):
        assert_exported_files(tmp_path / "missing", formats=("pdf",), min_size_bytes=100)


def test_named_palette_and_presets_are_available():
    assert get_palette_color("blue") == "#3B6FB6"
    assert get_figure_preset("single_column").width == FIGURE_PRESETS["single_column"].width
    assert get_export_profile("manuscript").formats == EXPORT_PROFILES["manuscript"].formats
    with pytest.raises(KeyError):
        get_palette_color("not_a_color")
    with pytest.raises(KeyError):
        get_figure_preset("not_a_preset")
    with pytest.raises(KeyError):
        get_export_profile("not_a_profile")


def test_list_presets_and_profiles_report_publication_metadata():
    presets = list_figure_presets()
    profiles = list_export_profiles()

    assert presets["single_column"]["size_inches"] == (3.35, 2.4)
    assert presets["single_column"]["size_pixels"] == (2010, 1440)
    assert round(presets["double_column"]["aspect_ratio"], 2) == 1.64
    assert "journal" in presets["double_column"]["description"]
    assert profiles["manuscript_eps"]["formats"] == ("pdf", "svg", "png", "eps")
    assert profiles["manuscript_eps"]["vector_formats"] == ("pdf", "svg", "eps")
    assert profiles["manuscript_eps"]["raster_formats"] == ("png",)
    assert profiles["slides"]["dpi"] == 300


def test_make_figure_spec_uses_preset_dimensions():
    spec = make_figure_spec("Preset test", preset="single_column", output_stem="preset_output")

    assert spec.title == "Preset test"
    assert spec.output_stem == "preset_output"
    assert spec.width == get_figure_preset("single_column").width
    assert spec.height == get_figure_preset("single_column").height
    assert spec.dpi == 600


def test_make_figure_spec_can_use_export_profile():
    spec = make_figure_spec(
        "Profile test",
        preset="single_column",
        export_profile="manuscript_eps",
        output_stem="profile_output",
    )

    assert spec.width == get_figure_preset("single_column").width
    assert spec.formats == ("pdf", "svg", "png", "eps")
    assert spec.dpi == 600

    slide_spec = make_figure_spec("Slide test", export_profile="slides")

    assert slide_spec.formats == ("png", "pdf")
    assert slide_spec.dpi == 300


def test_publication_style_includes_multilingual_font_fallbacks():
    set_publication_style()

    sans_serif = list(plt.rcParams["font.sans-serif"])

    assert sans_serif[0] == "Arial"
    assert "Microsoft YaHei" in sans_serif
    assert "SimHei" in sans_serif
    assert "Noto Sans CJK SC" in sans_serif
    assert plt.rcParams["axes.unicode_minus"] is False


def test_publication_style_preserves_custom_font_before_fallbacks():
    set_publication_style(FigureStyle(font_family="Helvetica", font_fallbacks=("Helvetica", "Noto Sans CJK SC")))

    sans_serif = list(plt.rcParams["font.sans-serif"])

    assert sans_serif == ["Helvetica", "Noto Sans CJK SC"]


def test_data_plot_helpers_add_expected_artists():
    spec = make_figure_spec("Plot test", preset="single_column")
    fig, ax = create_plot_figure_from_spec(spec)

    plot_line_series(ax, [0, 1, 2], [0.1, 0.5, 0.8], label="line")
    plot_scatter_series(ax, [0, 1, 2], [0.2, 0.4, 0.7], label="scatter")
    style_data_axes(ax, xlabel="x", ylabel="y", title="Data")

    assert len(ax.lines) == 1
    assert len(ax.collections) == 1
    assert ax.get_xlabel() == "x"
    assert ax.get_ylabel() == "y"
    assert ax.spines["top"].get_visible() is False
    plt.close(fig)


def test_bar_plot_helper_sets_categorical_ticks():
    fig, ax = create_plot_figure_from_spec(make_figure_spec("Bar test", preset="single_column"))

    plot_bar_series(ax, ["A", "B"], [1.0, 2.0])

    assert len(ax.patches) == 2
    assert [tick.get_text() for tick in ax.get_xticklabels()] == ["A", "B"]
    plt.close(fig)


def test_stacked_bar_plot_helper_draws_segments_and_legend():
    fig, ax = create_plot_figure_from_spec(make_figure_spec("Stacked bar test", preset="single_column"))

    containers = plot_stacked_bar_series(
        ax,
        ["A", "B"],
        [[0.2, 0.8], [0.5, 0.5]],
        ["Phase 1", "Phase 2"],
    )

    assert len(containers) == 2
    assert len(ax.patches) == 4
    assert [tick.get_text() for tick in ax.get_xticklabels()] == ["A", "B"]
    assert ax.get_legend() is not None
    plt.close(fig)


def test_stacked_bar_plot_helper_rejects_invalid_inputs():
    fig, ax = create_plot_figure_from_spec(make_figure_spec("Stacked bar test", preset="single_column"))

    with pytest.raises(ValueError, match="2D"):
        plot_stacked_bar_series(ax, ["A"], [1, 2], ["x", "y"])
    with pytest.raises(ValueError, match="labels"):
        plot_stacked_bar_series(ax, ["A"], [[0.2, 0.8], [0.5, 0.5]], ["x", "y"])
    with pytest.raises(ValueError, match="stack_labels"):
        plot_stacked_bar_series(ax, ["A"], [[0.2, 0.8]], ["x"])
    with pytest.raises(ValueError, match="not enough colors"):
        plot_stacked_bar_series(ax, ["A"], [[0.2, 0.3, 0.5]], ["x", "y", "z"], colors=["#000000"])
    plt.close(fig)


def test_grouped_bar_plot_helper_draws_groups_and_legend():
    fig, ax = create_plot_figure_from_spec(make_figure_spec("Grouped bar test", preset="single_column"))

    containers = plot_grouped_bar_series(
        ax,
        ["A", "B"],
        [[1.0, 1.2], [1.4, 1.7]],
        ["Metric 1", "Metric 2"],
    )

    assert len(containers) == 2
    assert len(ax.patches) == 4
    assert [tick.get_text() for tick in ax.get_xticklabels()] == ["A", "B"]
    assert ax.get_legend() is not None
    plt.close(fig)


def test_grouped_bar_plot_helper_rejects_invalid_inputs():
    fig, ax = create_plot_figure_from_spec(make_figure_spec("Grouped bar test", preset="single_column"))

    with pytest.raises(ValueError, match="2D"):
        plot_grouped_bar_series(ax, ["A"], [1, 2], ["x", "y"])
    with pytest.raises(ValueError, match="labels"):
        plot_grouped_bar_series(ax, ["A"], [[1, 2], [3, 4]], ["x", "y"])
    with pytest.raises(ValueError, match="series_labels"):
        plot_grouped_bar_series(ax, ["A"], [[1, 2]], ["x"])
    with pytest.raises(ValueError, match="not enough colors"):
        plot_grouped_bar_series(ax, ["A"], [[1, 2, 3]], ["x", "y", "z"], colors=["#000000"])
    plt.close(fig)


def test_box_plot_helper_draws_boxes_and_sample_points():
    fig, ax = create_plot_figure_from_spec(make_figure_spec("Box test", preset="single_column"))

    artists = plot_box_series(ax, [[1.0, 1.2, 1.1], [1.4, 1.6, 1.5]], ["A", "B"])

    assert len(artists["boxes"]) == 2
    assert len(ax.collections) == 2
    assert [tick.get_text() for tick in ax.get_xticklabels()] == ["A", "B"]
    plt.close(fig)


def test_box_plot_helper_rejects_invalid_inputs():
    fig, ax = create_plot_figure_from_spec(make_figure_spec("Box test", preset="single_column"))

    with pytest.raises(ValueError, match="at least one"):
        plot_box_series(ax, [], [])
    with pytest.raises(ValueError, match="labels"):
        plot_box_series(ax, [[1, 2]], ["A", "B"])
    with pytest.raises(ValueError, match="must not be empty"):
        plot_box_series(ax, [[]], ["A"])
    plt.close(fig)


def test_violin_plot_helper_draws_bodies_and_medians():
    fig, ax = create_plot_figure_from_spec(make_figure_spec("Violin test", preset="single_column"))

    artists = plot_violin_series(ax, [[1.0, 1.2, 1.1, 1.3], [1.4, 1.6, 1.5, 1.7]], ["A", "B"])

    assert len(artists["bodies"]) == 2
    assert "cmedians" in artists
    assert [tick.get_text() for tick in ax.get_xticklabels()] == ["A", "B"]
    plt.close(fig)


def test_violin_plot_helper_rejects_invalid_inputs():
    fig, ax = create_plot_figure_from_spec(make_figure_spec("Violin test", preset="single_column"))

    with pytest.raises(ValueError, match="at least one"):
        plot_violin_series(ax, [], [])
    with pytest.raises(ValueError, match="labels"):
        plot_violin_series(ax, [[1, 2]], ["A", "B"])
    with pytest.raises(ValueError, match="must not be empty"):
        plot_violin_series(ax, [[]], ["A"])
    plt.close(fig)


def test_histogram_plot_helper_draws_bins_and_legend():
    fig, ax = create_plot_figure_from_spec(make_figure_spec("Histogram test", preset="single_column"))

    counts, bin_edges, patches = plot_histogram_series(ax, [0.1, 0.2, 0.2, 0.4], bins=3, label="diameter")

    assert len(counts) == 3
    assert len(bin_edges) == 4
    assert len(patches) == 3
    assert ax.get_legend() is not None
    plt.close(fig)


def test_histogram_plot_helper_rejects_invalid_inputs():
    fig, ax = create_plot_figure_from_spec(make_figure_spec("Histogram test", preset="single_column"))

    with pytest.raises(ValueError, match="non-empty 1D"):
        plot_histogram_series(ax, [])
    with pytest.raises(ValueError, match="non-empty 1D"):
        plot_histogram_series(ax, [[1, 2], [3, 4]])
    with pytest.raises(ValueError, match="bin count"):
        plot_histogram_series(ax, [1, 2, 3], bins=0)
    plt.close(fig)


def test_radar_plot_helper_draws_polar_series_and_legend():
    fig = plt.figure(figsize=(3, 3))
    ax = fig.add_subplot(111, projection="polar")

    artists = plot_radar_series(
        ax,
        ["A", "B", "C", "D"],
        [
            {"label": "Sample 1", "values": [0.8, 0.6, 0.9, 0.7], "color": "#3B6FB6"},
            {"label": "Sample 2", "values": [0.5, 0.7, 0.6, 0.9], "color": "#D95F59"},
        ],
    )

    assert len(artists) == 4
    assert len(ax.lines) == 2
    assert ax.get_legend() is not None
    assert [tick.get_text() for tick in ax.get_xticklabels()] == ["A", "B", "C", "D"]
    plt.close(fig)


def test_radar_plot_helper_rejects_invalid_inputs():
    fig, ax = create_plot_figure_from_spec(make_figure_spec("Radar test", preset="single_column"))

    with pytest.raises(ValueError, match="polar"):
        plot_radar_series(ax, ["A", "B", "C"], [{"values": [0.1, 0.2, 0.3]}])
    plt.close(fig)

    fig = plt.figure(figsize=(3, 3))
    polar_ax = fig.add_subplot(111, projection="polar")
    with pytest.raises(ValueError, match="at least three"):
        plot_radar_series(polar_ax, ["A", "B"], [{"values": [0.1, 0.2]}])
    with pytest.raises(ValueError, match="at least one"):
        plot_radar_series(polar_ax, ["A", "B", "C"], [])
    with pytest.raises(ValueError, match="one value per metric"):
        plot_radar_series(polar_ax, ["A", "B", "C"], [{"values": [0.1, 0.2]}])
    plt.close(fig)


def test_errorbar_plot_helper_adds_errorbar_container():
    fig, ax = create_plot_figure_from_spec(make_figure_spec("Errorbar test", preset="single_column"))

    container = plot_errorbar_series(ax, [0, 1, 2], [1.0, 1.4, 1.2], [0.1, 0.2, 0.15], label="mean")

    assert container is not None
    assert len(ax.containers) == 1
    assert ax.containers[0].get_label() == "mean"
    plt.close(fig)


def test_spectrum_peak_annotation_adds_markers_and_labels():
    fig, ax = create_plot_figure_from_spec(make_figure_spec("Spectrum test", preset="single_column"))
    ax.set_ylim(0, 1)

    artists = annotate_spectrum_peaks(
        ax,
        [
            {"x": 20, "label": "(100)", "y": 0.7},
            (35, "(110)"),
        ],
        y_base=0.1,
    )

    assert len(artists) == 4
    assert len(ax.collections) == 2
    assert [text.get_text() for text in ax.texts] == ["(100)", "(110)"]
    plt.close(fig)


def test_spectrum_peak_annotation_rejects_invalid_peaks():
    fig, ax = create_plot_figure_from_spec(make_figure_spec("Spectrum test", preset="single_column"))

    with pytest.raises(ValueError, match="at least one"):
        annotate_spectrum_peaks(ax, [])
    with pytest.raises(ValueError, match="'x'"):
        annotate_spectrum_peaks(ax, [{"label": "missing"}])
    plt.close(fig)


def test_significance_annotation_draws_bracket_and_label():
    fig, ax = create_plot_figure_from_spec(make_figure_spec("Significance test", preset="single_column"))

    artists = annotate_significance(ax, 0, 1, 1.2, "p < 0.05", height=0.1)

    assert len(artists) == 2
    assert len(ax.lines) == 1
    assert ax.texts[0].get_text() == "p < 0.05"
    assert ax.lines[0].get_clip_on() is False
    plt.close(fig)


def test_significance_annotation_rejects_invalid_geometry():
    fig, ax = create_plot_figure_from_spec(make_figure_spec("Significance test", preset="single_column"))

    with pytest.raises(ValueError, match="x positions"):
        annotate_significance(ax, 1, 1, 1.2)
    with pytest.raises(ValueError, match="height"):
        annotate_significance(ax, 0, 1, 1.2, height=0)
    plt.close(fig)


def test_heatmap_matrix_helper_draws_labels_annotations_and_colorbar():
    fig, ax = create_plot_figure_from_spec(make_figure_spec("Heatmap test", preset="single_column"))

    artists = plot_heatmap_matrix(
        ax,
        [[0.1, 0.8], [0.6, 0.3]],
        xlabels=["A", "B"],
        ylabels=["S1", "S2"],
        annotate=True,
        colorbar_label="score",
    )

    assert len(ax.images) == 1
    assert len(ax.texts) == 4
    assert [tick.get_text() for tick in ax.get_xticklabels()] == ["A", "B"]
    assert [tick.get_text() for tick in ax.get_yticklabels()] == ["S1", "S2"]
    assert len(fig.axes) == 2
    assert len(artists) == 6
    plt.close(fig)


def test_heatmap_matrix_rejects_invalid_inputs():
    fig, ax = create_plot_figure_from_spec(make_figure_spec("Heatmap test", preset="single_column"))

    with pytest.raises(ValueError, match="2D"):
        plot_heatmap_matrix(ax, [1, 2, 3])
    with pytest.raises(ValueError, match="xlabels"):
        plot_heatmap_matrix(ax, [[1, 2]], xlabels=["A"])
    with pytest.raises(ValueError, match="ylabels"):
        plot_heatmap_matrix(ax, [[1, 2]], ylabels=["S1", "S2"])
    plt.close(fig)


def test_confidence_band_helper_adds_poly_collection():
    fig, ax = create_plot_figure_from_spec(make_figure_spec("Band test", preset="single_column"))

    band = plot_confidence_band(ax, [0, 1, 2], [0.8, 1.0, 0.9], [1.2, 1.4, 1.3], label="95% CI")

    assert band in ax.collections
    assert band.get_label() == "95% CI"
    plt.close(fig)


def test_confidence_band_rejects_invalid_bounds():
    fig, ax = create_plot_figure_from_spec(make_figure_spec("Band bounds", preset="single_column"))

    with pytest.raises(ValueError, match="matching shapes"):
        plot_confidence_band(ax, [0, 1], [0.8], [1.2, 1.4])
    with pytest.raises(ValueError, match="upper values"):
        plot_confidence_band(ax, [0, 1], [1.2, 1.4], [1.0, 1.3])
    plt.close(fig)


def test_axis_break_draws_two_marks_for_x_and_y_axes():
    fig, ax = create_plot_figure_from_spec(make_figure_spec("Axis break", preset="single_column"))

    x_marks = draw_axis_break(ax, (1, 0), axis="x")
    y_marks = draw_axis_break(ax, (0, 1), axis="y")

    assert len(x_marks) == 2
    assert len(y_marks) == 2
    assert len(ax.lines) == 4
    assert all(line.get_clip_on() is False for line in ax.lines)
    plt.close(fig)


def test_axis_break_rejects_invalid_axis_and_size():
    fig, ax = create_plot_figure_from_spec(make_figure_spec("Axis break", preset="single_column"))

    with pytest.raises(ValueError):
        draw_axis_break(ax, (1, 0), axis="z")
    with pytest.raises(ValueError):
        draw_axis_break(ax, (1, 0), size=0)
    with pytest.raises(ValueError):
        draw_axis_break(ax, (1, 0), gap=-1)
    plt.close(fig)


def test_color_contrast_helpers():
    assert hex_to_rgb("#fff") == (1.0, 1.0, 1.0)
    assert hex_to_rgb("#000000") == (0.0, 0.0, 0.0)
    assert relative_luminance("#000000") == 0.0
    assert contrast_ratio("#000000", "#ffffff") == pytest.approx(21.0)
    assert contrast_passes("#202124", "#ffffff") is True
    assert contrast_passes("#D9DEE5", "#ffffff") is False


def test_choose_text_color_selects_readable_dark_or_light_text():
    assert choose_text_color("#FFFFFF") == "#202124"
    assert choose_text_color("#202124") == "#FFFFFF"
    assert choose_text_color("#3B6FB6") == "#FFFFFF"
    assert choose_text_color("#E8F1FB") == "#202124"
    with pytest.raises(ValueError, match="threshold"):
        choose_text_color("#FFFFFF", threshold=0)


def test_curate_palette_filters_low_contrast_duplicates_and_fills_defaults():
    palette = curate_palette(
        ["#ffffff", "#fefefe", "#3B6FB6", "#3c70b7"],
        max_colors=3,
        background="#ffffff",
        min_contrast=2.0,
    )

    assert palette[0] == "#3B6FB6"
    assert len(palette) == 3
    assert "#FFFFFF" not in palette
    assert len(set(palette)) == len(palette)


def test_curate_palette_supports_dark_background_and_rejects_invalid_inputs():
    palette = curate_palette(["#ffffff", "#111111"], max_colors=1, background="#000000")

    assert palette == ("#FFFFFF",)
    with pytest.raises(ValueError, match="max_colors"):
        curate_palette(["#3B6FB6"], max_colors=0)
    with pytest.raises(ValueError, match="min_contrast"):
        curate_palette(["#3B6FB6"], min_contrast=0)
    with pytest.raises(ValueError, match="min_rgb_distance"):
        curate_palette(["#3B6FB6"], min_rgb_distance=-0.1)


def test_hex_to_rgb_rejects_invalid_colors():
    with pytest.raises(ValueError):
        hex_to_rgb("#12")
    with pytest.raises(ValueError):
        hex_to_rgb("#zzzzzz")


def test_network_diagram_helper_draws_nodes_and_edges():
    fig, ax = create_figure_from_spec(FigureSpec(title="network"))

    draw_network_diagram(
        ax,
        {"A": (1, 1), "B": (2, 1), "C": (1.5, 2)},
        [("A", "B"), ("A", "C")],
        node_labels={"A": "a"},
    )

    assert len(ax.patches) == 3
    assert len(ax.lines) == 2
    assert len(ax.texts) == 3
    plt.close(fig)


def test_network_diagram_rejects_unknown_edges():
    fig, ax = create_figure_from_spec(FigureSpec(title="network"))

    with pytest.raises(KeyError):
        draw_network_diagram(ax, {"A": (1, 1)}, [("A", "B")])
    plt.close(fig)


def test_networkx_graph_draws_directed_graph_with_positions():
    nx = pytest.importorskip("networkx")
    fig, ax = create_figure_from_spec(FigureSpec(title="networkx graph"))
    graph = nx.DiGraph()
    graph.add_node("source", label="S")
    graph.add_node("sink", label="T")
    graph.add_edge("source", "sink")

    artists = draw_networkx_graph(
        ax,
        graph,
        positions={"source": (0.0, 0.0), "sink": (1.0, 0.0)},
        bounds=(1.0, 1.0, 3.0, 1.5),
        node_color={"source": "#E8F1FB", "sink": "#E8F6F2"},
        node_labels={"sink": "Target"},
    )

    assert len(artists) == 5
    assert len(ax.patches) == 3
    assert [text.get_text() for text in ax.texts] == ["S", "Target"]
    plt.close(fig)


def test_networkx_graph_rejects_invalid_layout_and_missing_positions():
    nx = pytest.importorskip("networkx")
    fig, ax = create_figure_from_spec(FigureSpec(title="networkx validation"))
    graph = nx.Graph()
    graph.add_edge("A", "B")

    with pytest.raises(ValueError, match="layout"):
        draw_networkx_graph(ax, graph, layout="bad")
    with pytest.raises(KeyError, match="Missing positions"):
        draw_networkx_graph(ax, graph, positions={"A": (0.0, 0.0)})
    with pytest.raises(ValueError, match="bounds"):
        draw_networkx_graph(ax, graph, bounds=(0, 0, 0, 1))
    plt.close(fig)


def test_charge_carriers_draws_default_and_custom_markers():
    fig, ax = create_figure_from_spec(FigureSpec(title="charge carriers"))

    artists = draw_charge_carriers(
        ax,
        [
            {"position": (1.0, 1.0), "kind": "electron"},
            {"x": 1.35, "y": 1.0, "label": "h+", "color": "#202124"},
            (1.7, 1.0, "Na+"),
        ],
    )

    assert len(artists) == 6
    assert len(ax.patches) == 3
    assert [text.get_text() for text in ax.texts] == ["e-", "h+", "Na+"]
    assert ax.texts[1].get_color() == "#FFFFFF"
    plt.close(fig)


def test_charge_carriers_rejects_invalid_inputs():
    fig, ax = create_figure_from_spec(FigureSpec(title="charge carriers"))

    with pytest.raises(ValueError, match="at least one"):
        draw_charge_carriers(ax, [])
    with pytest.raises(ValueError, match="radius"):
        draw_charge_carriers(ax, [(1, 1, "e-")], radius=0)
    with pytest.raises(ValueError, match="linewidth"):
        draw_charge_carriers(ax, [(1, 1, "e-")], linewidth=-0.1)
    with pytest.raises(ValueError, match="tuples"):
        draw_charge_carriers(ax, [(1, 1)])
    with pytest.raises(ValueError, match="radius"):
        draw_charge_carriers(ax, [(1, 1, "e-", 0)])
    plt.close(fig)


def test_highlight_marker_draws_circle_label_and_connector():
    fig, ax = create_figure_from_spec(FigureSpec(title="highlight"))

    artists = draw_highlight_marker(
        ax,
        (1.0, 1.0),
        radius=0.2,
        label="site",
        label_xy=(1.55, 1.35),
        edgecolor="#D95F59",
    )

    assert len(artists) == 3
    assert len(ax.patches) == 2
    assert isinstance(ax.patches[0], Circle)
    assert ax.texts[0].get_text() == "site"
    assert ax.texts[0].get_bbox_patch() is not None
    plt.close(fig)


def test_highlight_marker_supports_ellipse_and_rejects_invalid_inputs():
    fig, ax = create_figure_from_spec(FigureSpec(title="highlight"))

    artists = draw_highlight_marker(ax, (1.0, 1.0), size=(0.5, 0.24), label="ROI", connector=False)

    assert len(artists) == 2
    assert len(ax.patches) == 1
    assert isinstance(ax.patches[0], Ellipse)
    assert ax.texts[0].get_text() == "ROI"
    with pytest.raises(ValueError, match="radius"):
        draw_highlight_marker(ax, (1.0, 1.0), radius=0)
    with pytest.raises(ValueError, match="size"):
        draw_highlight_marker(ax, (1.0, 1.0), size=(0.5, 0))
    with pytest.raises(ValueError, match="linewidth"):
        draw_highlight_marker(ax, (1.0, 1.0), linewidth=-0.1)
    plt.close(fig)


def test_legend_key_draws_patch_line_and_marker_entries():
    fig, ax = create_figure_from_spec(FigureSpec(title="legend"))

    artists = draw_legend_key(
        ax,
        (1, 1),
        [
            {"label": "region", "kind": "patch", "color": "#E8F1FB"},
            {"label": "response", "kind": "line", "color": "#7E6AAD"},
            {"label": "site", "kind": "marker", "color": "#3BA99C"},
        ],
        title="Key",
    )

    assert artists
    assert len(ax.patches) == 2
    assert len(ax.lines) == 1
    assert len(ax.collections) == 1
    assert len(ax.texts) == 4
    plt.close(fig)


def test_color_swatches_draw_horizontal_palette_with_labels():
    fig, ax = create_figure_from_spec(FigureSpec(title="swatches"))

    artists = draw_color_swatches(
        ax,
        (1.0, 1.2),
        ["#3B6FB6", "#D95F59", "#43A6C6"],
        labels=["blue", "red", "cyan"],
        title="Palette",
    )

    assert len(artists) == 7
    assert len(ax.patches) == 3
    assert [text.get_text() for text in ax.texts] == ["Palette", "blue", "red", "cyan"]
    plt.close(fig)


def test_color_swatches_support_vertical_layout_and_reject_invalid_inputs():
    fig, ax = create_figure_from_spec(FigureSpec(title="swatches"))

    artists = draw_color_swatches(ax, (1.0, 2.0), ["#3B6FB6", "#D95F59"], orientation="vertical")

    assert len(artists) == 2
    with pytest.raises(ValueError):
        draw_color_swatches(ax, (1, 1), [])
    with pytest.raises(ValueError):
        draw_color_swatches(ax, (1, 1), ["#3B6FB6"], swatch_size=(0, 1))
    with pytest.raises(ValueError):
        draw_color_swatches(ax, (1, 1), ["#3B6FB6"], gap=-0.1)
    with pytest.raises(ValueError):
        draw_color_swatches(ax, (1, 1), ["#3B6FB6"], orientation="diagonal")
    with pytest.raises(ValueError):
        draw_color_swatches(ax, (1, 1), ["#3B6FB6"], labels=["a", "b"])
    plt.close(fig)


def test_freeform_path_draws_bezier_shape_and_label():
    fig, ax = create_figure_from_spec(FigureSpec(title="freeform"))

    artists = draw_freeform_path(
        ax,
        [
            ("M", 1.0, 1.0),
            ("C", 1.15, 1.55, 1.85, 1.55, 2.0, 1.0),
            {"cmd": "L", "xy": (1.82, 0.72)},
            {"cmd": "Q", "points": [(1.45, 0.45), (1.0, 0.72)]},
        ],
        facecolor="#E8F6F2",
        edgecolor="#3BA99C",
        label="shape",
    )

    path = ax.patches[0].get_path()
    assert len(artists) == 2
    assert path.codes[-1] == path.CLOSEPOLY
    assert path.CURVE4 in path.codes
    assert path.CURVE3 in path.codes
    assert ax.texts[0].get_text() == "shape"
    plt.close(fig)


def test_freeform_path_supports_open_paths_and_rejects_invalid_inputs():
    fig, ax = create_figure_from_spec(FigureSpec(title="freeform"))

    artists = draw_freeform_path(ax, [("M", 0, 0), ("L", 1, 0), ("L", 1, 1)], closed=False)

    assert len(artists) == 1
    assert ax.patches[0].get_facecolor()[3] == 0
    with pytest.raises(ValueError, match="at least one"):
        draw_freeform_path(ax, [])
    with pytest.raises(ValueError, match="must start"):
        draw_freeform_path(ax, [("L", 0, 0)])
    with pytest.raises(ValueError, match="invalid C"):
        draw_freeform_path(ax, [("M", 0, 0), ("C", 1, 1)])
    with pytest.raises(ValueError, match="linewidth"):
        draw_freeform_path(ax, [("M", 0, 0), ("L", 1, 1)], linewidth=-0.1)
    plt.close(fig)


def test_numbered_markers_draw_default_and_custom_labels():
    fig, ax = create_figure_from_spec(FigureSpec(title="markers"))

    artists = draw_numbered_markers(ax, [(1.0, 1.0), (1.5, 1.2)])
    custom = draw_numbered_markers(ax, [(2.0, 1.0), (2.5, 1.2)], labels=["A", "B"], facecolor="#D95F59")

    assert len(artists) == 4
    assert len(custom) == 4
    assert len(ax.patches) == 4
    assert [text.get_text() for text in ax.texts] == ["1", "2", "A", "B"]
    plt.close(fig)


def test_numbered_markers_reject_invalid_inputs():
    fig, ax = create_figure_from_spec(FigureSpec(title="markers"))

    with pytest.raises(ValueError):
        draw_numbered_markers(ax, [])
    with pytest.raises(ValueError):
        draw_numbered_markers(ax, [(1, 1)], radius=0)
    with pytest.raises(ValueError):
        draw_numbered_markers(ax, [(1, 1)], labels=["A", "B"])
    plt.close(fig)


def test_legend_key_rejects_unknown_entry_kind():
    fig, ax = create_figure_from_spec(FigureSpec(title="legend"))

    with pytest.raises(ValueError):
        draw_legend_key(ax, (1, 1), [{"label": "bad", "kind": "unknown"}])
    plt.close(fig)


def test_reference_rect_guides_draws_labeled_boxes():
    fig, ax = create_figure_from_spec(FigureSpec(title="reference guides"))

    artists = draw_reference_rect_guides(
        ax,
        {
            "content_bbox": (0.5, 0.75, 2.0, 1.2),
            "column_band_1": (3.0, 0.5, 1.0, 2.0),
        },
    )

    assert len(artists) == 2
    assert len(ax.patches) == 2
    assert [text.get_text() for text in ax.texts] == ["content bbox", "column band 1"]
    plt.close(fig)


def test_reference_rect_guides_supports_hidden_labels_and_rejects_invalid_inputs():
    fig, ax = create_figure_from_spec(FigureSpec(title="reference guides"))

    artists = draw_reference_rect_guides(ax, {"roi": (1.0, 1.0, 1.5, 0.8)}, show_labels=False)

    assert len(artists) == 1
    assert len(ax.texts) == 0
    with pytest.raises(ValueError, match="width and height"):
        draw_reference_rect_guides(ax, {"bad": (1.0, 1.0, -1.0, 0.8)})
    with pytest.raises(ValueError, match="alpha"):
        draw_reference_rect_guides(ax, {"bad": (1.0, 1.0, 1.0, 0.8)}, alpha=1.5)
    with pytest.raises(ValueError, match="linewidth"):
        draw_reference_rect_guides(ax, {"bad": (1.0, 1.0, 1.0, 0.8)}, linewidth=0)
    plt.close(fig)


def test_inspect_text_layout_passes_for_separated_labels():
    fig, ax = create_figure_from_spec(FigureSpec(title="text layout", width=3.0, height=2.0))

    draw_text_label(ax, (1.0, 1.0), "left", fontsize=8)
    draw_text_label(ax, (8.0, 5.0), "right", fontsize=8)

    check = inspect_text_layout(fig)

    assert check.ok
    assert check.text_count == 2
    assert check.overlap_count == 0
    assert check.clipped_text_count == 0
    plt.close(fig)


def test_inspect_text_layout_reports_overlapping_labels():
    fig, ax = create_figure_from_spec(FigureSpec(title="text layout", width=3.0, height=2.0))

    draw_text_label(ax, (5.0, 3.0), "Alpha label", fontsize=10)
    draw_text_label(ax, (5.02, 3.0), "Beta label", fontsize=10)

    check = inspect_text_layout(fig)

    assert not check.ok
    assert check.overlap_count >= 1
    assert any(overlap.first == "Alpha label" and overlap.second == "Beta label" for overlap in check.overlaps)
    assert check.overlaps[0].overlap_area_px2 > 0
    plt.close(fig)


def test_inspect_text_layout_reports_clipped_text_and_supports_ignores():
    fig, ax = create_figure_from_spec(FigureSpec(title="text layout", width=3.0, height=2.0))

    draw_text_label(ax, (-0.7, 3.0), "outside", fontsize=10)
    draw_text_label(ax, (5.0, 3.0), "inside", fontsize=10)

    check = inspect_text_layout(fig)
    ignored = inspect_text_layout(fig, ignore_texts=("outside",))

    assert not check.ok
    assert "outside" in check.clipped_texts
    assert ignored.ok
    assert ignored.text_count == 1
    plt.close(fig)


def test_inspect_text_layout_rejects_negative_gap():
    fig, _ = create_figure_from_spec(FigureSpec(title="text layout"))

    with pytest.raises(ValueError, match="min_gap_px"):
        inspect_text_layout(fig, min_gap_px=-1)
    plt.close(fig)
