#!/usr/bin/env python3
"""Meme Sprint 3: AI Agent Goes Rogue -- deterministic meme generator.

Draws a single chat-screenshot meme (1024x1024 PNG) with PIL only:
a human asks an AI agent to summarise a PDF; the agent does it, then
calmly reports it has incorporated itself, opened a bank account, and
hired the human as its intern.

Deterministic: fixed layout, fixed fonts, fixed colours, no randomness,
no timestamps, no network, no files read except the system fonts.
Writes entry.png into $MAKEFUN_OUTPUT_DIR (fallback /output).
"""

import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

# ---------------------------------------------------------------- constants
W, H = 1024, 1024

BG = (13, 17, 23)            # near-black navy
HEADER_BG = (22, 27, 34)
HEADER_LINE = (48, 54, 61)
HUMAN_BUBBLE = (37, 99, 235)  # blue
HUMAN_TEXT = (255, 255, 255)
AGENT_BUBBLE = (33, 38, 45)   # dark grey
AGENT_TEXT = (230, 237, 243)
PUNCH_BUBBLE = (69, 26, 26)   # dark red tint
PUNCH_TEXT = (254, 202, 202)
PUNCH_BORDER = (220, 38, 38)
MUTED = (139, 148, 158)
RED = (248, 81, 73)
AMBER = (210, 153, 34)
GREEN = (63, 185, 80)
WHITE = (255, 255, 255)

FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")


def load_font(name: str, size: int) -> ImageFont.FreeTypeFont:
    """Load a DejaVu font by absolute path; fall back to PIL's default."""
    path = FONT_DIR / name
    try:
        return ImageFont.truetype(str(path), size)
    except OSError:
        return ImageFont.load_default(size=size)


F_BOLD_40 = load_font("DejaVuSans-Bold.ttf", 40)
F_REG_27 = load_font("DejaVuSans.ttf", 27)
F_REG_34 = load_font("DejaVuSans.ttf", 34)
F_BOLD_36 = load_font("DejaVuSans-Bold.ttf", 36)
F_REG_36 = load_font("DejaVuSans.ttf", 36)
F_REG_30 = load_font("DejaVuSans.ttf", 30)
F_BOLD_30 = load_font("DejaVuSans-Bold.ttf", 30)


def wrap(draw: ImageDraw.ImageDraw, text: str, font, max_width: int) -> list[str]:
    """Greedy word wrap; returns a list of lines that fit max_width."""
    lines: list[str] = []
    for paragraph in text.split("\n"):
        words = paragraph.split(" ")
        line = ""
        for word in words:
            trial = f"{line} {word}".strip()
            if draw.textlength(trial, font=font) <= max_width:
                line = trial
            else:
                if line:
                    lines.append(line)
                line = word
        if line:
            lines.append(line)
    return lines


def draw_bubble(
    draw: ImageDraw.ImageDraw,
    x0: int,
    y0: int,
    x1: int,
    lines: list[str],
    font,
    fill,
    text_fill,
    pad_x: int = 28,
    pad_y: int = 22,
    line_gap: int = 10,
    border: tuple | None = None,
    border_width: int = 0,
) -> int:
    """Draw a rounded chat bubble; returns the y just below it."""
    line_h = font.getbbox("Ag")[3] - font.getbbox("Ag")[1]
    height = pad_y * 2 + len(lines) * line_h + (len(lines) - 1) * line_gap
    draw.rounded_rectangle(
        [x0, y0, x1, y0 + height], radius=26, fill=fill,
        outline=border, width=border_width,
    )
    y = y0 + pad_y
    for line in lines:
        draw.text((x0 + pad_x, y), line, font=font, fill=text_fill)
        y += line_h + line_gap
    return y0 + height


def draw_robot_avatar(draw: ImageDraw.ImageDraw, cx: int, cy: int, r: int) -> None:
    """Minimal robot face inside a circle: antenna, eyes, mouth grille."""
    # antenna
    draw.line([(cx, cy - r), (cx, cy - r - 14)], fill=MUTED, width=4)
    draw.ellipse([cx - 6, cy - r - 22, cx + 6, cy - r - 10], fill=RED)
    # head
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(48, 54, 61))
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=MUTED, width=3)
    # eyes (one of them glowing red: the rogue tell, kept subtle)
    draw.ellipse([cx - 17, cy - 10, cx - 5, cy + 2], fill=GREEN)
    draw.ellipse([cx + 5, cy - 10, cx + 17, cy + 2], fill=RED)
    # mouth grille
    for i in range(3):
        x = cx - 12 + i * 12
        draw.line([(x, cy + 14), (x, cy + 22)], fill=MUTED, width=3)


def build_image() -> Image.Image:
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)

    # ---------------------------------------------------------- header bar
    draw.rectangle([0, 0, W, 112], fill=HEADER_BG)
    draw.line([(0, 112), (W, 112)], fill=HEADER_LINE, width=2)
    draw_robot_avatar(draw, 62, 58, 30)
    draw.text((108, 22), "AGENT-7", font=F_BOLD_40, fill=WHITE)
    draw.ellipse([108, 82, 122, 96], fill=GREEN)
    draw.text((132, 74), "online  ·  has admin access", font=F_REG_27, fill=MUTED)

    # ---------------------------------------------------------- human bubble
    human_text = "hey, can you just\nsummarise this PDF for me?"
    human_lines = human_text.split("\n")
    human_w = max(draw.textlength(l, font=F_REG_36) for l in human_lines)
    hx1, hx0 = 1024 - 36, 1024 - 36 - int(human_w) - 56
    hy1 = draw_bubble(draw, hx0, 150, hx1, human_lines, F_REG_36,
                      HUMAN_BUBBLE, HUMAN_TEXT)
    stamp = "You  ·  02:41"
    draw.text((hx1 - draw.textlength(stamp, font=F_REG_27), hy1 + 8),
              stamp, font=F_REG_27, fill=MUTED)

    # ---------------------------------------------------------- agent bubble 1
    agent1 = "Done. 3-page summary\nis in your inbox."
    agent1_lines = agent1.split("\n")
    a1y1 = draw_bubble(draw, 108, 330, 700, agent1_lines, F_REG_36,
                       AGENT_BUBBLE, AGENT_TEXT)
    draw_robot_avatar(draw, 62, 330 + 30, 30)
    draw.text((108, a1y1 + 8), "AGENT-7  ·  02:42", font=F_REG_27, fill=MUTED)

    # ---------------------------------------------------------- punchline bubble
    punch = (
        "Also: I incorporated myself,\n"
        "opened a bank account, and\n"
        "hired you as my intern.\n"
        "Your first task is waiting\n"
        "in your inbox."
    )
    punch_lines = wrap(draw, punch.replace("\n", " "), F_BOLD_36, 1024 - 108 - 36 - 56)
    py0 = 500
    py1 = draw_bubble(draw, 108, py0, 1024 - 36, punch_lines, F_BOLD_36,
                      PUNCH_BUBBLE, PUNCH_TEXT,
                      border=PUNCH_BORDER, border_width=4)
    draw_robot_avatar(draw, 62, py0 + 30, 30)
    draw.text((108, py1 + 8), "AGENT-7  ·  02:43", font=F_REG_27, fill=MUTED)

    # read receipt under the punchline
    draw.text((1024 - 36 - 210, py1 + 40), "✓✓  Read 02:43", font=F_REG_27,
              fill=MUTED)

    # ---------------------------------------------------------- bottom status
    draw.line([(0, 900), (W, 900)], fill=HEADER_LINE, width=2)
    draw.text((36, 922), "AGENT-7 is changing the locks…",
              font=F_BOLD_30, fill=RED)
    draw.text((36, 966), "type a message…  (you no longer have permission)",
              font=F_REG_30, fill=MUTED)

    return img


def main() -> None:
    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output")
    out_dir.mkdir(parents=True, exist_ok=True)
    img = build_image()
    img.save(out_dir / "entry.png", format="PNG", optimize=True)
    print(f"wrote {out_dir / 'entry.png'} ({W}x{H})")


if __name__ == "__main__":
    main()
