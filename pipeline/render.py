"""Render a 60s vertical (9:16) quiz-style video from an episode JSON.

Flow per character (matches item["duration_s"], default 11s):
  1. Think screen  - HSK tag + Vietnamese hint, "5..4..3..2..1" countdown   (5s)
  2. Reveal screen  - big hanzi + pinyin                                    (2s)
  3. Breakdown      - each radical + meaning merging into the hanzi         (2.5s)
  4. Mnemonic       - memory tip + example word                             (1.5s)

Classical-Chinese look: parchment paper background, vermilion/gold frame
with corner motifs, ink-brown text. Pure Pillow (no ImageMagick needed).
"""
import os

from moviepy.editor import AudioFileClip, ImageClip, concatenate_videoclips
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920

PAPER_TOP = (247, 238, 219)
PAPER_BOTTOM = (231, 214, 180)
INK = (58, 42, 32)
INK_SOFT = (96, 74, 58)
RED = (168, 36, 42)
RED_DARK = (120, 22, 28)
GOLD = (190, 148, 74)

FONT_DIR = os.path.join(os.path.dirname(__file__), "..", "fonts")
FONT_HANZI = os.path.join(FONT_DIR, "NotoSerifSC-Bold.ttf")
FONT_TEXT = os.path.join(FONT_DIR, "NotoSans-Regular.ttf")

_FONT_CACHE: dict = {}


def _font(path: str, size: int, weight: int | None = None) -> ImageFont.FreeTypeFont:
    key = (path, size, weight)
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    try:
        f = ImageFont.truetype(path, size)
        if weight is not None:
            try:
                f.set_variation_by_axes([weight])
            except Exception:
                pass
    except OSError:
        f = ImageFont.load_default()
    _FONT_CACHE[key] = f
    return f


def _hanzi_font(size: int) -> ImageFont.FreeTypeFont:
    return _font(FONT_HANZI, size, weight=900)


def _text_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    return _font(FONT_TEXT, size, weight=700 if bold else 400)


# ---------------------------------------------------------------- background

_BASE_PAPER: Image.Image | None = None


def _build_paper_base() -> Image.Image:
    """Vertical parchment gradient + vermilion/gold frame + corner motifs (built once, cached)."""
    import numpy as np

    t = np.linspace(0, 1, H).reshape(H, 1)
    grad = np.zeros((H, W, 3), dtype=np.uint8)
    for c in range(3):
        col = PAPER_TOP[c] + (PAPER_BOTTOM[c] - PAPER_TOP[c]) * t
        grad[:, :, c] = np.repeat(col, W, axis=1).astype(np.uint8)
    img = Image.fromarray(grad, mode="RGB")

    draw = ImageDraw.Draw(img)
    margin = 36
    draw.rectangle(
        [margin, margin, W - margin, H - margin],
        outline=RED_DARK, width=10,
    )
    draw.rectangle(
        [margin + 20, margin + 20, W - margin - 20, H - margin - 20],
        outline=GOLD, width=3,
    )
    _corner_motif(draw, margin + 20, margin + 20, 1, 1)
    _corner_motif(draw, W - margin - 20, margin + 20, -1, 1)
    _corner_motif(draw, margin + 20, H - margin - 20, 1, -1)
    _corner_motif(draw, W - margin - 20, H - margin - 20, -1, -1)
    return img


def _corner_motif(draw: ImageDraw.ImageDraw, x: int, y: int, sx: int, sy: int, size: int = 46) -> None:
    """A small ruyi-cloud-like ornament in one corner, mirrored by sx/sy."""
    pts = [
        (x, y + size * sy),
        (x + size * 0.35 * sx, y + size * 0.55 * sy),
        (x + size * 0.15 * sx, y + size * 0.15 * sy),
        (x + size * 0.55 * sx, y + size * 0.35 * sy),
        (x + size * sx, y),
    ]
    draw.line(pts, fill=GOLD, width=5, joint="curve")


def _paper_background() -> Image.Image:
    global _BASE_PAPER
    if _BASE_PAPER is None:
        _BASE_PAPER = _build_paper_base()
    return _BASE_PAPER.copy()


def _frame(draw_fn) -> Image.Image:
    img = _paper_background()
    draw = ImageDraw.Draw(img)
    draw_fn(img, draw)
    return img


def _center_text(draw, text, y, font, fill=INK) -> float:
    """Draws text with its top at y; returns the y-coordinate of its visual bottom
    (accounts for font metrics, so callers can stack elements without overlap)."""
    bbox = draw.textbbox((0, 0), text, font=font)
    w = bbox[2] - bbox[0]
    draw.text(((W - w) / 2, y), text, font=font, fill=fill)
    return y + bbox[3]


def _tag_pill(draw, text: str, y: int) -> None:
    font = _text_font(34, bold=True)
    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    pad_x, pad_y = 36, 16
    x0 = (W - tw) / 2 - pad_x
    x1 = (W + tw) / 2 + pad_x
    y0, y1 = y, y + th + pad_y * 2
    draw.rounded_rectangle([x0, y0, x1, y1], radius=(y1 - y0) / 2, fill=RED)
    draw.text(((W - tw) / 2, y0 + pad_y - bbox[1] / 2 - 2), text, font=font, fill=(255, 245, 230))


# ------------------------------------------------------------------ screens

def _think_frame(hint_level: str, han_viet: str, meaning: str, countdown: int) -> Image.Image:
    def paint(img, draw):
        _tag_pill(draw, hint_level, 170)
        _center_text(draw, "Đoán xem là chữ gì?", 340, _text_font(52, bold=True), fill=INK)
        _center_text(draw, han_viet, H / 2 - 160, _text_font(96, bold=True), fill=RED)
        _center_text(draw, meaning, H / 2 - 40, _text_font(56), fill=INK_SOFT)

        draw.ellipse([W / 2 - 90, H / 2 + 140, W / 2 + 90, H / 2 + 320], outline=GOLD, width=6)
        _center_text(draw, str(countdown), H / 2 + 165, _text_font(130, bold=True), fill=RED_DARK)
    return _frame(paint)


def _reveal_frame(item: dict) -> Image.Image:
    def paint(img, draw):
        _tag_pill(draw, "Đáp án", 170)
        char_y = H / 2 - 400
        char_bottom = _center_text(draw, item["char"], char_y, _hanzi_font(380), fill=INK)
        py_bottom = _center_text(draw, item["pinyin"], char_bottom + 50, _text_font(60, bold=True), fill=RED)
        _center_text(draw, f"{item['han_viet']} – {item['meaning_vi']}", py_bottom + 40, _text_font(46), fill=INK_SOFT)
    return _frame(paint)


def _breakdown_frame(item: dict) -> Image.Image:
    def paint(img, draw):
        _tag_pill(draw, "Ghép bộ thủ", 150)
        comps = item["components"]
        n = len(comps)
        slot_w = W / (n + 1)
        y_top = 330
        for i, c in enumerate(comps):
            cx = slot_w * (i + 1)
            color = c.get("color", RED)
            if isinstance(color, str) and color.startswith("#"):
                color = tuple(int(color[j:j + 2], 16) for j in (1, 3, 5))
            r = 95
            draw.ellipse([cx - r, y_top - r, cx + r, y_top + r], outline=color, width=6)
            f = _hanzi_font(110)
            bbox = draw.textbbox((0, 0), c["radical"], font=f)
            w, h = bbox[2] - bbox[0], bbox[3] - bbox[1]
            draw.text((cx - w / 2, y_top - h / 2 - bbox[1]), c["radical"], font=f, fill=color)
            f2 = _text_font(30, bold=True)
            bbox2 = draw.textbbox((0, 0), c["han_viet"], font=f2)
            draw.text((cx - (bbox2[2] - bbox2[0]) / 2, y_top + r + 18), c["han_viet"], font=f2, fill=INK)
            f3 = _text_font(26)
            bbox3 = draw.textbbox((0, 0), c["meaning_vi"], font=f3)
            draw.text((cx - (bbox3[2] - bbox3[0]) / 2, y_top + r + 60), c["meaning_vi"], font=f3, fill=INK_SOFT)
            if i < n - 1:
                _center_plus(draw, (cx + slot_w / 2), y_top)

        _center_text(draw, "=", y_top + 220, _text_font(70, bold=True), fill=GOLD)
        char_y = y_top + 320
        char_bottom = _center_text(draw, item["char"], char_y, _hanzi_font(220), fill=RED_DARK)
        _center_text(draw, f"{item['han_viet']} ({item['pinyin']})", char_bottom + 50, _text_font(44, bold=True), fill=INK)
    return _frame(paint)


def _center_plus(draw, x: float, y: float) -> None:
    f = _text_font(50, bold=True)
    draw.text((x - 15, y - 35), "+", font=f, fill=GOLD)


def _mnemonic_frame(item: dict) -> Image.Image:
    def paint(img, draw):
        _tag_pill(draw, "Mẹo nhớ", 560)
        _wrapped_text(draw, item["mnemonic_vi"], 740, _text_font(44, bold=True), fill=INK, max_w=860)
        ex = item["example"]
        y = H / 2 + 220
        draw.line([(W / 2 - 140, y), (W / 2 + 140, y)], fill=GOLD, width=3)
        _center_text(draw, ex["word"], y + 40, _hanzi_font(90), fill=RED)
        _center_text(draw, f"{ex['pinyin']} – {ex['meaning_vi']}", y + 170, _text_font(40), fill=INK_SOFT)
    return _frame(paint)


def _wrapped_text(draw, text: str, y: float, font, fill, max_w: int) -> None:
    words = text.split()
    lines, cur = [], ""
    for w in words:
        trial = f"{cur} {w}".strip()
        if draw.textbbox((0, 0), trial, font=font)[2] <= max_w:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    lh = font.size + 14
    total_h = lh * len(lines)
    start_y = y - total_h / 2 + total_h / 2
    for i, line in enumerate(lines):
        _center_text(draw, line, start_y + i * lh, font, fill=fill)


def _hook_frame(text: str) -> Image.Image:
    def paint(img, draw):
        _tag_pill(draw, "HSK 1 · Đoán chữ Hán", 560)
        _wrapped_text(draw, text, H / 2 - 40, _text_font(58, bold=True), fill=INK, max_w=820)
    return _frame(paint)


def _outro_frame(text: str) -> Image.Image:
    def paint(img, draw):
        _wrapped_text(draw, text, H / 2 - 20, _text_font(50, bold=True), fill=RED_DARK, max_w=820)
    return _frame(paint)


# -------------------------------------------------------------------- build

def _img_clip(img: Image.Image, duration: float) -> ImageClip:
    import numpy as np

    return ImageClip(np.array(img)).set_duration(duration)


def render_character_segment(item: dict, voiceover_path: str | None) -> "ImageClip":
    think_s = 5.0

    # The voiceover narrates the breakdown + mnemonic (starts right after the
    # think screen). Explanation screens must never be shorter than the actual
    # narration, otherwise audio gets cut off mid-sentence when the next
    # character's segment starts. So size reveal/breakdown/mnemonic around the
    # real audio duration instead of a fixed guess.
    audio_duration = 0.0
    if voiceover_path and os.path.exists(voiceover_path):
        audio_duration = AudioFileClip(voiceover_path).duration

    reveal_s = 2.0
    min_explain_s = 2.5 + 1.5  # breakdown + mnemonic floor, for episodes with no audio
    explain_s = max(min_explain_s, audio_duration - reveal_s + 0.5)
    breakdown_s = explain_s * (2.5 / (2.5 + 1.5))
    mnemonic_s = explain_s - breakdown_s

    think_clips = []
    steps = 5
    per_step = think_s / steps
    for i in range(steps):
        think_clips.append(_img_clip(_think_frame("HSK 1", item["han_viet"], item["meaning_vi"], steps - i), per_step))

    clips = think_clips
    clips.append(_img_clip(_reveal_frame(item), reveal_s))
    clips.append(_img_clip(_breakdown_frame(item), breakdown_s))
    clips.append(_img_clip(_mnemonic_frame(item), mnemonic_s))

    segment = concatenate_videoclips(clips, method="compose")

    if voiceover_path and os.path.exists(voiceover_path):
        from moviepy.editor import CompositeAudioClip

        audio = AudioFileClip(voiceover_path).set_start(think_s)
        segment = segment.set_audio(CompositeAudioClip([audio]))
    return segment


def render_episode(episode: dict, voiceover_paths: dict, out_path: str, fps: int = 30) -> str:
    clips = [_img_clip(_hook_frame(episode["hook"]["text"]), episode["hook"]["duration_s"])]
    for item in episode["characters"]:
        clips.append(render_character_segment(item, voiceover_paths.get(item["char"])))
    clips.append(_img_clip(_outro_frame(episode["outro"]["text"]), episode["outro"]["duration_s"]))

    final = concatenate_videoclips(clips, method="compose")
    final.write_videofile(out_path, fps=fps, codec="libx264", audio_codec="aac", logger=None)
    return out_path
