"""Generate the hackathon cover image (1920x1080 PNG) for ClaimMate.

Run: .venv/bin/python claimmate/scripts/make_cover.py
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = Path(__file__).resolve().parent.parent / "docs"
OUT.mkdir(parents=True, exist_ok=True)

W, H = 1920, 1080
BG = (245, 243, 239)
INK = (26, 26, 26)
INK_2 = (75, 75, 75)
ACCENT = (31, 94, 58)
ACCENT_2 = (216, 240, 224)


def _try_font(candidates, size):
    for p in candidates:
        try:
            return ImageFont.truetype(p, size)
        except (OSError, IOError):
            continue
    return ImageFont.load_default()


SANS_BOLD = [
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/System/Library/Fonts/SF-Pro-Display-Bold.otf",
    "/Library/Fonts/Arial Bold.ttf",
]
SANS = [
    "/System/Library/Fonts/Supplemental/Arial.ttf",
    "/System/Library/Fonts/SF-Pro-Display-Regular.otf",
    "/Library/Fonts/Arial.ttf",
]
SERIF = [
    "/System/Library/Fonts/Supplemental/Times New Roman.ttf",
    "/System/Library/Fonts/Supplemental/Georgia.ttf",
]


def draw_logo(d: ImageDraw.ImageDraw, x: int, y: int, size: int) -> None:
    """A small green rounded square with a white envelope cutout."""
    pad = int(size * 0.22)
    d.rounded_rectangle((x, y, x + size, y + size), radius=int(size * 0.18), fill=ACCENT)
    # envelope-ish white shape inside
    inner = (x + pad, y + pad, x + size - pad, y + size - pad)
    d.rounded_rectangle(inner, radius=int(size * 0.04), fill=(255, 255, 255))
    # diagonal lines like an envelope flap
    midx = (inner[0] + inner[2]) // 2
    d.line([(inner[0], inner[1]), (midx, (inner[1] + inner[3]) // 2)], fill=ACCENT, width=max(2, size // 28))
    d.line([(inner[2], inner[1]), (midx, (inner[1] + inner[3]) // 2)], fill=ACCENT, width=max(2, size // 28))


def main() -> None:
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)

    # subtle radial-ish vignette using a soft circle
    glow = Image.new("L", (W, H), 0)
    gd = ImageDraw.Draw(glow)
    gd.ellipse((-300, -200, W + 300, H + 200), fill=120)
    glow = glow.filter(ImageFilter.GaussianBlur(220))
    accent_layer = Image.new("RGB", (W, H), ACCENT_2)
    img = Image.composite(accent_layer, img, glow)
    d = ImageDraw.Draw(img)

    # Top brand row
    draw_logo(d, 140, 110, 96)
    f_brand = _try_font(SANS_BOLD, 56)
    f_brand_sub = _try_font(SANS, 26)
    d.text((260, 116), "ClaimMate", fill=INK, font=f_brand)
    d.text((262, 184), "Built on Gemma 4 · Runs offline · Apache 2.0", fill=INK_2, font=f_brand_sub)

    # Headline
    f_h1 = _try_font(SANS_BOLD, 116)
    f_h1_sub = _try_font(SERIF, 44)

    d.text((140, 310), "Photograph any letter.", fill=INK, font=f_h1)
    d.text((140, 440), "Understand it.", fill=ACCENT, font=f_h1)
    d.text((140, 570), "Act on it.", fill=INK, font=f_h1)

    # Subline
    f_sub = _try_font(SERIF, 38)
    d.text(
        (140, 740),
        "An on-device assistant for the U.S. safety net.",
        fill=INK_2,
        font=f_sub,
    )
    d.text(
        (140, 790),
        "Eviction notices · SNAP · immigration · IEPs · medical bills · utility shutoffs.",
        fill=INK_2,
        font=f_sub,
    )

    # Bottom row — pills
    pills = [
        "vision multimodal",
        "native function calling",
        "Apache 2.0",
        "5.2 GB on disk",
        "no cloud",
    ]
    f_pill = _try_font(SANS_BOLD, 24)
    pill_pad_x = 22
    pill_pad_y = 12
    x = 140
    y = H - 160
    for p in pills:
        bbox = d.textbbox((0, 0), p, font=f_pill)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        pw, ph = tw + pill_pad_x * 2, th + pill_pad_y * 2
        d.rounded_rectangle((x, y, x + pw, y + ph), radius=ph // 2, outline=INK, width=2)
        d.text((x + pill_pad_x, y + pill_pad_y - 4), p, fill=INK, font=f_pill)
        x += pw + 14

    # Footer track tag
    f_foot = _try_font(SANS, 22)
    d.text(
        (140, H - 80),
        "Gemma 4 Good Hackathon · Track: Digital Equity & Inclusivity",
        fill=INK_2,
        font=f_foot,
    )

    out = OUT / "cover.png"
    img.save(out)
    print("wrote", out)


if __name__ == "__main__":
    main()
