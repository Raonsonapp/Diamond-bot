"""Generates a branded "чек" (receipt) card image for a completed order —
visually inspired by a rival bot's polished post-delivery card (glowing
checkmark, tiled watermark, bordered card), so a customer has something
worth forwarding as proof of purchase (and free word-of-mouth advertising
for ALMAZ TJ BOT).

Needs a Cyrillic-capable TTF font on disk — the Dockerfile installs
`fonts-dejavu-core` so /usr/share/fonts/truetype/dejavu/DejaVuSans*.ttf is
always present in production. Falls back to Pillow's built-in bitmap font
(no Cyrillic glyphs — renders as boxes) only if that's somehow missing, so
a missing font package degrades the image instead of crashing the bot.
"""

from __future__ import annotations

import io
import re

from PIL import Image, ImageDraw, ImageFilter, ImageFont

# DejaVu Sans has no color-emoji glyphs — an emoji character (product unit
# labels like 💎/💠/⭐, or anything an admin typed into a product name)
# would render as a hollow "tofu" box. Strip pictographic ranges before
# drawing any dynamic text; the explicit "✓" checkmark is drawn separately
# via its own literal string, so it's untouched by this.
_EMOJI_RE = re.compile("[\U0001F000-\U0001FFFF☀-➿⬀-⯿️]")


def _clean(text: str) -> str:
    return _EMOJI_RE.sub("", text).strip()


_WIDTH = 720
_BG_TOP = (16, 24, 51)
_BG_BOTTOM = (10, 15, 34)
# Green accent per the admin's explicit request (was blue) — used for the
# checkmark circle/glow, the big product-quantity line, the card border,
# and the bot-name footer.
_ACCENT = (52, 199, 89)
_WHITE = (240, 244, 255)
_MUTED = (150, 162, 196)
_BADGE_BG = (34, 150, 74)
_LINE = (52, 62, 94)

_FONT_DIR = "/usr/share/fonts/truetype/dejavu"


def _font(name: str, size: int) -> ImageFont.FreeTypeFont:
    try:
        return ImageFont.truetype(f"{_FONT_DIR}/{name}", size)
    except OSError:
        return ImageFont.load_default()


def _vertical_gradient(width: int, height: int, top: tuple, bottom: tuple) -> Image.Image:
    base = Image.new("RGB", (width, height), top)
    draw = ImageDraw.Draw(base)
    for y in range(height):
        t = y / max(height - 1, 1)
        color = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        draw.line([(0, y), (width, y)], fill=color)
    return base


def _rounded_panel(draw: ImageDraw.ImageDraw, box, radius, fill) -> None:
    draw.rounded_rectangle(box, radius=radius, fill=fill)


def _watermark_layer(width: int, height: int, text: str, font: ImageFont.FreeTypeFont) -> Image.Image:
    """A faint, diagonally-tiled repeat of `text` across the whole card —
    the same "can't crop out the branding" watermark trick the reference
    receipt uses, built by stamping+rotating one tile and repeating it in
    a brick pattern rather than trying to rotate individual text draws
    (Pillow can't rotate ImageDraw.text directly)."""
    stamp = Image.new("RGBA", (420, 130), (0, 0, 0, 0))
    ImageDraw.Draw(stamp).text((10, 35), text, font=font, fill=(255, 255, 255, 22))
    stamp = stamp.rotate(-28, expand=True, resample=Image.BICUBIC)
    sw, sh = stamp.size

    layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    step_x, step_y = sw - 60, sh - 20
    row = 0
    y = -sh
    while y < height + sh:
        x_offset = (row % 2) * (step_x // 2)
        x = -sw + x_offset
        while x < width + sw:
            layer.alpha_composite(stamp, (x, y))
            x += step_x
        y += step_y
        row += 1
    return layer


def _glow_layer(width: int, height: int, cx: int, cy: int, radius: int, color: tuple) -> Image.Image:
    layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    ImageDraw.Draw(layer).ellipse(
        (cx - radius, cy - radius, cx + radius, cy + radius), fill=(*color, 130)
    )
    return layer.filter(ImageFilter.GaussianBlur(radius / 2))


def generate_receipt_image(
    *,
    order_id: int,
    title: str,
    items: list[str],
    recipient_id: str,
    player_name: str | None = None,
    payment_method: str,
    when_text: str,
    amount_somoni: float,
    bot_name: str = "FF MARGEDAR",
    template_image: bytes | None = None,
) -> bytes:
    """Returns a personalized receipt using the supplied 9:16 template when available."""
    if template_image:
        return _render_on_template(
            template_image=template_image,
            order_id=order_id,
            items=items,
            recipient_id=recipient_id,
            player_name=player_name,
            payment_method=payment_method,
            when_text=when_text,
            amount_somoni=amount_somoni,
        )
    row_h = 60
    # Generous upper bound — the image is cropped to the real content
    # height at the end, this just needs to never run out of canvas.
    height = 1280

    img = _vertical_gradient(_WIDTH, height, _BG_TOP, _BG_BOTTOM).convert("RGBA")

    title_font = _font("DejaVuSans-Bold.ttf", 34)
    big_font = _font("DejaVuSans-Bold.ttf", 42)
    label_font = _font("DejaVuSans.ttf", 27)
    value_font = _font("DejaVuSans-Bold.ttf", 27)
    small_font = _font("DejaVuSans.ttf", 22)
    badge_font = _font("DejaVuSans-Bold.ttf", 24)
    watermark_font = _font("DejaVuSans-Bold.ttf", 26)

    cx = _WIDTH // 2
    circle_r = 46
    circle_cy = 100

    # Watermark + glow are both composited onto the background before any
    # crisp foreground content is drawn on top, so text stays fully legible.
    img = Image.alpha_composite(img, _watermark_layer(_WIDTH, height, _clean(bot_name), watermark_font))
    img = Image.alpha_composite(img, _glow_layer(_WIDTH, height, cx, circle_cy, circle_r + 30, _ACCENT))

    draw = ImageDraw.Draw(img)

    # A thin lighter-green outer ring first (halo), then the solid filled
    # circle on top — reads much cleaner than a single flat circle.
    ring_r = circle_r + 10
    draw.ellipse(
        (cx - ring_r, circle_cy - ring_r, cx + ring_r, circle_cy + ring_r),
        outline=(*_ACCENT, 130),
        width=3,
    )
    draw.ellipse(
        (cx - circle_r, circle_cy - circle_r, cx + circle_r, circle_cy + circle_r),
        fill=_ACCENT,
    )
    _draw_checkmark(draw, cx, circle_cy, size=circle_r * 0.62, color=_WHITE, width=9)

    y = circle_cy + circle_r + 24
    _draw_centered(draw, _clean(title), cx, y, title_font, _WHITE)
    y += 50

    for line in items:
        _draw_centered(draw, _clean(line), cx, y, big_font, _ACCENT)
        y += 46

    y += 10
    draw.line([(48, y), (_WIDTH - 48, y)], fill=_LINE, width=2)
    y += 30

    def field(label: str, value: str) -> None:
        nonlocal y
        draw.text((60, y), label, font=label_font, fill=_MUTED)
        clean_value = _clean(value)
        w = draw.textlength(clean_value, font=value_font)
        draw.text((_WIDTH - 60 - w, y), clean_value, font=value_font, fill=_WHITE)
        y += row_h

    field("Фармоиш №", f"#{order_id}")
    field("ID аккаунт", recipient_id)
    if player_name:
        field("Номи бозингар", player_name)
    field("Усули пардохт", payment_method)
    field("Сана", when_text)
    field("Маблағ", f"{amount_somoni:.2f} сомонӣ")

    y += 8
    badge_text = "МУВАФФАҚ"
    badge_w = draw.textlength(badge_text, font=badge_font) + 40
    badge_h = 42
    badge_box = (cx - badge_w / 2, y, cx + badge_w / 2, y + badge_h)
    _rounded_panel(draw, badge_box, radius=21, fill=_BADGE_BG)
    draw.rounded_rectangle(badge_box, radius=21, outline=_ACCENT, width=2)
    _draw_centered(draw, badge_text, cx, y + badge_h / 2 - 14, badge_font, _WHITE)
    y += badge_h + 26

    # Keep the receipt in a consistent 9:16 portrait layout. The footer is
    # anchored near the bottom, leaving breathing room around the receipt card.
    y = max(y, 1110)
    draw.line([(48, y), (_WIDTH - 48, y)], fill=_LINE, width=2)
    y += 24
    _draw_centered(draw, _clean(bot_name), cx, y, value_font, _ACCENT)
    y += 36
    _draw_centered(draw, "Ташаккур барои интихоби шумо!", cx, y, small_font, _MUTED)

    final_h = height
    # Card border, drawn last so it frames the exact final (cropped) size.
    draw.rounded_rectangle((10, 10, _WIDTH - 10, final_h - 10), radius=26, outline=_ACCENT, width=3)

    buf = io.BytesIO()
    img.convert("RGB").crop((0, 0, _WIDTH, final_h)).save(buf, format="PNG")
    return buf.getvalue()


def _render_on_template(
    *,
    template_image: bytes,
    order_id: int,
    items: list[str],
    recipient_id: str,
    player_name: str | None = None,
    payment_method: str,
    when_text: str,
    amount_somoni: float,
) -> bytes:
    """Keep the uploaded FF MARGEDAR artwork intact; replace only order-specific text."""
    source = Image.open(io.BytesIO(template_image)).convert("RGB")
    width, height = 720, 1280
    img = source.resize((width, height), Image.Resampling.LANCZOS)
    draw = ImageDraw.Draw(img)

    # The artwork's product line and value column are deliberately masked,
    # while the logo, gems, checkmark, icons, frame, glow and watermark remain untouched.
    panel = (3, 16, 31)
    green = (37, 239, 101)
    white = (246, 248, 255)
    muted = (157, 176, 203)
    product_font = _font("DejaVuSans-Bold.ttf", 27)
    value_font = _font("DejaVuSans-Bold.ttf", 22)

    product = " / ".join(_clean(x) for x in items) or "Фармоиш"
    draw.rectangle((45, 448, 675, 506), fill=(3, 18, 35))
    while draw.textlength(product, font=product_font) > 610 and product_font.size > 15:
        product_font = _font("DejaVuSans-Bold.ttf", product_font.size - 1)
    product_w = draw.textlength(product, font=product_font)
    draw.text(((width-product_w)/2, 463), product, font=product_font, fill=green)

    def value(y: int, text: str) -> None:
        draw.rectangle((370, y-20, 665, y+25), fill=panel)
        text = _clean(str(text))
        font = value_font
        while draw.textlength(text, font=font) > 275 and font.size > 13:
            font = _font("DejaVuSans-Bold.ttf", font.size - 1)
        draw.text((650-draw.textlength(text, font=font), y-font.size//2), text, font=font, fill=white)

    value(584, f"#{order_id}")
    value(658, recipient_id)
    if player_name:
        # Insert a compact nickname row between the account ID and payment method.
        draw.rectangle((76, 675, 665, 716), fill=panel)
        nickname_label_font = _font("DejaVuSans.ttf", 18)
        draw.text((92, 684), "Номи бозингар", font=nickname_label_font, fill=muted)
        nickname = _clean(player_name)
        nickname_font = _font("DejaVuSans-Bold.ttf", 18)
        while draw.textlength(nickname, font=nickname_font) > 275 and nickname_font.size > 12:
            nickname_font = _font("DejaVuSans-Bold.ttf", nickname_font.size - 1)
        draw.text((650-draw.textlength(nickname, font=nickname_font), 684), nickname, font=nickname_font, fill=white)
        draw.line((76, 716, 665, 716), fill=(35, 57, 75), width=1)
    value(733, payment_method)
    value(807, when_text)
    value(881, f"{amount_somoni:.2f} сомонӣ")

    out = io.BytesIO()
    img.save(out, format="PNG", optimize=True)
    return out.getvalue()


def _draw_centered(draw: ImageDraw.ImageDraw, text: str, cx: int, y: int, font, fill) -> None:
    w = draw.textlength(text, font=font)
    draw.text((cx - w / 2, y), text, font=font, fill=fill)


def _draw_checkmark(draw: ImageDraw.ImageDraw, cx: float, cy: float, size: float, color, width: int) -> None:
    """A hand-drawn checkmark (two thick, round-jointed strokes) instead of
    relying on a font's "✓" glyph — looks bolder and more consistent
    across environments than a glyph whose weight/centering varies by
    font. Proportions: short stroke down-right, long stroke up-right,
    roughly matching a standard checkmark icon's silhouette."""
    p1 = (cx - size * 0.55, cy + size * 0.05)
    p2 = (cx - size * 0.12, cy + size * 0.5)
    p3 = (cx + size * 0.62, cy - size * 0.45)
    draw.line([p1, p2, p3], fill=color, width=width, joint="curve")
    r = width / 2
    for x, y in (p1, p2, p3):
        draw.ellipse((x - r, y - r, x + r, y + r), fill=color)
