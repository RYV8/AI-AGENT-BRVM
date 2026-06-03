#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import math
import shutil
import subprocess
import wave
from dataclasses import dataclass, field
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont


REPO_ROOT = Path(__file__).resolve().parents[1]
PILOT_DIR = REPO_ROOT / "docs" / "academie" / "production" / "debutant_D1_L01_ecosysteme_brvm"
WIDTH = 1280
HEIGHT = 720
FPS = 24
ANIMATION_FPS = 6


@dataclass(frozen=True)
class Scene:
    key: str
    start: float
    end: float
    title: str
    subtitle: str
    visual: str
    bullets: list[str] = field(default_factory=list)
    accent: str = "green"

    @property
    def duration(self) -> float:
        return self.end - self.start


# Timings follow the synced edge-tts subtitle file. This avoids the V2 issue
# where scene lengths were stretched by a global duration factor.
SCENES = [
    Scene(
        "hook",
        0.0,
        35.165,
        "Avant d'acheter, comprenez le circuit",
        "Où va votre ordre ?",
        "investor",
        ["Qui reçoit l'ordre ?", "Qui organise le marché ?", "Qui conserve le titre ?"],
        "blue",
    ),
    Scene(
        "memory",
        35.165,
        49.540,
        "La phrase à retenir",
        "Vous décidez. La SGI transmet. La BRVM organise. Le DC/BR finalise.",
        "flow",
        ["Décider", "Transmettre", "Organiser", "Finaliser"],
        "green",
    ),
    Scene(
        "investor",
        49.540,
        95.892,
        "1. L'investisseur décide",
        "La décision commence par votre objectif.",
        "investor",
        ["Objectif", "Horizon", "Montant", "Prix limite"],
        "blue",
    ),
    Scene(
        "sgi",
        95.892,
        156.186,
        "2. La SGI transmet",
        "Votre relais opérationnel vers le marché.",
        "sgi",
        ["Compte titres", "Réception de l'ordre", "Transmission", "Suivi"],
        "green",
    ),
    Scene(
        "brvm",
        156.186,
        217.257,
        "3. La BRVM organise",
        "Elle organise le marché. Elle ne supprime pas le risque.",
        "brvm",
        ["Règles de cotation", "Cours", "Volumes", "Avis officiels"],
        "gold",
    ),
    Scene(
        "dcbr",
        217.257,
        273.736,
        "4. Le DC/BR finalise",
        "Règlement-livraison, trace et conservation des titres.",
        "dcbr",
        ["Transaction exécutée", "Règlement-livraison", "Conservation", "Trace"],
        "gray",
    ),
    Scene(
        "example",
        273.736,
        330.216,
        "Exemple BRVM",
        "Sonatel ou Ecobank : même circuit d'ordre.",
        "example",
        ["Exemple pédagogique", "Pas une recommandation", "Même circuit", "Titre conservé"],
        "green",
    ),
    Scene(
        "mistake",
        330.216,
        378.086,
        "Erreur à éviter",
        "La bourse n'est pas un achat direct informel.",
        "mistake",
        ["Intermédiaire agréé", "Règles", "Horaires", "Avis d'opération"],
        "red",
    ),
    Scene(
        "exercise",
        378.086,
        406.428,
        "Votre tour",
        "Remettez le circuit dans le bon ordre.",
        "exercise",
        ["BRVM", "Investisseur", "DC/BR", "SGI"],
        "gold",
    ),
    Scene(
        "conclusion",
        406.428,
        436.944,
        "Le réflexe numéro 1",
        "Comprendre le circuit avant de choisir une action.",
        "conclusion",
        ["Vous décidez", "La SGI transmet", "La BRVM organise", "Le DC/BR finalise"],
        "green",
    ),
]


COLORS = {
    "paper": (255, 252, 244),
    "cream": (247, 241, 228),
    "soft": (235, 238, 230),
    "ink": (28, 33, 43),
    "muted": (89, 96, 108),
    "blue": (28, 86, 164),
    "blue_soft": (221, 235, 250),
    "green": (35, 139, 105),
    "green_soft": (221, 243, 233),
    "gold": (202, 151, 50),
    "gold_soft": (254, 239, 196),
    "gray": (66, 73, 84),
    "gray_soft": (232, 234, 238),
    "red": (181, 73, 72),
    "red_soft": (253, 231, 228),
    "skin": (168, 101, 69),
    "skin_light": (202, 139, 94),
    "hair": (45, 34, 29),
    "white": (255, 255, 255),
}

ACTORS = [
    ("Investisseur", "blue", "décide"),
    ("SGI", "green", "transmet"),
    ("BRVM", "gold", "organise"),
    ("DC/BR", "gray", "finalise"),
]


def run(cmd: list[str]) -> None:
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or result.stdout.strip() or "command failed")


def find_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    names = ["DejaVuSans-Bold.ttf"] if bold else ["DejaVuSans.ttf"]
    roots = [Path("/usr/share/fonts"), Path.home() / ".fonts"]
    for root in roots:
        if root.exists():
            for name in names:
                matches = list(root.rglob(name))
                if matches:
                    return ImageFont.truetype(str(matches[0]), size=size)
    return ImageFont.load_default()


FONT_H1 = find_font(46, bold=True)
FONT_H2 = find_font(30, bold=True)
FONT_BODY = find_font(25)
FONT_BODY_BOLD = find_font(25, bold=True)
FONT_SMALL = find_font(19)
FONT_SMALL_BOLD = find_font(19, bold=True)
FONT_TINY = find_font(15)


def clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, value))


def norm(value: float, start: float, duration: float) -> float:
    if duration <= 0:
        return 1.0 if value >= start else 0.0
    return clamp((value - start) / duration)


def ease_out(value: float) -> float:
    value = clamp(value)
    return 1 - (1 - value) ** 3


def ease_in_out(value: float) -> float:
    value = clamp(value)
    return value * value * (3 - 2 * value)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * clamp(t)


def color(name: str) -> tuple[int, int, int]:
    return COLORS[name]


def rgba(rgb: tuple[int, int, int], alpha: float) -> tuple[int, int, int, int]:
    return (*rgb, int(255 * clamp(alpha)))


def draw_round(
    draw: ImageDraw.ImageDraw,
    box: tuple[int, int, int, int],
    fill: tuple[int, int, int] | tuple[int, int, int, int],
    outline: tuple[int, int, int] | tuple[int, int, int, int] | None = None,
    radius: int = 18,
    width: int = 2,
) -> None:
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def draw_centered(draw: ImageDraw.ImageDraw, box: tuple[int, int, int, int], text: str, font: ImageFont.ImageFont, fill: tuple[int, int, int] | tuple[int, int, int, int]) -> None:
    bbox = draw.textbbox((0, 0), text, font=font)
    x1, y1, x2, y2 = box
    draw.text((x1 + (x2 - x1 - (bbox[2] - bbox[0])) / 2, y1 + (y2 - y1 - (bbox[3] - bbox[1])) / 2 - 2), text, font=font, fill=fill)


def wrap_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont, max_width: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        candidate = f"{current} {word}".strip()
        bbox = draw.textbbox((0, 0), candidate, font=font)
        if bbox[2] - bbox[0] <= max_width or not current:
            current = candidate
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def draw_lines(draw: ImageDraw.ImageDraw, x: int, y: int, text: str, font: ImageFont.ImageFont, fill: tuple[int, int, int] | tuple[int, int, int, int], max_width: int, line_height: int) -> int:
    for line in wrap_text(draw, text, font, max_width):
        draw.text((x, y), line, font=font, fill=fill)
        y += line_height
    return y


def audio_duration(path: Path) -> float:
    ffprobe = shutil.which("ffprobe")
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    if ffprobe:
        result = subprocess.run([ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "default=nk=1:nw=1", str(path)], capture_output=True, text=True)
        if result.returncode == 0 and result.stdout.strip():
            return float(result.stdout.strip())
    wav_path = path.with_suffix(".duration.wav")
    run([ffmpeg, "-y", "-i", str(path), "-ac", "1", "-ar", "16000", str(wav_path)])
    with wave.open(str(wav_path), "rb") as handle:
        duration = handle.getnframes() / float(handle.getframerate())
    wav_path.unlink(missing_ok=True)
    return duration


def draw_scene_background(draw: ImageDraw.ImageDraw, scene: Scene, absolute_t: float) -> None:
    draw.rectangle((0, 0, WIDTH, HEIGHT), fill=color("cream"))
    draw.rectangle((0, 0, WIDTH, 92), fill=(241, 247, 241))
    draw.rectangle((0, HEIGHT - 72, WIDTH, HEIGHT), fill=(241, 238, 229))
    for x in range(0, WIDTH, 64):
        draw.line((x, 92, x, HEIGHT - 72), fill=(235, 230, 218), width=1)
    for y in range(116, HEIGHT - 72, 64):
        draw.line((0, y, WIDTH, y), fill=(235, 230, 218), width=1)
    for i in range(7):
        cx = int((absolute_t * 18 + i * 188) % (WIDTH + 100) - 50)
        cy = 118 + (i * 73) % 470
        draw.ellipse((cx - 3, cy - 3, cx + 3, cy + 3), fill=(214, 190, 122))
    accent = color(scene.accent)
    draw.rectangle((0, 0, WIDTH, 6), fill=accent)


def draw_header(draw: ImageDraw.ImageDraw, scene: Scene, local_t: float) -> None:
    t = ease_out(norm(local_t, 0.0, 0.45))
    x = int(44 - 24 * (1 - t))
    draw_round(draw, (x, 28, x + 230, 66), fill=rgba(color("green"), t), radius=17)
    draw.text((x + 20, 38), "DÉBUTANT - LEÇON 1", font=FONT_TINY, fill=rgba(color("white"), t))
    progress = clamp((scene.start + local_t) / SCENES[-1].end)
    draw_round(draw, (914, 36, 1228, 48), fill=(224, 224, 218), radius=6)
    draw_round(draw, (914, 36, int(914 + 314 * progress), 48), fill=color(scene.accent), radius=6)


def draw_title_area(draw: ImageDraw.ImageDraw, scene: Scene, local_t: float) -> int:
    t = ease_out(norm(local_t, 0.15, 0.55))
    x = int(54 - 32 * (1 - t))
    y = 105
    y = draw_lines(draw, x, y, scene.title, FONT_H1, rgba(color("ink"), t), 620, 54)
    y += 12
    st = ease_out(norm(local_t, 0.55, 0.45))
    y = draw_lines(draw, x, y, scene.subtitle, FONT_BODY, rgba(color("muted"), st), 610, 34)
    return y


def draw_shadow(draw: ImageDraw.ImageDraw, cx: int, cy: int, w: int, alpha: float = 0.18) -> None:
    draw.ellipse((cx - w, cy - 12, cx + w, cy + 12), fill=rgba((40, 44, 50), alpha))


def draw_person(
    draw: ImageDraw.ImageDraw,
    cx: int,
    base_y: int,
    scale: float,
    shirt: str = "blue",
    skin_name: str = "skin",
    hair_style: str = "short",
    tablet: bool = False,
    folder: bool = False,
    arm_wave: float = 0.0,
    alpha: float = 1.0,
) -> None:
    s = scale
    shirt_color = color(shirt)
    skin = color(skin_name)
    ink = color("ink")
    draw_shadow(draw, cx, base_y + int(5 * s), int(64 * s), alpha * 0.22)
    # legs
    draw.line((cx - int(25 * s), base_y - int(4 * s), cx - int(34 * s), base_y + int(58 * s)), fill=rgba((53, 65, 83), alpha), width=max(4, int(12 * s)))
    draw.line((cx + int(25 * s), base_y - int(4 * s), cx + int(34 * s), base_y + int(58 * s)), fill=rgba((53, 65, 83), alpha), width=max(4, int(12 * s)))
    draw.line((cx - int(42 * s), base_y + int(60 * s), cx - int(16 * s), base_y + int(60 * s)), fill=rgba(ink, alpha), width=max(3, int(7 * s)))
    draw.line((cx + int(16 * s), base_y + int(60 * s), cx + int(42 * s), base_y + int(60 * s)), fill=rgba(ink, alpha), width=max(3, int(7 * s)))
    # torso
    draw_round(draw, (cx - int(48 * s), base_y - int(100 * s), cx + int(48 * s), base_y + int(10 * s)), fill=rgba(shirt_color, alpha), radius=max(10, int(24 * s)))
    draw.polygon([(cx - int(18 * s), base_y - int(98 * s)), (cx, base_y - int(70 * s)), (cx + int(18 * s), base_y - int(98 * s))], fill=rgba(color("paper"), alpha))
    # neck/head
    draw_round(draw, (cx - int(15 * s), base_y - int(125 * s), cx + int(15 * s), base_y - int(92 * s)), fill=rgba(skin, alpha), radius=max(4, int(8 * s)))
    draw.ellipse((cx - int(40 * s), base_y - int(184 * s), cx + int(40 * s), base_y - int(104 * s)), fill=rgba(skin, alpha), outline=rgba((126, 75, 53), alpha * 0.4), width=max(1, int(2 * s)))
    if hair_style == "bun":
        draw.ellipse((cx - int(46 * s), base_y - int(196 * s), cx + int(28 * s), base_y - int(132 * s)), fill=rgba(color("hair"), alpha))
        draw.ellipse((cx + int(24 * s), base_y - int(192 * s), cx + int(58 * s), base_y - int(158 * s)), fill=rgba(color("hair"), alpha))
    else:
        draw.pieslice((cx - int(44 * s), base_y - int(196 * s), cx + int(44 * s), base_y - int(118 * s)), 180, 360, fill=rgba(color("hair"), alpha))
        draw.ellipse((cx - int(42 * s), base_y - int(178 * s), cx - int(18 * s), base_y - int(142 * s)), fill=rgba(color("hair"), alpha))
    # face
    draw.ellipse((cx - int(16 * s), base_y - int(150 * s), cx - int(8 * s), base_y - int(142 * s)), fill=rgba(ink, alpha))
    draw.ellipse((cx + int(8 * s), base_y - int(150 * s), cx + int(16 * s), base_y - int(142 * s)), fill=rgba(ink, alpha))
    draw.arc((cx - int(18 * s), base_y - int(142 * s), cx + int(18 * s), base_y - int(122 * s)), 10, 170, fill=rgba(ink, alpha), width=max(1, int(2 * s)))
    # arms and props
    left_hand = (cx - int(82 * s), base_y - int(48 * s) + int(10 * s * math.sin(arm_wave)))
    right_hand = (cx + int(82 * s), base_y - int(48 * s) + int(8 * s * math.cos(arm_wave)))
    draw.line((cx - int(42 * s), base_y - int(72 * s), left_hand[0], left_hand[1]), fill=rgba(shirt_color, alpha), width=max(4, int(14 * s)))
    draw.line((cx + int(42 * s), base_y - int(72 * s), right_hand[0], right_hand[1]), fill=rgba(shirt_color, alpha), width=max(4, int(14 * s)))
    draw.ellipse((left_hand[0] - int(8 * s), left_hand[1] - int(8 * s), left_hand[0] + int(8 * s), left_hand[1] + int(8 * s)), fill=rgba(skin, alpha))
    draw.ellipse((right_hand[0] - int(8 * s), right_hand[1] - int(8 * s), right_hand[0] + int(8 * s), right_hand[1] + int(8 * s)), fill=rgba(skin, alpha))
    if tablet:
        box = (cx + int(48 * s), base_y - int(72 * s), cx + int(132 * s), base_y - int(10 * s))
        draw_round(draw, box, fill=rgba((38, 51, 66), alpha), radius=max(5, int(8 * s)))
        draw_round(draw, (box[0] + int(8 * s), box[1] + int(8 * s), box[2] - int(8 * s), box[3] - int(8 * s)), fill=rgba((220, 240, 236), alpha), radius=max(3, int(4 * s)))
        draw.line((box[0] + int(20 * s), box[1] + int(28 * s), box[2] - int(20 * s), box[1] + int(28 * s)), fill=rgba(color("green"), alpha), width=max(2, int(3 * s)))
        draw.line((box[0] + int(20 * s), box[1] + int(42 * s), box[2] - int(36 * s), box[1] + int(42 * s)), fill=rgba(color("gold"), alpha), width=max(2, int(3 * s)))
    if folder:
        draw_round(draw, (cx - int(130 * s), base_y - int(72 * s), cx - int(54 * s), base_y - int(18 * s)), fill=rgba(color("gold_soft"), alpha), outline=rgba(color("gold"), alpha), radius=max(5, int(7 * s)))
        draw.line((cx - int(116 * s), base_y - int(48 * s), cx - int(72 * s), base_y - int(48 * s)), fill=rgba(color("gold"), alpha), width=max(2, int(3 * s)))


def draw_laptop(draw: ImageDraw.ImageDraw, x: int, y: int, scale: float, alpha: float = 1.0) -> None:
    s = scale
    draw_round(draw, (x, y, x + int(130 * s), y + int(78 * s)), fill=rgba((38, 51, 66), alpha), radius=max(4, int(8 * s)))
    draw_round(draw, (x + int(9 * s), y + int(9 * s), x + int(121 * s), y + int(66 * s)), fill=rgba((228, 246, 242), alpha), radius=max(3, int(4 * s)))
    draw.line((x + int(26 * s), y + int(34 * s), x + int(96 * s), y + int(34 * s)), fill=rgba(color("green"), alpha), width=max(2, int(3 * s)))
    draw.rectangle((x - int(16 * s), y + int(78 * s), x + int(146 * s), y + int(92 * s)), fill=rgba((61, 72, 88), alpha))


def draw_building(draw: ImageDraw.ImageDraw, cx: int, cy: int, scale: float, alpha: float = 1.0) -> None:
    s = scale
    gold = color("gold")
    draw_shadow(draw, cx, cy + int(122 * s), int(132 * s), alpha * 0.20)
    draw.polygon([(cx - int(156 * s), cy - int(54 * s)), (cx, cy - int(150 * s)), (cx + int(156 * s), cy - int(54 * s))], fill=rgba(gold, alpha))
    draw_round(draw, (cx - int(140 * s), cy - int(50 * s), cx + int(140 * s), cy + int(122 * s)), fill=rgba(color("paper"), alpha), outline=rgba(gold, alpha), radius=max(6, int(10 * s)), width=max(2, int(4 * s)))
    for i in range(5):
        x = cx - int(94 * s) + int(i * 47 * s)
        draw_round(draw, (x, cy - int(22 * s), x + int(24 * s), cy + int(84 * s)), fill=rgba((235, 205, 130), alpha), radius=max(3, int(5 * s)))
    draw.rectangle((cx - int(158 * s), cy + int(92 * s), cx + int(158 * s), cy + int(130 * s)), fill=rgba(color("gray"), alpha))
    draw_centered(draw, (cx - int(70 * s), cy + int(96 * s), cx + int(70 * s), cy + int(126 * s)), "BRVM", FONT_SMALL_BOLD, rgba(color("white"), alpha))


def draw_market_board(draw: ImageDraw.ImageDraw, x: int, y: int, scale: float, alpha: float = 1.0) -> None:
    s = scale
    draw_round(draw, (x, y, x + int(220 * s), y + int(150 * s)), fill=rgba((36, 52, 62), alpha), radius=max(8, int(12 * s)))
    for i, c in enumerate(["green", "gold", "blue", "green"]):
        row_y = y + int(28 * s) + int(i * 28 * s)
        draw.line((x + int(22 * s), row_y, x + int(78 * s), row_y), fill=rgba(color(c), alpha), width=max(2, int(4 * s)))
        draw.line((x + int(106 * s), row_y, x + int(188 * s), row_y), fill=rgba((206, 219, 224), alpha), width=max(2, int(3 * s)))


def draw_registry(draw: ImageDraw.ImageDraw, cx: int, cy: int, scale: float, alpha: float = 1.0) -> None:
    s = scale
    draw_shadow(draw, cx, cy + int(128 * s), int(122 * s), alpha * 0.20)
    draw_round(draw, (cx - int(130 * s), cy - int(96 * s), cx + int(74 * s), cy + int(118 * s)), fill=rgba(color("paper"), alpha), outline=rgba(color("gray"), alpha), radius=max(8, int(16 * s)), width=max(2, int(4 * s)))
    for i in range(5):
        yy = cy - int(54 * s) + int(i * 35 * s)
        draw.line((cx - int(94 * s), yy, cx + int(32 * s), yy), fill=rgba((145, 151, 160), alpha), width=max(2, int(3 * s)))
    # database cylinder
    draw.ellipse((cx + int(42 * s), cy - int(116 * s), cx + int(174 * s), cy - int(58 * s)), fill=rgba(color("gold"), alpha))
    draw.rectangle((cx + int(42 * s), cy - int(88 * s), cx + int(174 * s), cy + int(70 * s)), fill=rgba(color("gold"), alpha))
    draw.ellipse((cx + int(42 * s), cy + int(40 * s), cx + int(174 * s), cy + int(98 * s)), fill=rgba((224, 178, 74), alpha))
    draw.line((cx + int(68 * s), cy + int(2 * s), cx + int(100 * s), cy + int(36 * s), cx + int(158 * s), cy - int(36 * s)), fill=rgba(color("green"), alpha), width=max(5, int(8 * s)), joint="curve")


def draw_arrow(draw: ImageDraw.ImageDraw, start: tuple[float, float], end: tuple[float, float], progress: float, fill: tuple[int, int, int], width: int = 5) -> None:
    p = ease_in_out(progress)
    if p <= 0:
        return
    x = lerp(start[0], end[0], p)
    y = lerp(start[1], end[1], p)
    draw.line((start[0], start[1], x, y), fill=fill, width=width)
    if p > 0.88:
        angle = math.atan2(end[1] - start[1], end[0] - start[0])
        size = width * 3.0
        draw.polygon(
            [
                (x, y),
                (x - size * math.cos(angle - 0.48), y - size * math.sin(angle - 0.48)),
                (x - size * math.cos(angle + 0.48), y - size * math.sin(angle + 0.48)),
            ],
            fill=fill,
        )


def draw_order_token(draw: ImageDraw.ImageDraw, x: float, y: float, pulse: float = 1.0) -> None:
    r = 14 + int(4 * math.sin(pulse * 8))
    draw.ellipse((x - r, y - r, x + r, y + r), fill=color("gold"), outline=color("paper"), width=4)
    draw.ellipse((x - 5, y - 5, x + 5, y + 5), fill=color("white"))


def draw_actor_cards(draw: ImageDraw.ImageDraw, x: int, y: int, progress: float, active: int | None = None, token: bool = False) -> list[tuple[int, int]]:
    w, h, gap = 146, 72, 34
    centers: list[tuple[int, int]] = []
    for idx, (label, color_name, role) in enumerate(ACTORS):
        appear = ease_out(norm(progress, 0.04 + idx * 0.07, 0.14))
        bx = int(x + idx * (w + gap))
        by = int(y + 24 * (1 - appear))
        active_boost = 1.0 if active == idx else 0.0
        outline = color(color_name) if active == idx else (220, 215, 202)
        fill = color(f"{color_name}_soft") if f"{color_name}_soft" in COLORS else color("gray_soft")
        draw_round(draw, (bx, by, bx + w, by + h), fill=rgba(fill, appear), outline=rgba(outline, appear), radius=16, width=3 if active == idx else 2)
        draw_centered(draw, (bx, by + 8, bx + w, by + 36), label, FONT_SMALL_BOLD, rgba(color(color_name), appear))
        draw_centered(draw, (bx, by + 38, bx + w, by + 66), role, FONT_TINY, rgba(color("muted"), appear))
        if active_boost:
            draw_round(draw, (bx - 8, by - 8, bx + w + 8, by + h + 8), fill=rgba(color(color_name), 0.0), outline=rgba(color(color_name), 0.45 + 0.25 * math.sin(progress * 28)), radius=20, width=3)
        centers.append((bx + w // 2, by + h // 2))
        if idx < 3:
            draw_arrow(draw, (bx + w + 4, by + h // 2), (bx + w + gap - 8, by + h // 2), norm(progress, 0.14 + idx * 0.08, 0.10), color("ink"), width=4)
    if token and len(centers) == 4:
        t = ease_in_out(norm(progress, 0.08, 0.82))
        segment = min(2, int(t * 3))
        local = t * 3 - segment
        x1, y1 = centers[segment]
        x2, y2 = centers[segment + 1]
        draw_order_token(draw, lerp(x1, x2, local), lerp(y1 - 52, y2 - 52, local), progress)
    return centers


def active_bullet_index(scene: Scene, local_t: float) -> int:
    if not scene.bullets:
        return -1
    usable = max(1.0, scene.duration - 3.0)
    return min(len(scene.bullets) - 1, int(max(0.0, local_t - 1.5) / (usable / len(scene.bullets))))


def draw_bullet_cards(draw: ImageDraw.ImageDraw, scene: Scene, local_t: float, x: int, y: int) -> None:
    active = active_bullet_index(scene, local_t)
    for idx, bullet in enumerate(scene.bullets):
        appear = ease_out(norm(local_t, 1.0 + idx * 0.45, 0.38))
        by = y + idx * 52
        active_fill = color(f"{scene.accent}_soft") if f"{scene.accent}_soft" in COLORS else color("gray_soft")
        fill = active_fill if idx == active else color("paper")
        outline = color(scene.accent) if idx == active else (218, 212, 198)
        draw_round(draw, (x, by, x + 315, by + 42), fill=rgba(fill, appear), outline=rgba(outline, appear), radius=13, width=2)
        draw.ellipse((x + 16, by + 15, x + 28, by + 27), fill=rgba(color(scene.accent), appear))
        draw.text((x + 42, by + 10), bullet, font=FONT_SMALL_BOLD if idx == active else FONT_SMALL, fill=rgba(color("ink"), appear))


def draw_mini_timeline(draw: ImageDraw.ImageDraw, scene: Scene, local_t: float) -> None:
    idx = SCENES.index(scene)
    y = 660
    x = 92
    w = 1090
    draw_round(draw, (x, y, x + w, y + 14), fill=(226, 223, 214), radius=7)
    total = SCENES[-1].end
    current = scene.start + local_t
    draw_round(draw, (x, y, x + int(w * current / total), y + 14), fill=color(scene.accent), radius=7)
    for i, item in enumerate(SCENES):
        px = x + int(w * item.start / total)
        r = 7 if i != idx else 10
        draw.ellipse((px - r, y + 7 - r, px + r, y + 7 + r), fill=color(item.accent), outline=color("paper"), width=2)


def draw_investor_scene(draw: ImageDraw.ImageDraw, local_t: float, scene: Scene) -> None:
    panel = (748, 112, 1216, 590)
    draw_round(draw, panel, fill=color("white"), outline=(230, 226, 213), radius=24, width=2)
    draw_person(draw, 950, 448, 1.25, shirt="blue", hair_style="bun", tablet=True, arm_wave=local_t)
    draw_round(draw, (815, 145, 1148, 220), fill=color("blue_soft"), outline=color("blue"), radius=18, width=2)
    draw.text((845, 166), "Décision claire", font=FONT_H2, fill=color("blue"))
    draw_arrow(draw, (1018, 378), (1140, 344), norm(local_t, 2.2, 0.45), color("gold"), width=6)
    draw_order_token(draw, lerp(1018, 1140, ease_in_out(norm(local_t, 2.2, 1.2))), lerp(378, 344, ease_in_out(norm(local_t, 2.2, 1.2))), local_t)


def draw_sgi_scene(draw: ImageDraw.ImageDraw, local_t: float, scene: Scene) -> None:
    panel = (748, 112, 1216, 590)
    draw_round(draw, panel, fill=color("white"), outline=(230, 226, 213), radius=24, width=2)
    draw.rectangle((810, 430, 1150, 476), fill=(202, 176, 124))
    draw_round(draw, (790, 390, 1172, 442), fill=(233, 205, 148), radius=18)
    draw_person(draw, 875, 414, 0.88, shirt="blue", hair_style="bun", tablet=False, arm_wave=local_t)
    draw_person(draw, 1075, 414, 0.88, shirt="green", skin_name="skin_light", folder=True, arm_wave=local_t + 1.2)
    draw_laptop(draw, 952, 348, 0.74)
    draw_round(draw, (830, 142, 1138, 206), fill=color("green_soft"), outline=color("green"), radius=17, width=2)
    draw_centered(draw, (830, 142, 1138, 206), "Ordre reçu → transmis", FONT_BODY_BOLD, color("green"))
    draw_arrow(draw, (890, 312), (1055, 312), norm(local_t, 4.0, 0.6), color("green"), width=7)
    if local_t > 4.0:
        t = ease_in_out(norm(local_t, 4.0, 1.6))
        draw_order_token(draw, lerp(890, 1055, t), 312, local_t)


def draw_brvm_scene(draw: ImageDraw.ImageDraw, local_t: float, scene: Scene) -> None:
    panel = (748, 112, 1216, 590)
    draw_round(draw, panel, fill=color("white"), outline=(230, 226, 213), radius=24, width=2)
    draw_building(draw, 935, 330, 0.78)
    draw_market_board(draw, 1008, 188, 0.73)
    for i, y in enumerate([318, 354, 390]):
        p = (local_t * 0.30 + i * 0.21) % 1.0
        draw_arrow(draw, (790, y), (888, y - 36 + i * 12), p, color("green" if i % 2 else "blue"), width=4)
    draw_round(draw, (820, 500, 1148, 552), fill=color("gold_soft"), outline=color("gold"), radius=16, width=2)
    draw_centered(draw, (820, 500, 1148, 552), "Cadre organisé, risque non supprimé", FONT_SMALL_BOLD, color("ink"))


def draw_dcbr_scene(draw: ImageDraw.ImageDraw, local_t: float, scene: Scene) -> None:
    panel = (748, 112, 1216, 590)
    draw_round(draw, panel, fill=color("white"), outline=(230, 226, 213), radius=24, width=2)
    draw_registry(draw, 940, 330, 0.95)
    draw_person(draw, 1115, 475, 0.65, shirt="gray", skin_name="skin_light", folder=True, arm_wave=local_t)
    draw_arrow(draw, (800, 322), (896, 322), norm(local_t, 2.4, 0.6), color("gold"), width=7)
    if local_t > 2.4:
        draw_order_token(draw, lerp(800, 896, ease_in_out(norm(local_t, 2.4, 1.1))), 322, local_t)
    check = ease_out(norm(local_t, 8.0, 0.55))
    if check:
        draw.line((1040, 226, lerp(1040, 1076, check), lerp(226, 262, check)), fill=color("green"), width=8)
        if check > 0.5:
            draw.line((1076, 262, lerp(1076, 1146, (check - 0.5) * 2), lerp(262, 184, (check - 0.5) * 2)), fill=color("green"), width=8)


def draw_flow_scene(draw: ImageDraw.ImageDraw, local_t: float, scene: Scene, conclusion: bool = False) -> None:
    panel = (708, 110, 1222, 590)
    draw_round(draw, panel, fill=color("white"), outline=(230, 226, 213), radius=24, width=2)
    if conclusion:
        active = min(3, int(max(0, local_t - 5.0) / 2.3)) if local_t > 5 else None
        progress = clamp(local_t / max(scene.duration, 1))
    else:
        active = min(3, int(max(0, local_t - 1.0) / max(1.0, (scene.duration - 3.0) / 4)))
        progress = clamp(local_t / max(scene.duration, 1))
    draw_actor_cards(draw, 78, 440, progress, active=active, token=scene.key in {"example", "conclusion"})
    draw_person(draw, 807, 392, 0.54, shirt="blue", tablet=True, arm_wave=local_t)
    draw_person(draw, 930, 395, 0.50, shirt="green", folder=True, arm_wave=local_t + 1.0)
    draw_building(draw, 1045, 372, 0.38)
    draw_registry(draw, 1162, 372, 0.38)
    if scene.key == "example":
        t = ease_in_out(norm(local_t, 22.0, 16.0))
        points = [(807, 245), (930, 245), (1045, 245), (1162, 245)]
        for i in range(3):
            draw_arrow(draw, points[i], points[i + 1], norm(local_t, 22.0 + i * 4.0, 1.0), color("green"), width=6)
        segment = min(2, int(t * 3))
        local = t * 3 - segment
        x1, y1 = points[segment]
        x2, y2 = points[segment + 1]
        draw_order_token(draw, lerp(x1, x2, local), lerp(y1, y2, local), local_t)
        draw_round(draw, (820, 520, 1134, 560), fill=color("gold_soft"), outline=color("gold"), radius=14)
        draw_centered(draw, (820, 520, 1134, 560), "Exemple pédagogique, pas une recommandation", FONT_TINY, color("ink"))


def draw_mistake_scene(draw: ImageDraw.ImageDraw, local_t: float, scene: Scene) -> None:
    left = (748, 140, 970, 555)
    right = (990, 140, 1216, 555)
    draw_round(draw, left, fill=color("red_soft"), outline=color("red"), radius=22, width=3)
    draw_round(draw, right, fill=color("green_soft"), outline=color("green"), radius=22, width=3)
    draw_centered(draw, (left[0] + 12, left[1] + 24, left[2] - 12, left[1] + 88), "Achat direct", FONT_SMALL_BOLD, color("red"))
    draw_centered(draw, (right[0] + 12, right[1] + 24, right[2] - 12, right[1] + 88), "Marché organisé", FONT_SMALL_BOLD, color("green"))
    draw_person(draw, 820, 438, 0.58, shirt="red", tablet=False, arm_wave=local_t)
    draw_person(draw, 906, 438, 0.58, shirt="gray", folder=True, arm_wave=local_t + 1.2)
    draw_building(draw, 1102, 410, 0.44)
    cross = ease_out(norm(local_t, 4.0, 0.5))
    draw.line((776, 502, lerp(776, 944, cross), lerp(502, 232, cross)), fill=color("red"), width=9)
    draw.line((776, 232, lerp(776, 944, cross), lerp(232, 502, cross)), fill=color("red"), width=9)
    check = ease_out(norm(local_t, 9.0, 0.7))
    draw.line((1035, 510, lerp(1035, 1076, check), lerp(510, 538, check)), fill=color("green"), width=9)
    if check > 0.5:
        draw.line((1076, 538, lerp(1076, 1180, (check - 0.5) * 2), lerp(538, 438, (check - 0.5) * 2)), fill=color("green"), width=9)


def draw_exercise_scene(draw: ImageDraw.ImageDraw, local_t: float, scene: Scene) -> None:
    mixed = ["BRVM", "Investisseur", "DC/BR", "SGI"]
    correct = ["Investisseur", "SGI", "BRVM", "DC/BR"]
    color_by_label = {label: c for label, c, _ in ACTORS}
    start_x = {label: 748 + i * 116 for i, label in enumerate(mixed)}
    end_x = {label: 748 + i * 116 for i, label in enumerate(correct)}
    move = ease_in_out(norm(local_t, 10.8, 2.2))
    draw_round(draw, (724, 140, 1218, 555), fill=color("white"), outline=(230, 226, 213), radius=24, width=2)
    draw.text((790, 178), "Pause réflexion", font=FONT_H2, fill=color("gold"))
    draw.text((790, 216), "Les cartes se corrigent après la question.", font=FONT_SMALL, fill=color("muted"))
    for label in mixed:
        c = color_by_label[label]
        x = int(lerp(start_x[label], end_x[label], move))
        y = int(350 - 54 * math.sin(math.pi * move) if label in {"BRVM", "DC/BR"} else 350)
        draw_round(draw, (x, y, x + 104, y + 68), fill=color(f"{c}_soft") if f"{c}_soft" in COLORS else color("gray_soft"), outline=color(c), radius=16, width=3)
        draw_centered(draw, (x, y + 4, x + 104, y + 66), label, FONT_TINY if label == "Investisseur" else FONT_SMALL_BOLD, color(c))
    if move > 0.95:
        roles = ["décide", "transmet", "organise", "finalise"]
        for i, role in enumerate(roles):
            draw.text((762 + i * 116, 438), role, font=FONT_TINY, fill=color("green"))
        draw_round(draw, (846, 488, 1112, 530), fill=color("green_soft"), outline=color("green"), radius=15, width=2)
        draw_centered(draw, (846, 488, 1112, 530), "Ordre correct", FONT_SMALL_BOLD, color("green"))


def draw_visual(draw: ImageDraw.ImageDraw, scene: Scene, local_t: float) -> None:
    if scene.visual == "investor":
        draw_investor_scene(draw, local_t, scene)
    elif scene.visual == "sgi":
        draw_sgi_scene(draw, local_t, scene)
    elif scene.visual == "brvm":
        draw_brvm_scene(draw, local_t, scene)
    elif scene.visual == "dcbr":
        draw_dcbr_scene(draw, local_t, scene)
    elif scene.visual in {"flow", "example"}:
        draw_flow_scene(draw, local_t, scene)
    elif scene.visual == "mistake":
        draw_mistake_scene(draw, local_t, scene)
    elif scene.visual == "exercise":
        draw_exercise_scene(draw, local_t, scene)
    elif scene.visual == "conclusion":
        draw_flow_scene(draw, local_t, scene, conclusion=True)


def draw_left_content(draw: ImageDraw.ImageDraw, scene: Scene, local_t: float) -> None:
    y = draw_title_area(draw, scene, local_t)
    if scene.key == "memory":
        # Delay the reveal so it lands on the spoken memory phrase.
        progress = norm(local_t, 3.0, 9.5)
        active = min(3, int(max(0.0, local_t - 3.2) / 2.2)) if local_t >= 3.2 else None
        draw_actor_cards(draw, 54, 430, progress, active=active, token=True)
        return
    if scene.key in {"example", "conclusion"}:
        draw_actor_cards(draw, 54, 430, clamp(local_t / scene.duration), active=active_bullet_index(scene, local_t), token=True)
    elif scene.key == "exercise":
        draw_bullet_cards(draw, scene, local_t, 64, max(322, y + 34))
    else:
        draw_bullet_cards(draw, scene, local_t, 64, max(312, y + 34))


def draw_frame(scene: Scene, local_t: float, absolute_t: float, frame_index: int) -> Image.Image:
    image = Image.new("RGB", (WIDTH, HEIGHT), color("cream"))
    draw = ImageDraw.Draw(image)
    draw_scene_background(draw, scene, absolute_t)
    draw_header(draw, scene, local_t)
    draw_visual(draw, scene, local_t)
    draw_left_content(draw, scene, local_t)
    draw_mini_timeline(draw, scene, local_t)
    return image


def segment_is_usable(path: Path, expected_duration: float) -> bool:
    if not path.exists() or path.stat().st_size < 10_000:
        return False
    try:
        return audio_duration(path) >= max(0.5, expected_duration - 0.75)
    except Exception:
        path.unlink(missing_ok=True)
        return False


def render_segment(scene: Scene, output_path: Path, force: bool = False) -> None:
    if not force and segment_is_usable(output_path, scene.duration):
        return
    output_path.parent.mkdir(parents=True, exist_ok=True)
    frames = max(1, int(round(scene.duration * ANIMATION_FPS)))
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [
        ffmpeg,
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{WIDTH}x{HEIGHT}",
        "-r",
        str(ANIMATION_FPS),
        "-i",
        "-",
        "-an",
        "-vf",
        f"fps={FPS},format=yuv420p",
        "-c:v",
        "libx264",
        "-preset",
        "ultrafast",
        "-tune",
        "animation",
        "-crf",
        "22",
        "-pix_fmt",
        "yuv420p",
        str(output_path),
    ]
    process = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    assert process.stdin is not None
    try:
        for frame_index in range(frames):
            local_t = frame_index / ANIMATION_FPS
            absolute_t = scene.start + local_t
            frame = draw_frame(scene, local_t, absolute_t, frame_index)
            process.stdin.write(np.asarray(frame, dtype=np.uint8).tobytes())
    except BrokenPipeError as exc:
        raise RuntimeError(f"ffmpeg pipe closed while rendering {scene.key}") from exc
    finally:
        process.stdin.close()
    stderr = process.stderr.read().decode("utf-8", errors="ignore") if process.stderr else ""
    code = process.wait()
    if code != 0:
        raise RuntimeError(stderr.strip() or f"ffmpeg failed while rendering {scene.key}")


def concat_segments(entries: list[Path], output_path: Path) -> None:
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    list_path = output_path.with_suffix(".concat.txt")
    list_path.write_text("\n".join(f"file '{path.resolve()}'" for path in entries) + "\n", encoding="utf-8")
    run([ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i", str(list_path), "-c", "copy", str(output_path)])


def mux_audio(video_path: Path, audio_path: Path, output_path: Path) -> None:
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    run([
        ffmpeg,
        "-y",
        "-i",
        str(video_path),
        "-i",
        str(audio_path),
        "-c:v",
        "libx264",
        "-preset",
        "medium",
        "-crf",
        "19",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "160k",
        "-shortest",
        str(output_path),
    ])


def render_thumbnail(output_path: Path) -> None:
    scene = SCENES[1]
    image = draw_frame(scene, 8.0, scene.start + 8.0, 0)
    draw = ImageDraw.Draw(image)
    draw_round(draw, (70, 94, 650, 230), fill=rgba(color("paper"), 0.90), outline=color("green"), radius=24, width=3)
    draw.text((102, 118), "Comprendre la BRVM", font=FONT_H1, fill=color("ink"))
    draw.text((104, 178), "Le circuit d'un ordre", font=FONT_H2, fill=color("green"))
    output_path.parent.mkdir(parents=True, exist_ok=True)
    image.save(output_path, quality=94)


def write_synced_srt(pilot_dir: Path, output_path: Path) -> None:
    source = pilot_dir / "subtitles" / "fr_edge.vtt"
    if source.exists():
        output_path.write_text(source.read_text(encoding="utf-8"), encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Render V3 audio-synced BRVM academy pilot video.")
    parser.add_argument("--pilot-dir", type=Path, default=PILOT_DIR)
    parser.add_argument("--output-name", default="debutant_D1_L01_ecosysteme_brvm_v3.mp4")
    parser.add_argument("--force", action="store_true", help="Regenerate all V3 scene segments.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    pilot_dir = args.pilot_dir
    audio_path = pilot_dir / "audio" / "voiceover_master.mp3"
    if not audio_path.exists():
        raise SystemExit(f"Missing audio file: {audio_path}")
    audio_seconds = audio_duration(audio_path)
    exports_dir = pilot_dir / "exports"
    segments_dir = exports_dir / "v3_audio_driven_segments"
    final_path = exports_dir / args.output_name
    silent_path = exports_dir / "debutant_D1_L01_ecosysteme_brvm_silent_v3.mp4"
    thumbnail_path = exports_dir / "debutant_D1_L01_ecosysteme_brvm_thumbnail_v3.png"
    srt_path = pilot_dir / "subtitles" / "fr_v3.srt"
    exports_dir.mkdir(parents=True, exist_ok=True)

    entries: list[Path] = []
    for index, scene in enumerate(SCENES, start=1):
        segment_path = segments_dir / f"{index:02d}_{scene.key}.mp4"
        render_segment(scene, segment_path, force=args.force)
        entries.append(segment_path)
        print(f"rendered v3 segment {index:02d}: {scene.key} ({scene.duration:.2f}s)")

    concat_segments(entries, silent_path)
    mux_audio(silent_path, audio_path, final_path)
    render_thumbnail(thumbnail_path)
    write_synced_srt(pilot_dir, srt_path)

    summary = {
        "final_video": str(final_path),
        "silent_video": str(silent_path),
        "thumbnail": str(thumbnail_path),
        "subtitles": str(srt_path),
        "audio_seconds": audio_seconds,
        "timeline_end": SCENES[-1].end,
        "animation_version": "v3_audio_driven_cartoon_illustrations",
        "timeline_source": "edge-tts synced subtitle timestamps",
        "notes": [
            "No proportional scene stretching; scene boundaries follow synced audio timestamps.",
            "Icons replaced by code-rendered cartoon people, SGI office, BRVM building and DC/BR registry.",
            "Transitions and card reveals are faster than V2.",
        ],
    }
    (exports_dir / "render_summary_v3.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
