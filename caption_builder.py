"""Schema-safe Ideogram 4 JSON caption construction."""

from __future__ import annotations

import json
from typing import Any, Literal

CANVAS_W = 1024
CANVAS_H = 1024

CaptionMode = Literal["photo", "non_photo"]


def _clamp_bbox_coord(value: int) -> int:
    return max(0, min(1000, value))


def pixel_box_to_ideogram_bbox(
    box: dict[str, Any],
    canvas_w: int = CANVAS_W,
    canvas_h: int = CANVAS_H,
) -> list[int]:
    return [
        _clamp_bbox_coord(round(box["ymin"] / canvas_h * 1000)),
        _clamp_bbox_coord(round(box["xmin"] / canvas_w * 1000)),
        _clamp_bbox_coord(round(box["ymax"] / canvas_h * 1000)),
        _clamp_bbox_coord(round(box["xmax"] / canvas_w * 1000)),
    ]


def ideogram_bbox_to_pixel_box(
    bbox: list[int],
    canvas_w: int = CANVAS_W,
    canvas_h: int = CANVAS_H,
    label: str = "obj",
) -> dict[str, Any]:
    ymin, xmin, ymax, xmax = bbox
    return {
        "xmin": round(xmin / 1000 * canvas_w),
        "ymin": round(ymin / 1000 * canvas_h),
        "xmax": round(xmax / 1000 * canvas_w),
        "ymax": round(ymax / 1000 * canvas_h),
        "label": label,
    }


def parse_palette(text: str, max_colors: int = 16) -> list[str]:
    if not text or not text.strip():
        return []
    colors: list[str] = []
    for part in text.split(","):
        color = part.strip().upper()
        if not color:
            continue
        if not color.startswith("#"):
            color = f"#{color}"
        if len(color) == 4:
            color = f"#{color[1]}{color[1]}{color[2]}{color[2]}{color[3]}{color[3]}"
        if len(color) != 7:
            continue
        colors.append(color)
        if len(colors) >= max_colors:
            break
    return colors


def build_ordered_element(
    elem_type: str,
    desc: str,
    bbox: list[int] | None = None,
    text: str | None = None,
    colors: list[str] | None = None,
) -> dict[str, Any]:
    elem: dict[str, Any] = {}
    elem["type"] = elem_type
    if bbox is not None:
        elem["bbox"] = bbox
    if elem_type == "text":
        elem["text"] = text or ""
        elem["desc"] = desc
    else:
        elem["desc"] = desc
    if colors:
        elem["color_palette"] = colors[:5]
    return elem


def build_style_description(
    mode: CaptionMode,
    aesthetics: str,
    lighting: str,
    medium: str,
    photo: str = "",
    art_style: str = "",
    global_palette: list[str] | None = None,
) -> dict[str, Any]:
    style: dict[str, Any] = {}
    style["aesthetics"] = aesthetics
    style["lighting"] = lighting
    if mode == "photo":
        style["photo"] = photo
        style["medium"] = medium
    else:
        style["medium"] = medium
        style["art_style"] = art_style
    if global_palette:
        style["color_palette"] = global_palette[:16]
    return style


def build_bbox_caption(
    high_level: str,
    background: str,
    mode: CaptionMode,
    aesthetics: str,
    lighting: str,
    medium: str,
    photo: str,
    art_style: str,
    global_palette_text: str,
    boxes: list[dict[str, Any]],
    box_rows: list[list[Any]],
    canvas_w: int = CANVAS_W,
    canvas_h: int = CANVAS_H,
) -> dict[str, Any]:
    global_palette = parse_palette(global_palette_text)
    style = build_style_description(
        mode=mode,
        aesthetics=aesthetics,
        lighting=lighting,
        medium=medium,
        photo=photo,
        art_style=art_style,
        global_palette=global_palette or None,
    )

    elements: list[dict[str, Any]] = []
    for box, row in zip(boxes, box_rows, strict=False):
        elem_type = str(row[1] if len(row) > 1 else box.get("label", "obj")).strip().lower()
        if elem_type not in ("obj", "text"):
            elem_type = "obj"
        text_val = str(row[2] if len(row) > 2 else "").strip()
        desc = str(row[3] if len(row) > 3 else "").strip()
        colors_text = str(row[4] if len(row) > 4 else "").strip()
        colors = parse_palette(colors_text, max_colors=5) or None

        bbox = pixel_box_to_ideogram_bbox(box, canvas_w, canvas_h)
        elements.append(
            build_ordered_element(
                elem_type=elem_type,
                desc=desc,
                bbox=bbox,
                text=text_val if elem_type == "text" else None,
                colors=colors,
            )
        )

    return {
        "high_level_description": high_level,
        "style_description": style,
        "compositional_deconstruction": {
            "background": background,
            "elements": elements,
        },
    }


def caption_to_pretty_json(caption: dict[str, Any]) -> str:
    return json.dumps(caption, indent=2, ensure_ascii=False)


def extract_ui_from_caption(
    caption: dict[str, Any],
    canvas_w: int = CANVAS_W,
    canvas_h: int = CANVAS_H,
) -> dict[str, Any]:
    """Extract Tab 2 UI fields from a caption dict."""
    high_level = caption.get("high_level_description", "")
    style = caption.get("style_description", {})
    comp = caption.get("compositional_deconstruction", {})
    background = comp.get("background", "")
    elements = comp.get("elements", [])

    mode: CaptionMode = "photo" if "photo" in style else "non_photo"
    aesthetics = style.get("aesthetics", "")
    lighting = style.get("lighting", "")
    medium = style.get("medium", "")
    photo = style.get("photo", "")
    art_style = style.get("art_style", "")
    palette = style.get("color_palette", [])
    global_palette_text = ", ".join(palette) if palette else ""

    boxes: list[dict[str, Any]] = []
    rows: list[list[Any]] = []
    for i, elem in enumerate(elements):
        elem_type = elem.get("type", "obj")
        bbox = elem.get("bbox")
        if bbox and len(bbox) == 4:
            boxes.append(ideogram_bbox_to_pixel_box(bbox, canvas_w, canvas_h, label=elem_type))
        desc = elem.get("desc", "")
        text_val = elem.get("text", "")
        elem_palette = elem.get("color_palette", [])
        colors_text = ", ".join(elem_palette) if elem_palette else ""
        rows.append([i, elem_type, text_val, desc, colors_text])

    return {
        "high_level": high_level,
        "background": background,
        "mode": mode,
        "aesthetics": aesthetics,
        "lighting": lighting,
        "medium": medium,
        "photo": photo,
        "art_style": art_style,
        "global_palette_text": global_palette_text,
        "boxes": boxes,
        "rows": rows,
    }


def normalize_box_rows(box_rows: Any) -> list[list[Any]]:
    """Convert Gradio DataFrame / list inputs into list-of-lists."""
    if box_rows is None:
        return []
    # Gradio 6 passes pandas DataFrame for gr.Dataframe inputs.
    if hasattr(box_rows, "empty"):
        if box_rows.empty:
            return []
        return box_rows.values.tolist()
    if isinstance(box_rows, list):
        return box_rows
    return []


def _row_values(row: Any) -> list[Any]:
    if hasattr(row, "tolist"):
        return row.tolist()
    return list(row)


def sync_dataframe_from_boxes(
    boxes: list[dict[str, Any]],
    existing_rows: Any = None,
) -> list[list[Any]]:
    existing_rows = normalize_box_rows(existing_rows)
    rows: list[list[Any]] = []
    for i, box in enumerate(boxes):
        label = str(box.get("label", "obj")).lower()
        if label not in ("obj", "text"):
            label = "obj"
        if i < len(existing_rows):
            old = _row_values(existing_rows[i])
            rows.append([
                i,
                str(old[1]) if len(old) > 1 and str(old[1]).strip() else label,
                str(old[2]) if len(old) > 2 else "",
                str(old[3]) if len(old) > 3 else "",
                str(old[4]) if len(old) > 4 else "",
            ])
        else:
            rows.append([i, label, "", "", ""])
    return rows
