"""Example Ideogram 4 JSON caption templates."""

from __future__ import annotations

import json
from typing import Any

SKATEBOARD_COLLAGE: dict[str, Any] = {
    "high_level_description": (
        "A surreal streetwear mixed-media collage poster featuring a relaxed skateboarder "
        "mid-air against a vibrant blue sky, backed by giant puffy 3D letters spelling "
        "'COMFY'. The composition blends retro magazine cutout aesthetics with grunge "
        "elements like torn paper banners and distressed red stamps, conveying an "
        "effortless, cozy vibe."
    ),
    "style_description": {
        "aesthetics": (
            "Retro magazine cutout style, mixed-media digital collage, high-contrast "
            "streetwear graphic, featuring rough ripped paper edges and distressed "
            "grunge textures."
        ),
        "lighting": (
            "High-contrast flash mixed with harsh midday sunlight on the skater cutout, "
            "contrasting with flat, bright graphic lighting on the 3D typography."
        ),
        "medium": "Mixed-media digital collage",
        "art_style": (
            "Vintage grainy 35mm film with distressed halftone scan textures and subtle "
            "light leaks."
        ),
        "color_palette": ["#1E73BE", "#FDFDFD", "#C82A2A", "#657C9C", "#EFEFEF"],
    },
    "compositional_deconstruction": {
        "background": (
            "A vibrant, clear blue sky layered with a vintage grainy film texture and "
            "subtle halftone dot patterns, transitioning down to an implied pale gray "
            "concrete ramp at the very bottom edge."
        ),
        "elements": [
            {
                "type": "obj",
                "bbox": [128, 149, 354, 810],
                "desc": (
                    "Massive 3D puffy, inflatable white typography spelling 'COMFY'. The "
                    "letters stretch across the upper half of the canvas, acting as a "
                    "surreal, soft cloud-like backdrop."
                ),
                "color_palette": ["#FDFDFD", "#E0E0E0", "#D3DBE2"],
            },
            {
                "type": "obj",
                "bbox": [459, 37, 727, 264],
                "desc": (
                    "A cluster of oversized, distressed red stamped circles and dots, "
                    "applied loosely to the midground like a grunge ink stamp, partially "
                    "obscuring the bottom left of the text."
                ),
                "color_palette": ["#C82A2A", "#A11D1D"],
            },
            {
                "type": "obj",
                "bbox": [23, 366, 153, 666],
                "desc": (
                    "A vertically oriented, torn paper side banner pinned to the left edge. "
                    "The rough-edged paper displays the bold, stamped text 'STAY COZY' in "
                    "high-contrast black ink."
                ),
                "color_palette": ["#EFEFEF", "#1A1A1A", "#C82A2A"],
            },
            {
                "type": "obj",
                "bbox": [287, 210, 756, 819],
                "desc": (
                    "A sharp photographic cutout of a skateboarder mid-air in a relaxed "
                    "pose. He wears loose-fitting washed denim jeans and a plain white tee, "
                    "appearing to effortlessly float above the concrete ramp. A distinct white "
                    "cutout border surrounds his silhouette."
                ),
                "color_palette": ["#FDFDFD", "#657C9C", "#2B2B2B", "#DCA57D"],
            },
            {
                "type": "obj",
                "bbox": [773, 39, 973, 187],
                "desc": (
                    "A surreal, miniature floating skateboard cutout, positioned playfully "
                    "in the upper right sky as if defying gravity."
                ),
                "color_palette": ["#D2A679", "#2B2B2B", "#C82A2A"],
            },
            {
                "type": "obj",
                "bbox": [105, 830, 905, 980],
                "desc": (
                    "A wide, horizontal strip of heavily textured torn paper spanning the "
                    "lower third of the composition. It features the bold typographic phrase "
                    "'BEYOND THE COMFORT ZONE' intermixed with 'EFFORTLESS RIDE' alongside "
                    "ripped edges that reveal the background."
                ),
                "color_palette": ["#EFEFEF", "#1A1A1A", "#999999"],
            },
        ],
    },
}

GOLDEN_RETRIEVER: dict[str, Any] = {
    "high_level_description": (
        "A golden retriever riding a skateboard down a sunny sidewalk."
    ),
    "style_description": {
        "aesthetics": "warm, playful, vibrant",
        "lighting": "bright afternoon sunlight, long soft shadows",
        "photo": "shallow depth of field, eye-level, 85mm lens",
        "medium": "photograph",
        "color_palette": ["#F5C542", "#87CEEB", "#4A4A4A", "#FFFFFF", "#2E8B57"],
    },
    "compositional_deconstruction": {
        "background": (
            "A sun-drenched suburban sidewalk lined with green hedges and a white picket "
            "fence. Dappled light filters through overhead trees."
        ),
        "elements": [
            {
                "type": "obj",
                "bbox": [200, 300, 800, 900],
                "desc": (
                    "A golden retriever with a fluffy coat, standing on a red skateboard "
                    "with all four paws. Its tongue is out and ears are flapping in the wind."
                ),
            },
            {
                "type": "obj",
                "bbox": [250, 750, 750, 950],
                "desc": (
                    "A worn red skateboard with black wheels rolling along the concrete "
                    "sidewalk."
                ),
            },
        ],
    },
}

BUSINESS_CARD: dict[str, Any] = {
    "high_level_description": (
        "A clean, modern business card layout for a tech company."
    ),
    "style_description": {
        "aesthetics": "minimal, professional, geometric",
        "lighting": "even, diffuse studio lighting",
        "medium": "graphic_design",
        "art_style": "flat vector design, generous whitespace, sans-serif typography",
        "color_palette": ["#FFFFFF", "#F0F0F0", "#333333", "#0066FF", "#00CC88"],
    },
    "compositional_deconstruction": {
        "background": "A solid off-white card surface with subtle paper texture.",
        "elements": [
            {
                "type": "text",
                "bbox": [100, 100, 300, 900],
                "text": "ACME TECH",
                "desc": (
                    "Bold dark grey sans-serif company name across the upper third of the "
                    "card."
                ),
            },
            {
                "type": "text",
                "bbox": [700, 100, 850, 900],
                "text": "hello@acme.tech",
                "desc": (
                    "Small blue sans-serif contact email near the bottom of the card."
                ),
            },
        ],
    },
}

TEMPLATES: dict[str, dict[str, Any]] = {
    "Skateboard collage (multi-bbox)": SKATEBOARD_COLLAGE,
    "Golden retriever (photo)": GOLDEN_RETRIEVER,
    "Business card (text elements)": BUSINESS_CARD,
}


def template_names() -> list[str]:
    return list(TEMPLATES.keys())


def get_template(name: str) -> dict[str, Any]:
    return TEMPLATES[name]


def template_to_json(name: str, pretty: bool = True) -> str:
    data = get_template(name)
    if pretty:
        return json.dumps(data, indent=2, ensure_ascii=False)
    return json.dumps(data, separators=(",", ":"), ensure_ascii=False)
