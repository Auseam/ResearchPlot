import sci_plot_framework as spf
import research_plot


def test_public_api_exports_core_helpers():
    expected = {
        "FigureSpec",
        "PanelLayoutSpec",
        "PanelRegion",
        "FigureStyle",
        "ExportProfile",
        "TextLayoutCheck",
        "TextOverlap",
        "EXPORT_PROFILES",
        "SUPPORTED_EXPORT_FORMATS",
        "make_figure_spec",
        "build_panel_layout",
        "draw_panel_layout",
        "get_panel_region",
        "panel_region_to_figure_bounds",
        "create_panel_axes",
        "normalize_export_formats",
        "describe_figure_spec",
        "figure_export_paths",
        "annotate_significance",
        "annotate_spectrum_peaks",
        "add_reference_image",
        "add_trace_grid",
        "draw_arrow",
        "draw_axis_break",
        "draw_box",
        "draw_charge_carriers",
        "draw_colorbar",
        "draw_color_swatches",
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
        "draw_liquid_droplet",
        "draw_process_diagram",
        "draw_reference_rect_guides",
        "draw_reaction_scheme",
        "draw_reaction_vessel",
        "draw_network_diagram",
        "draw_networkx_graph",
        "draw_numbered_markers",
        "draw_panel_grid",
        "draw_particle_cluster",
        "draw_particle_lattice",
        "draw_phase_regions",
        "draw_porous_layer",
        "draw_rough_surface",
        "draw_sample_series",
        "draw_legend_key",
        "draw_material_flake",
        "draw_mechanism_cycle",
        "draw_span_annotations",
        "draw_text_label",
        "draw_timeline",
        "draw_vector_field",
        "draw_wavy_arrow",
        "draw_zoom_inset",
        "get_export_profile",
        "list_export_profiles",
        "list_figure_presets",
        "save_figure",
        "style_data_axes",
        "plot_line_series",
        "plot_radar_series",
        "plot_box_series",
        "plot_confidence_band",
        "plot_errorbar_series",
        "plot_grouped_bar_series",
        "plot_heatmap_matrix",
        "plot_histogram_series",
        "plot_stacked_bar_series",
        "plot_violin_series",
        "contrast_ratio",
        "contrast_passes",
        "choose_text_color",
        "curate_palette",
        "inspect_text_layout",
    }

    assert expected.issubset(set(spf.__all__))
    for name in expected:
        assert hasattr(spf, name)


def test_module_version_is_defined():
    assert spf.__version__ == "0.1.0"


def test_task_workflow_public_api_is_available():
    assert research_plot.__version__ == "0.3.0"
    for name in ["FidelityMode", "TaskSpec", "load_task", "run_task"]:
        assert hasattr(research_plot, name)
