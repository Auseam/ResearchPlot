"""Human-readable review images for reference-based redraw tasks."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageOps


def _crop(image: Image.Image, value: Any) -> Image.Image:
    if value is None:
        return image.copy()
    if not isinstance(value, list) or len(value) != 4:
        raise ValueError("Review crop must be a four-item pixel box")
    box = tuple(int(item) for item in value)
    left, top, right, bottom = box
    if left < 0 or top < 0 or right > image.width or bottom > image.height:
        raise ValueError(f"Review crop is outside image bounds: {box}")
    if right <= left or bottom <= top:
        raise ValueError(f"Review crop has no area: {box}")
    return image.crop(box)


def _fit_panel(image: Image.Image, size: tuple[int, int]) -> Image.Image:
    converted = image.convert("RGB")
    fitted = ImageOps.contain(converted, size, method=Image.Resampling.LANCZOS)
    panel = Image.new("RGB", size, "white")
    offset = ((size[0] - fitted.width) // 2, (size[1] - fitted.height) // 2)
    panel.paste(fitted, offset)
    return panel


def _registered_similarity(
    reference: Image.Image,
    redraw: Image.Image,
    *,
    dark_threshold: int,
) -> dict[str, float | int | list[int] | str]:
    reference_gray = np.asarray(reference.convert("L"), dtype=np.int16)
    redraw_gray = np.asarray(redraw.convert("L"), dtype=np.int16)
    absolute_difference = np.abs(reference_gray - redraw_gray)
    dark_disagreement = (reference_gray < dark_threshold) != (redraw_gray < dark_threshold)
    dark_union = (reference_gray < dark_threshold) | (redraw_gray < dark_threshold)
    return {
        "comparison_size": [reference.width, reference.height],
        "grayscale_mae": float(np.mean(absolute_difference)),
        "dark_threshold": dark_threshold,
        "dark_pixel_disagreement": float(np.mean(dark_disagreement)),
        "foreground_mismatch_fraction": float(np.sum(dark_disagreement) / max(int(np.sum(dark_union)), 1)),
        "scope": "Registered review crops; includes source noise, text, ticks, and line-style phase.",
    }


def create_review_images(
    reference_path: str | Path | None,
    redraw_path: str | Path,
    output_dir: str | Path,
    review_config: dict[str, Any] | None = None,
) -> tuple[Path, ...]:
    """Create side-by-side and approximate overlay review images."""

    config = review_config or {}
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    with Image.open(redraw_path) as redraw_source:
        redraw = _crop(redraw_source, config.get("redraw_crop"))

        if reference_path is None:
            target = output_path / "review_redraw.png"
            redraw.convert("RGB").save(target, format="PNG")
            return (target,)

        with Image.open(reference_path) as reference_source:
            reference = _crop(reference_source, config.get("reference_crop"))
            panel_size = (1000, 760)
            label_height = 54
            left_panel = _fit_panel(reference, panel_size)
            right_panel = _fit_panel(redraw, panel_size)

            sheet = Image.new("RGB", (panel_size[0] * 2, panel_size[1] + label_height), "white")
            sheet.paste(left_panel, (0, label_height))
            sheet.paste(right_panel, (panel_size[0], label_height))
            draw = ImageDraw.Draw(sheet)
            draw.text((24, 18), "REFERENCE", fill="black")
            draw.text((panel_size[0] + 24, 18), "REDRAW", fill="black")
            side_by_side_path = output_path / "review_side_by_side.png"
            sheet.save(side_by_side_path, format="PNG")

            overlay_reference = _crop(
                reference_source,
                config.get("overlay_reference_crop", config.get("reference_crop")),
            )
            overlay_redraw = _crop(
                redraw_source,
                config.get("overlay_redraw_crop", config.get("redraw_crop")),
            )
            overlay_size = (1200, 900)
            has_registered_crops = bool(
                config.get("overlay_reference_crop")
                and config.get("overlay_redraw_crop")
            )
            if has_registered_crops:
                scale = 1200 / max(overlay_reference.size)
                overlay_size = (max(1, round(overlay_reference.width * scale)), max(1, round(overlay_reference.height * scale)))
                reference_panel = overlay_reference.convert("RGB").resize(
                    overlay_size,
                    resample=Image.Resampling.LANCZOS,
                )
                redraw_panel = overlay_redraw.convert("RGB").resize(
                    overlay_size,
                    resample=Image.Resampling.LANCZOS,
                )
            else:
                reference_panel = _fit_panel(overlay_reference, overlay_size)
                redraw_panel = _fit_panel(overlay_redraw, overlay_size)
            alpha = float(config.get("overlay_reference_alpha", 0.42))
            alpha = min(max(alpha, 0.0), 1.0)
            overlay = Image.blend(redraw_panel, reference_panel, alpha)
            overlay_path = output_path / "review_overlay_approximate.png"
            overlay.save(overlay_path, format="PNG")
            extra_outputs = []
            regions = config.get("regions", [])
            if regions:
                if not has_registered_crops:
                    raise ValueError("Local review regions require registered reference and redraw crops")
                rx0, ry0, rx1, ry1 = config["overlay_reference_crop"]
                dx0, dy0, dx1, dy1 = config["overlay_redraw_crop"]
                details = Image.new("RGB", (1600, 440 * len(regions)), "white")
                labels = ImageDraw.Draw(details)
                for index, region in enumerate(regions):
                    box = region["box"]
                    mapped = [
                        round(dx0 + (box[0]-rx0)*(dx1-dx0)/(rx1-rx0)),
                        round(dy0 + (box[1]-ry0)*(dy1-dy0)/(ry1-ry0)),
                        round(dx0 + (box[2]-rx0)*(dx1-dx0)/(rx1-rx0)),
                        round(dy0 + (box[3]-ry0)*(dy1-dy0)/(ry1-ry0)),
                    ]
                    reference_region = _crop(reference_source, box)
                    redraw_region = _crop(redraw_source, mapped)
                    details.paste(_fit_panel(reference_region, (780, 380)), (10, index*440 + 45))
                    details.paste(_fit_panel(redraw_region, (780, 380)), (810, index*440 + 45))
                    labels.text((24, index*440 + 15), f"REFERENCE - {region['name']}", fill="black")
                    labels.text((824, index*440 + 15), f"REDRAW - {region['name']}", fill="black")
                details_path = output_path / "review_details.png"
                details.save(details_path, format="PNG")
                extra_outputs.append(details_path)

            if has_registered_crops:
                dark_threshold = int(config.get("dark_pixel_threshold", 210))
                dark_threshold = min(max(dark_threshold, 0), 255)
                metrics = _registered_similarity(
                    reference_panel,
                    redraw_panel,
                    dark_threshold=dark_threshold,
                )
                metrics_path = output_path / "review_metrics.json"
                metrics_path.write_text(
                    json.dumps(metrics, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8",
                )
                return side_by_side_path, overlay_path, *extra_outputs, metrics_path

    return side_by_side_path, overlay_path
