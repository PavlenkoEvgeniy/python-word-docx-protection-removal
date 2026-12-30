"""Generate the DOCX Unlocker application icon in PNG, ICO and ICNS formats.

The icon is a rounded emerald-to-blue gradient tile holding a white
document card with a green header and text lines, plus an amber badge with an
open padlock for the protection-removal step. The same script renders the small
open-padlock icon shown on the process button.

Run from the repository root:

    python tools/generate_icon.py
"""

from __future__ import annotations

import io
import struct
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
PACKAGE = ROOT / "src" / "docx_unlocker"
PACKAGING_ICON = ROOT / "packaging" / "linux" / "docx-unlocker.png"

# Supersampled canvas; the final icon is downscaled to 1024.
S = 2048
FINAL_SIZE = 1024
PACKAGE_SIZE = 256
PROCESS_ICON_SIZE = 24
PROCESS_ICON_SUPERSAMPLE = 16

GRADIENT_START = (16, 185, 129)   # emerald-500
GRADIENT_END = (37, 99, 235)      # blue-600
INK = (30, 27, 75, 255)           # indigo-950
HEADER = (5, 150, 105, 255)       # emerald-600
GRID = (203, 213, 225, 255)       # slate-300
CELL_TINT = (209, 250, 229, 255)  # emerald-100
AMBER = (251, 191, 36, 255)       # amber-400
PROCESS_ICON_COLOR = HEADER


def lerp(a: tuple[int, int, int], b: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    """Linearly interpolate between two RGB colors."""
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def diagonal_gradient(size: int) -> Image.Image:
    """Top-left to bottom-right color gradient."""
    small = 512
    gradient = Image.new("RGB", (small, small))
    pixels = gradient.load()
    for y in range(small):
        for x in range(small):
            pixels[x, y] = lerp(GRADIENT_START, GRADIENT_END, (x + y) / (2 * (small - 1)))
    return gradient.resize((size, size), Image.Resampling.BICUBIC)


def rounded_mask(width: int, height: int, radius: int) -> Image.Image:
    """Anti-aliased rounded-rectangle mask."""
    mask = Image.new("L", (width, height), 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        [0, 0, width - 1, height - 1], radius=radius, fill=255
    )
    return mask


def draw_icon(size: int = S) -> Image.Image:
    """Render the icon at the given (supersampled) size."""
    # Rounded gradient tile
    background = diagonal_gradient(size).convert("RGBA")
    tile_radius = int(size * 0.22)
    tile_mask = rounded_mask(size, size, tile_radius)
    background.putalpha(tile_mask)

    # Soft top-left highlight
    highlight = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    ImageDraw.Draw(highlight).ellipse(
        [int(-0.35 * size), int(-0.55 * size), int(0.95 * size), int(0.45 * size)],
        fill=(255, 255, 255, 34),
    )
    highlight = highlight.filter(ImageFilter.GaussianBlur(int(0.04 * size)))
    highlight.putalpha(ImageChops.multiply(highlight.getchannel("A"), tile_mask))
    background = Image.alpha_composite(background, highlight)

    # Document card geometry
    card_w = int(0.60 * size)
    card_h = int(0.64 * size)
    card_x = (size - card_w) // 2
    card_y = int((size - card_h) / 2 - 0.035 * size)
    card_radius = int(0.055 * size)

    # Card shadow
    shadow = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle(
        [
            card_x,
            card_y + int(0.03 * size),
            card_x + card_w,
            card_y + card_h + int(0.03 * size),
        ],
        radius=card_radius,
        fill=(15, 23, 42, 110),
    )
    shadow = shadow.filter(ImageFilter.GaussianBlur(int(0.02 * size)))
    background = Image.alpha_composite(background, shadow)

    # White card content
    content = Image.new("RGBA", (card_w, card_h), (255, 255, 255, 255))
    draw = ImageDraw.Draw(content)

    # Green header strip with rounded top corners
    header_h = int(0.17 * card_h)
    draw.rounded_rectangle(
        [0, 0, card_w - 1, header_h + card_radius],
        radius=card_radius,
        fill=HEADER,
    )
    draw.rectangle([0, header_h, card_w - 1, header_h + card_radius], fill=(255, 255, 255, 255))

    # Small header "cells" to read as a title row
    dot_r = int(0.022 * card_w)
    dot_y = header_h // 2
    for index in range(3):
        dot_x = int(card_w * (0.12 + 0.12 * index))
        draw.ellipse(
            [dot_x - dot_r, dot_y - dot_r, dot_x + dot_r, dot_y + dot_r],
            fill=(255, 255, 255, 235),
        )

    # Document body: a short heading line and paragraph lines
    body_top = header_h + int(0.10 * card_h)
    line_h = int(0.045 * card_h)
    line_gap = int(0.065 * card_h)
    left = int(0.10 * card_w)
    max_w = card_w - 2 * left
    draw.rounded_rectangle(
        [left, body_top, left + int(max_w * 0.48), body_top + line_h],
        radius=line_h // 2,
        fill=HEADER,
    )
    for index, factor in enumerate((0.92, 0.76, 0.88, 0.58, 0.84, 0.40)):
        y = body_top + line_gap + index * line_gap
        if y + line_h > card_h - int(0.08 * card_h):
            break
        draw.rounded_rectangle(
            [left, y, left + int(max_w * factor), y + line_h],
            radius=line_h // 2,
            fill=GRID,
        )

    card = Image.new("RGBA", (card_w, card_h), (0, 0, 0, 0))
    card.paste(content, (0, 0), rounded_mask(card_w, card_h, card_radius))
    background.alpha_composite(card, dest=(card_x, card_y))

    # Unlock badge with an open padlock
    badge_radius = int(0.115 * size)
    badge_x = card_x + card_w - int(0.02 * size)
    badge_y = card_y + card_h - int(0.02 * size)
    ring_radius = badge_radius + max(4, int(0.016 * size))

    draw = ImageDraw.Draw(background)
    draw.ellipse(
        [
            badge_x - ring_radius,
            badge_y - ring_radius,
            badge_x + ring_radius,
            badge_y + ring_radius,
        ],
        fill=(255, 255, 255, 255),
    )
    draw.ellipse(
        [
            badge_x - badge_radius,
            badge_y - badge_radius,
            badge_x + badge_radius,
            badge_y + badge_radius,
        ],
        fill=AMBER,
    )

    # Padlock body
    body_w = int(0.105 * size)
    body_h = int(0.078 * size)
    body_cx = badge_x
    body_cy = badge_y + int(0.018 * size)
    body_radius = int(0.016 * size)
    body_top = body_cy - body_h // 2
    body_bottom = body_cy + body_h // 2
    draw.rounded_rectangle(
        [
            body_cx - body_w // 2,
            body_top,
            body_cx + body_w // 2,
            body_bottom,
        ],
        radius=body_radius,
        fill=INK,
    )

    # Open shackle: left leg attached, arch stops short on the right
    shackle_r = int(0.034 * size)
    shackle_w = max(3, int(0.016 * size))
    shackle_cy = body_top - int(shackle_r * 0.45)
    draw.arc(
        [
            body_cx - shackle_r,
            shackle_cy - shackle_r,
            body_cx + shackle_r,
            shackle_cy + shackle_r,
        ],
        start=180,
        end=330,
        fill=INK,
        width=shackle_w,
    )
    draw.line(
        [(body_cx - shackle_r, shackle_cy), (body_cx - shackle_r, body_top)],
        fill=INK,
        width=shackle_w,
    )

    # Keyhole
    key_r = int(0.013 * size)
    draw.ellipse(
        [
            body_cx - key_r,
            body_cy - key_r - int(0.004 * size),
            body_cx + key_r,
            body_cy + key_r - int(0.004 * size),
        ],
        fill=AMBER,
    )
    stem_w = max(2, int(0.007 * size))
    draw.rectangle(
        [
            body_cx - stem_w // 2,
            body_cy + int(0.002 * size),
            body_cx + stem_w // 2,
            body_cy + int(0.024 * size),
        ],
        fill=AMBER,
    )

    return background.resize((FINAL_SIZE, FINAL_SIZE), Image.Resampling.LANCZOS)


def draw_process_icon(size: int = PROCESS_ICON_SIZE) -> Image.Image:
    """Render the transparent open-padlock icon used on the process button."""
    canvas = size * PROCESS_ICON_SUPERSAMPLE
    # Geometry is designed on a 16-unit grid and scaled to the requested size.
    scale = canvas / 16.0
    image = Image.new("RGBA", (canvas, canvas), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    stroke = max(1, round(1.7 * scale))

    # Open shackle: attached on the left, arch raised and detached on the right.
    shackle_left = 5.0 * scale
    shackle_right = 11.0 * scale
    shackle_top = 2.4 * scale
    shackle_mid = 5.4 * scale
    draw.arc(
        [shackle_left, shackle_top, shackle_right, shackle_top + (shackle_right - shackle_left)],
        start=180,
        end=360,
        fill=PROCESS_ICON_COLOR,
        width=stroke,
    )
    draw.line(
        [(shackle_left + stroke / 2, shackle_mid), (shackle_left + stroke / 2, 7.8 * scale)],
        fill=PROCESS_ICON_COLOR,
        width=stroke,
    )

    # Lock body with a transparent keyhole; the right end of the shackle stays
    # detached from the body so the padlock reads as open.
    draw.rounded_rectangle(
        [2.5 * scale, 7.6 * scale, 13.5 * scale, 14.6 * scale],
        radius=1.7 * scale,
        fill=PROCESS_ICON_COLOR,
    )
    draw.ellipse(
        [6.9 * scale, 9.0 * scale, 9.1 * scale, 11.2 * scale],
        fill=(0, 0, 0, 0),
    )
    draw.rounded_rectangle(
        [7.6 * scale, 10.4 * scale, 8.4 * scale, 12.7 * scale],
        radius=0.4 * scale,
        fill=(0, 0, 0, 0),
    )
    return image.resize((size, size), Image.Resampling.LANCZOS)


def write_icns(image: Image.Image, path: Path) -> None:
    """Write an ICNS container with standard PNG-based chunk types."""
    chunks = []
    for size, chunk_type in (
        (16, b"icp4"),
        (32, b"icp5"),
        (64, b"icp6"),
        (128, b"ic07"),
        (256, b"ic08"),
        (512, b"ic09"),
        (1024, b"ic10"),
    ):
        buffer = io.BytesIO()
        image.resize((size, size), Image.Resampling.LANCZOS).save(
            buffer, format="PNG"
        )
        payload = buffer.getvalue()
        chunks.append(chunk_type + struct.pack(">I", len(payload) + 8) + payload)

    body = b"".join(chunks)
    path.write_bytes(b"icns" + struct.pack(">I", len(body) + 8) + body)


def main() -> None:
    """Generate every icon artifact."""
    ASSETS.mkdir(exist_ok=True)
    PACKAGE.mkdir(parents=True, exist_ok=True)
    PACKAGING_ICON.parent.mkdir(parents=True, exist_ok=True)

    icon = draw_icon()
    icon.save(ASSETS / "icon.png", optimize=True)
    icon.save(
        ASSETS / "icon.ico",
        format="ICO",
        sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
    )
    write_icns(icon, ASSETS / "icon.icns")
    small = icon.resize((PACKAGE_SIZE, PACKAGE_SIZE), Image.Resampling.LANCZOS)
    small.save(PACKAGE / "icon.png", optimize=True)
    small.save(PACKAGING_ICON, optimize=True)
    draw_process_icon().save(PACKAGE / "unlock.png", optimize=True)

    print(f"Wrote {ASSETS / 'icon.png'}")
    print(f"Wrote {ASSETS / 'icon.ico'}")
    print(f"Wrote {ASSETS / 'icon.icns'}")
    print(f"Wrote {PACKAGE / 'icon.png'}")
    print(f"Wrote {PACKAGE / 'unlock.png'}")
    print(f"Wrote {PACKAGING_ICON}")


if __name__ == "__main__":
    main()
