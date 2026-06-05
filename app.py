"""ComposePad — local Ideogram 4 Gradio studio."""

from __future__ import annotations

import json
import os
from pathlib import Path

import gradio as gr
from brand import APP_DESCRIPTION, APP_NAME, APP_TAGLINE, APP_TITLE
from gradio_image_annotation import image_annotator
from ideogram4 import PRESETS

from caption_builder import (
    CANVAS_H,
    CANVAS_W,
    build_bbox_caption,
    caption_to_pretty_json,
    extract_ui_from_caption,
    normalize_box_rows,
    sync_dataframe_from_boxes,
)
from caption_templates import template_names, template_to_json
from inference import (
    generate,
    get_device_info,
    get_model_dir,
    get_pipeline,
    parse_caption_json,
    verify_caption,
    verify_caption_json,
)

ASSETS_DIR = Path(__file__).parent / "assets"
BLANK_CANVAS = str(ASSETS_DIR / "blank_1024.png")
PRESET_NAMES = sorted(PRESETS.keys())


def _blank_annotation() -> dict:
    return {"image": BLANK_CANVAS, "boxes": []}


def load_example(name: str) -> str:
    if not name:
        return ""
    return template_to_json(name, pretty=True)


def format_json(caption_json: str) -> str:
    parsed = parse_caption_json(caption_json)
    return json.dumps(parsed, indent=2, ensure_ascii=False)


def validate_json_prompt(caption_json: str) -> str:
    if not caption_json.strip():
        return "Caption is empty."
    try:
        json.loads(caption_json)
    except json.JSONDecodeError as exc:
        return f"Invalid JSON: {exc}"
    issues = verify_caption_json(caption_json)
    if issues:
        return "Validation failed:\n" + "\n".join(f"  - {i}" for i in issues)
    return "Validation passed — caption is ready for generation."


def tab1_generate(
    caption_json: str,
    width: int,
    height: int,
    preset: str,
    seed: int,
    random_seed: bool,
    progress: gr.Progress = gr.Progress(),
):
    caption = parse_caption_json(caption_json)
    actual_seed = None if random_seed else seed
    image = generate(caption, width, height, preset, actual_seed, progress)
    return image, validate_json_prompt(caption_json)


def on_canvas_change(annotation: dict | None, existing_rows: list | None) -> list:
    if annotation is None:
        return []
    boxes = annotation.get("boxes") or []
    return sync_dataframe_from_boxes(boxes, existing_rows)


def build_caption_from_ui(
    high_level: str,
    background: str,
    mode: str,
    aesthetics: str,
    lighting: str,
    medium: str,
    photo: str,
    art_style: str,
    global_palette: str,
    annotation: dict | None,
    box_rows: list | None,
) -> dict:
    if annotation is None:
        boxes = []
    else:
        boxes = annotation.get("boxes") or []
    rows = normalize_box_rows(box_rows)

    for row in rows:
        elem_type = str(row[1] if len(row) > 1 else "obj").strip().lower()
        if elem_type == "text":
            text_val = str(row[2] if len(row) > 2 else "").strip()
            if not text_val:
                raise gr.Error("Text elements require a non-empty 'text' value.")

    return build_bbox_caption(
        high_level=high_level,
        background=background,
        mode="photo" if mode == "Photo" else "non_photo",
        aesthetics=aesthetics,
        lighting=lighting,
        medium=medium,
        photo=photo,
        art_style=art_style,
        global_palette_text=global_palette,
        boxes=boxes,
        box_rows=rows,
    )


def tab2_preview(
    high_level: str,
    background: str,
    mode: str,
    aesthetics: str,
    lighting: str,
    medium: str,
    photo: str,
    art_style: str,
    global_palette: str,
    annotation: dict | None,
    box_rows: list | None,
) -> str:
    caption = build_caption_from_ui(
        high_level, background, mode, aesthetics, lighting, medium,
        photo, art_style, global_palette, annotation, box_rows,
    )
    return caption_to_pretty_json(caption)


def tab2_export(
    high_level: str,
    background: str,
    mode: str,
    aesthetics: str,
    lighting: str,
    medium: str,
    photo: str,
    art_style: str,
    global_palette: str,
    annotation: dict | None,
    box_rows: list | None,
) -> str:
    return tab2_preview(
        high_level, background, mode, aesthetics, lighting, medium,
        photo, art_style, global_palette, annotation, box_rows,
    )


def tab2_generate(
    high_level: str,
    background: str,
    mode: str,
    aesthetics: str,
    lighting: str,
    medium: str,
    photo: str,
    art_style: str,
    global_palette: str,
    annotation: dict | None,
    box_rows: list | None,
    width: int,
    height: int,
    preset: str,
    seed: int,
    random_seed: bool,
    progress: gr.Progress = gr.Progress(),
):
    caption = build_caption_from_ui(
        high_level, background, mode, aesthetics, lighting, medium,
        photo, art_style, global_palette, annotation, box_rows,
    )
    actual_seed = None if random_seed else seed
    image = generate(caption, width, height, preset, actual_seed, progress)
    preview = caption_to_pretty_json(caption)
    return image, preview


def tab2_import_json(caption_json: str) -> tuple:
    caption = parse_caption_json(caption_json)
    ui = extract_ui_from_caption(caption, CANVAS_W, CANVAS_H)
    annotation = {"image": BLANK_CANVAS, "boxes": ui["boxes"]}
    mode_label = "Photo" if ui["mode"] == "photo" else "Non-photo"
    preview = caption_to_pretty_json(caption)
    return (
        ui["high_level"],
        ui["background"],
        mode_label,
        ui["aesthetics"],
        ui["lighting"],
        ui["medium"],
        ui["photo"],
        ui["art_style"],
        ui["global_palette_text"],
        annotation,
        ui["rows"],
        preview,
    )


def toggle_style_fields(mode: str):
    is_photo = mode == "Photo"
    return (
        gr.update(visible=is_photo),
        gr.update(visible=not is_photo),
    )


def build_ui() -> gr.Blocks:
    device_info = get_device_info() or "Will detect on first generation"

    with gr.Blocks(title=APP_TITLE) as demo:
        gr.Markdown(
            f"# {APP_NAME}\n"
            f"*{APP_TAGLINE}*\n\n"
            f"{APP_DESCRIPTION}\n\n"
            "Bounding boxes use normalized 0–1000 coordinates `[y_min, x_min, y_max, x_max]`."
        )

        with gr.Accordion("Generation Settings", open=True):
            with gr.Row():
                width = gr.Slider(256, 2048, value=1024, step=16, label="Width")
                height = gr.Slider(256, 2048, value=1024, step=16, label="Height")
                preset = gr.Dropdown(PRESET_NAMES, value="V4_QUALITY_48", label="Sampler preset")
            with gr.Row():
                seed = gr.Number(value=0, label="Seed", precision=0)
                random_seed = gr.Checkbox(label="Random seed", value=False)
                device_box = gr.Textbox(value=device_info, label="Device", interactive=False)
                model_dir_box = gr.Textbox(
                    value=get_model_dir(), label="Model cache", interactive=False
                )

        with gr.Tabs():
            with gr.Tab("Prompt Editor"):
                with gr.Row():
                    example_dd = gr.Dropdown(
                        choices=[""] + template_names(),
                        value="",
                        label="Load example",
                    )
                    format_btn = gr.Button("Format JSON")
                    validate_btn = gr.Button("Validate")
                    gen_btn = gr.Button("Generate", variant="primary")

                caption_json = gr.Textbox(
                    label="JSON Caption",
                    lines=20,
                    max_lines=40,
                    placeholder='{"high_level_description": "...", ...}',
                )
                verifier_out = gr.Textbox(label="Verifier output", lines=4, interactive=False)
                tab1_image = gr.Image(label="Output", type="pil")

                example_dd.change(load_example, example_dd, caption_json)
                format_btn.click(format_json, caption_json, caption_json)
                validate_btn.click(validate_json_prompt, caption_json, verifier_out)
                gen_btn.click(
                    tab1_generate,
                    [caption_json, width, height, preset, seed, random_seed],
                    [tab1_image, verifier_out],
                )

            with gr.Tab("Layout Canvas"):
                gr.Markdown(
                    f"Draw boxes on the {CANVAS_W}×{CANVAS_H} canvas. "
                    "Coordinates are converted to Ideogram's 0–1000 normalized space. "
                    "Output resolution is controlled by the global width/height sliders above."
                )

                with gr.Row():
                    with gr.Column(scale=2):
                        canvas = image_annotator(
                            value=_blank_annotation(),
                            label_list=["obj", "text"],
                            width=CANVAS_W,
                            height=CANVAS_H,
                            sources=[],
                        )
                    with gr.Column(scale=1):
                        high_level = gr.Textbox(
                            label="Scene summary (high_level_description)",
                            lines=2,
                        )
                        background = gr.Textbox(
                            label="Background description",
                            lines=3,
                        )
                        caption_mode = gr.Radio(
                            ["Photo", "Non-photo"],
                            value="Non-photo",
                            label="Caption mode",
                        )
                        aesthetics = gr.Textbox(label="Aesthetics")
                        lighting = gr.Textbox(label="Lighting")
                        medium = gr.Textbox(
                            label="Medium",
                            value="graphic_design",
                        )
                        photo_field = gr.Textbox(
                            label="Photo (camera/lens)",
                            visible=False,
                        )
                        art_style_field = gr.Textbox(
                            label="Art style",
                            value="flat vector illustration",
                        )
                        global_palette = gr.Textbox(
                            label="Global color palette (#RRGGBB, comma-separated)",
                            placeholder="#1E73BE, #FDFDFD, #C82A2A",
                        )

                box_rows = gr.Dataframe(
                    headers=["index", "type", "text", "description", "colors"],
                    datatype=["number", "str", "str", "str", "str"],
                    label="Per-box prompts",
                    interactive=True,
                    row_count=(0, "dynamic"),
                )

                with gr.Row():
                    import_json = gr.Textbox(
                        label="Import JSON",
                        lines=4,
                        placeholder="Paste a full JSON caption to import...",
                    )
                    import_btn = gr.Button("Import JSON")

                with gr.Row():
                    export_btn = gr.Button("Export JSON")
                    preview_btn = gr.Button("Preview Caption")
                    tab2_gen_btn = gr.Button("Generate", variant="primary")

                with gr.Accordion("Caption preview", open=False):
                    preview_json = gr.Textbox(label="Preview JSON", lines=16, interactive=False)

                tab2_image = gr.Image(label="Output", type="pil")

                caption_mode.change(
                    toggle_style_fields,
                    caption_mode,
                    [photo_field, art_style_field],
                )
                canvas.change(on_canvas_change, [canvas, box_rows], box_rows)

                import_btn.click(
                    tab2_import_json,
                    import_json,
                    [
                        high_level, background, caption_mode, aesthetics, lighting,
                        medium, photo_field, art_style_field, global_palette,
                        canvas, box_rows, preview_json,
                    ],
                )
                export_btn.click(
                    tab2_export,
                    [
                        high_level, background, caption_mode, aesthetics, lighting,
                        medium, photo_field, art_style_field, global_palette,
                        canvas, box_rows,
                    ],
                    preview_json,
                )
                preview_btn.click(
                    tab2_preview,
                    [
                        high_level, background, caption_mode, aesthetics, lighting,
                        medium, photo_field, art_style_field, global_palette,
                        canvas, box_rows,
                    ],
                    preview_json,
                )
                tab2_gen_btn.click(
                    tab2_generate,
                    [
                        high_level, background, caption_mode, aesthetics, lighting,
                        medium, photo_field, art_style_field, global_palette,
                        canvas, box_rows, width, height, preset, seed, random_seed,
                    ],
                    [tab2_image, preview_json],
                )

        gr.Markdown(
            "**Keyboard shortcuts (bbox canvas):** C = create, D = drag, E = edit box, "
            "Delete = remove, Space = reset view"
        )

    return demo


def main() -> None:
    try:
        get_pipeline()
    except Exception as exc:
        print(
            f"WARNING: Model preload failed: {exc}. "
            "Accept the HF gate at huggingface.co/ideogram-ai/ideogram-4-fp8 "
            "and run `hf auth login`."
        )
    demo = build_ui()
    demo.launch(
        theme=gr.themes.Soft(),
        server_name=os.environ.get("GRADIO_SERVER_NAME", "127.0.0.1"),
        server_port=int(os.environ.get("GRADIO_SERVER_PORT", "7860")),
    )


if __name__ == "__main__":
    main()
