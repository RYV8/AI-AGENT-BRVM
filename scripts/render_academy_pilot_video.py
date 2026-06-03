#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import math
import shutil
import subprocess
import textwrap
import wave
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps


REPO_ROOT = Path(__file__).resolve().parents[1]
PILOT_DIR = REPO_ROOT / "docs" / "academie" / "production" / "debutant_D1_L01_ecosysteme_brvm"
WIDTH = 1280
HEIGHT = 720
FPS = 24
ANIMATION_FPS = 6


SCENES = [
    {
        "duration": 25,
        "image": "01_hook_investisseur.png",
        "title": "Avant d'acheter, comprenez le circuit",
        "subtitle": "Où va votre ordre ?",
        "visual": "investor",
        "signal": True,
    },
    {
        "duration": 30,
        "image": "05_thumbnail_background.png",
        "title": "La phrase à retenir",
        "subtitle": "Vous décidez. La SGI transmet. La BRVM organise. Le DC/BR finalise.",
        "visual": "flow",
        "flow": True,
    },
    {
        "duration": 60,
        "image": "01_hook_investisseur.png",
        "title": "1. L'investisseur décide",
        "subtitle": "La décision commence par votre objectif.",
        "visual": "investor",
        "bullets": ["Pourquoi investir ?", "Combien de temps ?", "Quel montant raisonnable ?", "Quel prix limite ?"],
    },
    {
        "duration": 80,
        "image": "02_sgi_intermediaire.png",
        "title": "2. La SGI transmet",
        "subtitle": "Votre relais opérationnel vers le marché.",
        "visual": "sgi",
        "bullets": ["Compte titres", "Réception de l'ordre", "Transmission au marché", "Suivi et reporting"],
        "mini_flow": ["Compte", "Ordre", "Transmission", "Suivi"],
    },
    {
        "duration": 80,
        "image": "03_marche_organise.png",
        "title": "3. La BRVM organise",
        "subtitle": "Elle organise le marché. Elle ne supprime pas le risque.",
        "visual": "brvm",
        "bullets": ["Règles de cotation", "Cours", "Volumes", "Avis officiels"],
    },
    {
        "duration": 60,
        "image": "04_reglement_livraison.png",
        "title": "4. Le DC/BR finalise",
        "subtitle": "La partie post-marché donne une trace à l'opération.",
        "visual": "dcbr",
        "bullets": ["Règlement-livraison", "Conservation des titres", "Trace de l'opération"],
        "mini_flow": ["Transaction", "Règlement", "Conservation"],
    },
    {
        "duration": 80,
        "image": "05_thumbnail_background.png",
        "title": "Exemple BRVM",
        "subtitle": "Sonatel ou Ecobank: même circuit d'ordre.",
        "warning": "Exemple pédagogique, pas une recommandation",
        "visual": "flow",
        "flow": True,
        "token": True,
    },
    {
        "duration": 60,
        "image": "03_marche_organise.png",
        "title": "Erreur à éviter",
        "subtitle": "Croire que la bourse est un achat direct sans cadre.",
        "visual": "brvm",
        "compare": True,
    },
    {
        "duration": 50,
        "image": "04_reglement_livraison.png",
        "title": "Votre tour",
        "subtitle": "Remettez le circuit dans le bon ordre.",
        "visual": "exercise",
        "exercise": True,
    },
    {
        "duration": 40,
        "image": "05_thumbnail_background.png",
        "title": "Le réflexe numéro 1",
        "subtitle": "Comprendre le circuit avant de choisir une action.",
        "visual": "flow",
        "flow": True,
        "token": True,
        "next": "Prochaine leçon : Lire une cotation",
    },
]

SORA_CLIPS_BY_SCENE = {
    1: "01_intro_circuit.mp4",
    4: "02_transmission_sgi.mp4",
    5: "03_marche_organise.mp4",
    6: "04_finalisation_post_marche.mp4",
    10: "05_conclusion_schema.mp4",
}


COLORS = {
    "cream": (247, 244, 235),
    "paper": (255, 252, 244),
    "ink": (24, 33, 43),
    "muted": (88, 96, 108),
    "blue": (24, 80, 150),
    "green": (33, 128, 100),
    "gold": (191, 142, 43),
    "gray": (55, 63, 72),
    "red": (164, 64, 64),
    "line": (42, 50, 58),
}


ACTORS = [
    ("Investisseur", COLORS["blue"]),
    ("SGI", COLORS["green"]),
    ("BRVM", COLORS["gold"]),
    ("DC/BR", COLORS["gray"]),
]


def find_font(candidates: list[str], size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for candidate in candidates:
        path = Path(candidate)
        if path.exists():
            return ImageFont.truetype(str(path), size=size)
    for root in [Path("/usr/share/fonts"), Path.home() / ".fonts"]:
        if root.exists():
            for font_path in root.rglob("*.ttf"):
                if any(name in font_path.name.lower() for name in ["dejavu", "inter", "arial", "liberation"]):
                    return ImageFont.truetype(str(font_path), size=size)
    return ImageFont.load_default()


FONT_TITLE = find_font(["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"], 43)
FONT_SUBTITLE = find_font(["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"], 25)
FONT_MED = find_font(["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"], 24)
FONT_SMALL = find_font(["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"], 20)
FONT_TINY = find_font(["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"], 16)
FONT_BOLD_SMALL = find_font(["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"], 20)


def run(cmd: list[str]) -> None:
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or result.stdout.strip() or "command failed")


def clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, value))


def norm(progress: float, start: float, duration: float) -> float:
    if duration <= 0:
        return 1.0 if progress >= start else 0.0
    return clamp((progress - start) / duration)


def ease_out_cubic(value: float) -> float:
    value = clamp(value)
    return 1 - (1 - value) ** 3


def ease_in_out(value: float) -> float:
    value = clamp(value)
    return value * value * (3 - 2 * value)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * clamp(t)


def with_alpha(color: tuple[int, int, int], alpha: float) -> tuple[int, int, int, int]:
    return (*color, int(255 * clamp(alpha)))


def audio_duration(path: Path) -> float:
    ffprobe = shutil.which("ffprobe")
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    if ffprobe:
        result = subprocess.run(
            [ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "default=nk=1:nw=1", str(path)],
            capture_output=True,
            text=True,
        )
        if result.returncode == 0 and result.stdout.strip():
            return float(result.stdout.strip())
    wav_path = path.with_suffix(".duration.wav")
    run([ffmpeg, "-y", "-i", str(path), "-ac", "1", "-ar", "16000", str(wav_path)])
    with wave.open(str(wav_path), "rb") as handle:
        duration = handle.getnframes() / float(handle.getframerate())
    wav_path.unlink(missing_ok=True)
    return duration


def resize_cover(image: Image.Image, progress: float) -> Image.Image:
    # Keep the background stable and cheap to render; the pedagogical motion is
    # carried by controlled overlays, arrows, cards and icons.
    return ImageOps.fit(image.convert("RGB"), (WIDTH, HEIGHT), method=Image.Resampling.LANCZOS)


def overlay_tint(frame: Image.Image) -> Image.Image:
    overlay = Image.new("RGBA", frame.size, (9, 20, 28, 0))
    draw = ImageDraw.Draw(overlay)
    draw.rectangle((0, 0, WIDTH, HEIGHT), fill=(8, 18, 26, 108))
    draw.rectangle((0, 0, int(WIDTH * 0.585), HEIGHT), fill=(247, 244, 235, 232))
    draw.rectangle((int(WIDTH * 0.585), 0, WIDTH, HEIGHT), fill=(8, 18, 26, 38))
    return Image.alpha_composite(frame.convert("RGBA"), overlay)


def wrap_text(text: str, font: ImageFont.ImageFont, max_width: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    current = ""
    probe = Image.new("RGB", (10, 10))
    draw = ImageDraw.Draw(probe)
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


def draw_text_lines(
    draw: ImageDraw.ImageDraw,
    x: int,
    y: int,
    text: str,
    font: ImageFont.ImageFont,
    fill: tuple[int, int, int, int],
    max_width: int,
    line_height: int,
) -> int:
    for line in wrap_text(text, font, max_width):
        draw.text((x, y), line, font=font, fill=fill)
        y += line_height
    return y


def rounded_rect(
    draw: ImageDraw.ImageDraw,
    box: tuple[int, int, int, int],
    fill: tuple[int, int, int] | tuple[int, int, int, int],
    outline: tuple[int, int, int] | tuple[int, int, int, int] | None = None,
    radius: int = 14,
    width: int = 2,
) -> None:
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def draw_centered_text(
    draw: ImageDraw.ImageDraw,
    box: tuple[int, int, int, int],
    text: str,
    font: ImageFont.ImageFont,
    fill: tuple[int, int, int, int],
) -> None:
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    x1, y1, x2, y2 = box
    draw.text((x1 + (x2 - x1 - tw) / 2, y1 + (y2 - y1 - th) / 2 - 2), text, font=font, fill=fill)


def draw_badge(draw: ImageDraw.ImageDraw, progress: float) -> None:
    t = ease_out_cubic(norm(progress, 0.02, 0.16))
    x = int(52 - 22 * (1 - t))
    alpha = t
    rounded_rect(draw, (x, 44, x + 225, 82), fill=with_alpha(COLORS["green"], alpha), radius=16)
    draw.text((x + 21, 53), "DÉBUTANT - LEÇON 1", font=FONT_TINY, fill=with_alpha((255, 255, 255), alpha))


def draw_text_block(draw: ImageDraw.ImageDraw, progress: float, title: str, subtitle: str | None) -> int:
    t = ease_out_cubic(norm(progress, 0.08, 0.22))
    x = int(72 - 26 * (1 - t))
    y = 118
    y = draw_text_lines(draw, x, y, title, FONT_TITLE, with_alpha(COLORS["ink"], t), 610, 53)
    if subtitle:
        y += 12
        sub_t = ease_out_cubic(norm(progress, 0.18, 0.22))
        y = draw_text_lines(draw, x, y, subtitle, FONT_SUBTITLE, with_alpha(COLORS["muted"], sub_t), 600, 34)
    return y


def draw_arrow_reveal(
    draw: ImageDraw.ImageDraw,
    start: tuple[float, float],
    end: tuple[float, float],
    progress: float,
    color: tuple[int, int, int] | tuple[int, int, int, int],
    width: int = 4,
) -> None:
    p = ease_in_out(progress)
    if p <= 0:
        return
    x1, y1 = start
    x2, y2 = end
    x = lerp(x1, x2, p)
    y = lerp(y1, y2, p)
    draw.line((x1, y1, x, y), fill=color, width=width)
    if p > 0.82:
        angle = math.atan2(y2 - y1, x2 - x1)
        size = width * 3.2
        points = [
            (x, y),
            (x - size * math.cos(angle - 0.45), y - size * math.sin(angle - 0.45)),
            (x - size * math.cos(angle + 0.45), y - size * math.sin(angle + 0.45)),
        ]
        draw.polygon(points, fill=color)


def draw_investor_icon(draw: ImageDraw.ImageDraw, cx: int, cy: int, scale: float, alpha: float) -> None:
    blue = with_alpha(COLORS["blue"], alpha)
    dark = with_alpha(COLORS["ink"], alpha)
    paper = with_alpha(COLORS["paper"], alpha)
    r = int(28 * scale)
    draw.ellipse((cx - r, cy - int(92 * scale), cx + r, cy - int(36 * scale)), fill=blue)
    draw.rounded_rectangle((cx - int(55 * scale), cy - int(30 * scale), cx + int(55 * scale), cy + int(78 * scale)), radius=int(24 * scale), fill=blue)
    draw.rounded_rectangle((cx + int(36 * scale), cy - int(8 * scale), cx + int(120 * scale), cy + int(62 * scale)), radius=int(10 * scale), fill=paper, outline=dark, width=max(2, int(2 * scale)))
    draw.line((cx + int(52 * scale), cy + int(15 * scale), cx + int(104 * scale), cy + int(15 * scale)), fill=with_alpha(COLORS["green"], alpha), width=max(2, int(3 * scale)))
    draw.line((cx + int(52 * scale), cy + int(35 * scale), cx + int(90 * scale), cy + int(35 * scale)), fill=with_alpha(COLORS["gold"], alpha), width=max(2, int(3 * scale)))


def draw_sgi_icon(draw: ImageDraw.ImageDraw, cx: int, cy: int, scale: float, alpha: float) -> None:
    green = with_alpha(COLORS["green"], alpha)
    blue = with_alpha(COLORS["blue"], alpha)
    dark = with_alpha(COLORS["ink"], alpha)
    paper = with_alpha(COLORS["paper"], alpha)
    draw.rounded_rectangle((cx - int(125 * scale), cy + int(40 * scale), cx + int(125 * scale), cy + int(92 * scale)), radius=int(12 * scale), fill=green)
    for offset, color in [(-62, blue), (62, green)]:
        draw.ellipse((cx + int(offset * scale) - int(22 * scale), cy - int(72 * scale), cx + int(offset * scale) + int(22 * scale), cy - int(28 * scale)), fill=color)
        draw.rounded_rectangle((cx + int(offset * scale) - int(38 * scale), cy - int(20 * scale), cx + int(offset * scale) + int(38 * scale), cy + int(42 * scale)), radius=int(16 * scale), fill=color)
    draw.rounded_rectangle((cx - int(32 * scale), cy - int(24 * scale), cx + int(42 * scale), cy + int(34 * scale)), radius=int(8 * scale), fill=paper, outline=dark, width=max(2, int(2 * scale)))
    draw_arrow_reveal(draw, (cx - int(18 * scale), cy + int(6 * scale)), (cx + int(74 * scale), cy + int(6 * scale)), 1.0, with_alpha(COLORS["gold"], alpha), max(3, int(4 * scale)))


def draw_brvm_icon(draw: ImageDraw.ImageDraw, cx: int, cy: int, scale: float, alpha: float) -> None:
    gold = with_alpha(COLORS["gold"], alpha)
    dark = with_alpha(COLORS["ink"], alpha)
    paper = with_alpha(COLORS["paper"], alpha)
    base_y = cy + int(88 * scale)
    draw.polygon([(cx - int(135 * scale), cy - int(48 * scale)), (cx, cy - int(120 * scale)), (cx + int(135 * scale), cy - int(48 * scale))], fill=gold)
    draw.rounded_rectangle((cx - int(118 * scale), cy - int(46 * scale), cx + int(118 * scale), base_y), radius=int(8 * scale), fill=paper, outline=gold, width=max(3, int(4 * scale)))
    for i in range(4):
        x = cx - int(78 * scale) + int(i * 52 * scale)
        draw.rounded_rectangle((x, cy - int(24 * scale), x + int(24 * scale), base_y - int(20 * scale)), radius=int(5 * scale), fill=with_alpha(COLORS["gold"], alpha * 0.85))
    draw.rectangle((cx - int(132 * scale), base_y - int(18 * scale), cx + int(132 * scale), base_y + int(8 * scale)), fill=dark)
    for row in range(3):
        y = cy + int((-16 + row * 24) * scale)
        draw.line((cx + int(150 * scale), y, cx + int(255 * scale), y), fill=with_alpha(COLORS["green"], alpha * 0.75), width=max(2, int(3 * scale)))


def draw_dcbr_icon(draw: ImageDraw.ImageDraw, cx: int, cy: int, scale: float, alpha: float) -> None:
    gray = with_alpha(COLORS["gray"], alpha)
    green = with_alpha(COLORS["green"], alpha)
    gold = with_alpha(COLORS["gold"], alpha)
    paper = with_alpha(COLORS["paper"], alpha)
    draw.rounded_rectangle((cx - int(118 * scale), cy - int(96 * scale), cx + int(92 * scale), cy + int(84 * scale)), radius=int(16 * scale), fill=paper, outline=gray, width=max(3, int(4 * scale)))
    for i in range(4):
        y = cy - int(54 * scale) + int(i * 34 * scale)
        draw.line((cx - int(82 * scale), y, cx + int(54 * scale), y), fill=with_alpha(COLORS["muted"], alpha * 0.6), width=max(2, int(2 * scale)))
    draw.ellipse((cx + int(38 * scale), cy - int(126 * scale), cx + int(166 * scale), cy - int(72 * scale)), fill=gold)
    draw.rectangle((cx + int(38 * scale), cy - int(100 * scale), cx + int(166 * scale), cy + int(34 * scale)), fill=gold)
    draw.ellipse((cx + int(38 * scale), cy + int(8 * scale), cx + int(166 * scale), cy + int(62 * scale)), fill=with_alpha(COLORS["gold"], alpha * 0.82))
    draw.line((cx + int(62 * scale), cy - int(20 * scale), cx + int(94 * scale), cy + int(15 * scale), cx + int(150 * scale), cy - int(52 * scale)), fill=green, width=max(5, int(7 * scale)), joint="curve")


def draw_visual_panel(draw: ImageDraw.ImageDraw, scene: dict, progress: float, seconds: float) -> None:
    panel_t = ease_out_cubic(norm(progress, 0.10, 0.24))
    if panel_t <= 0:
        return
    x1 = int(792 + 26 * (1 - panel_t))
    y1, x2, y2 = 118, 1195, 575
    rounded_rect(draw, (x1, y1, x2, y2), fill=with_alpha((255, 255, 255), 0.78 * panel_t), outline=with_alpha((255, 255, 255), 0.50 * panel_t), radius=18, width=2)
    kind = scene.get("visual")
    cx = int((x1 + x2) / 2)
    cy = int((y1 + y2) / 2 + 10 * math.sin(seconds * 1.1))
    alpha = panel_t
    if kind == "investor":
        draw_investor_icon(draw, cx - 25, cy + 30, 1.25, alpha)
    elif kind == "sgi":
        draw_sgi_icon(draw, cx, cy + 30, 1.15, alpha)
    elif kind == "brvm":
        draw_brvm_icon(draw, cx - 35, cy + 35, 1.0, alpha)
    elif kind == "dcbr":
        draw_dcbr_icon(draw, cx - 20, cy + 35, 1.05, alpha)
    elif kind in {"flow", "exercise"}:
        small_kinds = ["investor", "sgi", "brvm", "dcbr"]
        centers = [(cx - 120, cy - 72), (cx + 78, cy - 72), (cx - 120, cy + 112), (cx + 78, cy + 112)]
        for idx, (sub_kind, center) in enumerate(zip(small_kinds, centers)):
            local = ease_out_cubic(norm(progress, 0.13 + idx * 0.07, 0.20)) * alpha
            if sub_kind == "investor":
                draw_investor_icon(draw, center[0], center[1], 0.48, local)
            elif sub_kind == "sgi":
                draw_sgi_icon(draw, center[0], center[1], 0.46, local)
            elif sub_kind == "brvm":
                draw_brvm_icon(draw, center[0], center[1], 0.40, local)
            else:
                draw_dcbr_icon(draw, center[0], center[1], 0.42, local)
        for start, end in [((cx - 56, cy - 62), (cx + 12, cy - 62)), ((cx + 78, cy - 8), (cx + 78, cy + 50)), ((cx + 12, cy + 102), (cx - 56, cy + 102))]:
            draw_arrow_reveal(draw, start, end, norm(progress, 0.30, 0.32), with_alpha(COLORS["line"], alpha), 4)

    # Subtle moving dots so the panel never feels frozen.
    for i in range(6):
        phase = (seconds * 0.12 + i / 6) % 1.0
        px = int(lerp(x1 + 40, x2 - 40, phase))
        py = int(y2 - 34 - 16 * math.sin(seconds * 1.4 + i))
        draw.ellipse((px - 3, py - 3, px + 3, py + 3), fill=with_alpha(COLORS["green" if i % 2 else "gold"], 0.35 * alpha))


def draw_flow(draw: ImageDraw.ImageDraw, x: int, y: int, progress: float, scale: float = 1.0, token: bool = False) -> None:
    block_w = int(142 * scale)
    block_h = int(58 * scale)
    gap = int(27 * scale)
    centers: list[tuple[int, int]] = []
    for idx, (label, color) in enumerate(ACTORS):
        appear = ease_out_cubic(norm(progress, 0.10 + idx * 0.11, 0.18))
        bx = x + idx * (block_w + gap)
        by = int(y + 20 * (1 - appear))
        pulse = 1.0 + 0.025 * math.sin(progress * math.pi * 8 + idx) * appear
        cx = bx + block_w // 2
        cy = by + block_h // 2
        bw = int(block_w * pulse)
        bh = int(block_h * pulse)
        box = (cx - bw // 2, cy - bh // 2, cx + bw // 2, cy + bh // 2)
        rounded_rect(draw, box, fill=with_alpha(color, appear), radius=int(13 * scale))
        draw_centered_text(draw, box, label, FONT_SMALL, with_alpha((255, 255, 255), appear))
        centers.append((cx, cy))
        if idx < len(ACTORS) - 1:
            arrow_p = norm(progress, 0.21 + idx * 0.11, 0.15)
            start = (bx + block_w + int(5 * scale), y + block_h // 2)
            end = (bx + block_w + gap - int(4 * scale), y + block_h // 2)
            draw_arrow_reveal(draw, start, end, arrow_p, with_alpha(COLORS["line"], appear), max(2, int(3 * scale)))
    if token and centers:
        t = ease_in_out(norm(progress, 0.12, 0.74))
        span = (len(centers) - 1) * t
        idx = min(len(centers) - 2, int(span))
        local = span - idx
        x1, y1 = centers[idx]
        x2, y2 = centers[idx + 1]
        px = lerp(x1, x2, local)
        py = lerp(y1 - int(44 * scale), y2 - int(44 * scale), local)
        draw.ellipse((px - 11, py - 11, px + 11, py + 11), fill=with_alpha(COLORS["gold"], 1.0))
        draw.ellipse((px - 5, py - 5, px + 5, py + 5), fill=with_alpha((255, 255, 255), 1.0))


def draw_mini_flow(draw: ImageDraw.ImageDraw, labels: list[str], x: int, y: int, progress: float) -> None:
    if not labels:
        return
    w = 132 if len(labels) <= 3 else 116
    h = 42
    gap = 18
    for idx, label in enumerate(labels):
        t = ease_out_cubic(norm(progress, 0.28 + idx * 0.08, 0.16))
        bx = int(x + idx * (w + gap))
        by = int(y + 16 * (1 - t))
        rounded_rect(draw, (bx, by, bx + w, by + h), fill=with_alpha((255, 255, 255), 0.90 * t), outline=with_alpha(COLORS["green"], t), radius=11)
        draw_centered_text(draw, (bx, by, bx + w, by + h), label, FONT_TINY, with_alpha(COLORS["ink"], t))
        if idx < len(labels) - 1:
            draw_arrow_reveal(draw, (bx + w + 3, by + h / 2), (bx + w + gap - 4, by + h / 2), norm(progress, 0.34 + idx * 0.08, 0.12), with_alpha(COLORS["line"], t), 3)


def draw_bullets(draw: ImageDraw.ImageDraw, bullets: list[str], x: int, y: int, progress: float) -> None:
    for idx, bullet in enumerate(bullets):
        t = ease_out_cubic(norm(progress, 0.30 + idx * 0.09, 0.18))
        by = int(y + idx * 43 + 18 * (1 - t))
        draw.ellipse((x, by + 8, x + 12, by + 20), fill=with_alpha(COLORS["green"], t))
        draw.text((x + 25, by), bullet, font=FONT_MED, fill=with_alpha(COLORS["ink"], t))


def draw_warning(draw: ImageDraw.ImageDraw, y: int, text: str, progress: float) -> int:
    t = ease_out_cubic(norm(progress, 0.26, 0.20))
    box = (72, y + 18, 580, y + 62)
    rounded_rect(draw, box, fill=with_alpha((255, 246, 222), 0.95 * t), outline=with_alpha(COLORS["gold"], t), radius=13)
    draw.text((92, y + 29), text, font=FONT_TINY, fill=with_alpha(COLORS["ink"], t))
    return y + 72


def draw_signal(draw: ImageDraw.ImageDraw, progress: float) -> None:
    p = norm(progress, 0.44, 0.40)
    start = (215, 460)
    mid = (440, 460)
    end = (655, 418)
    draw_arrow_reveal(draw, start, mid, min(1, p * 1.4), with_alpha(COLORS["gold"], 0.85), 5)
    draw_arrow_reveal(draw, mid, end, max(0, p * 1.4 - 0.4), with_alpha(COLORS["green"], 0.85), 5)
    dot_p = ease_in_out(p)
    px = lerp(start[0], end[0], dot_p)
    py = lerp(start[1], end[1], dot_p)
    draw.ellipse((px - 8, py - 8, px + 8, py + 8), fill=with_alpha(COLORS["gold"], p))


def draw_compare(draw: ImageDraw.ImageDraw, progress: float) -> None:
    y = 436
    left = (76, y, 338, y + 138)
    right = (380, y, 662, y + 138)
    lt = ease_out_cubic(norm(progress, 0.28, 0.18))
    rt = ease_out_cubic(norm(progress, 0.43, 0.18))
    rounded_rect(draw, left, fill=with_alpha((255, 239, 239), 0.96 * lt), outline=with_alpha(COLORS["red"], lt), radius=15)
    rounded_rect(draw, right, fill=with_alpha((232, 247, 240), 0.96 * rt), outline=with_alpha(COLORS["green"], rt), radius=15)
    draw.text((112, y + 24), "Achat direct", font=FONT_SMALL, fill=with_alpha(COLORS["red"], lt))
    draw.text((134, y + 58), "informel", font=FONT_SMALL, fill=with_alpha(COLORS["red"], lt))
    cross = ease_out_cubic(norm(progress, 0.56, 0.16))
    draw.line((104, y + 108, lerp(104, 312, cross), lerp(y + 108, y + 34, cross)), fill=with_alpha(COLORS["red"], cross), width=6)
    draw.line((104, y + 34, lerp(104, 312, cross), lerp(y + 34, y + 108, cross)), fill=with_alpha(COLORS["red"], cross), width=6)
    draw.text((424, y + 24), "Marché", font=FONT_SMALL, fill=with_alpha(COLORS["green"], rt))
    draw.text((410, y + 58), "organise", font=FONT_SMALL, fill=with_alpha(COLORS["green"], rt))
    check = ease_out_cubic(norm(progress, 0.66, 0.18))
    draw.line((430, y + 106, lerp(430, 480, check), lerp(y + 106, y + 126, check)), fill=with_alpha(COLORS["green"], check), width=7)
    if check > 0.5:
        draw.line((480, y + 126, lerp(480, 610, (check - 0.5) * 2), lerp(y + 126, y + 38, (check - 0.5) * 2)), fill=with_alpha(COLORS["green"], check), width=7)
    reminders = ["Intermédiaire agréé", "Règles", "Avis d'opération"]
    for idx, label in enumerate(reminders):
        t = ease_out_cubic(norm(progress, 0.72 + idx * 0.06, 0.12))
        draw.text((92 + idx * 185, 608), label, font=FONT_TINY, fill=with_alpha(COLORS["ink"], t))


def draw_exercise(draw: ImageDraw.ImageDraw, progress: float) -> None:
    mixed = ["BRVM", "Investisseur", "DC/BR", "SGI"]
    correct = ["Investisseur", "SGI", "BRVM", "DC/BR"]
    color_by_label = {label: color for label, color in ACTORS}
    start_x = {label: 78 + idx * 150 for idx, label in enumerate(mixed)}
    end_x = {label: 78 + idx * 150 for idx, label in enumerate(correct)}
    move = ease_in_out(norm(progress, 0.42, 0.30))
    y = 452
    for label in mixed:
        appear = ease_out_cubic(norm(progress, 0.18, 0.20))
        x = int(lerp(start_x[label], end_x[label], move))
        rounded_rect(draw, (x, y, x + 128, y + 62), fill=with_alpha(color_by_label[label], appear), radius=15)
        draw_centered_text(draw, (x, y, x + 128, y + 62), label, FONT_SMALL, with_alpha((255, 255, 255), appear))
    if move > 0.9:
        t = ease_out_cubic(norm(progress, 0.72, 0.18))
        roles = ["décide", "transmet", "organise", "finalise"]
        for idx, role in enumerate(roles):
            draw.text((96 + idx * 150, 535), role, font=FONT_TINY, fill=with_alpha(COLORS["green"], t))
        draw.text((96, 590), "Ordre correct", font=FONT_MED, fill=with_alpha(COLORS["green"], t))


def draw_scene(scene: dict, base_image: Image.Image, progress: float, frame_index: int, total_frames: int) -> Image.Image:
    seconds = frame_index / ANIMATION_FPS
    frame = resize_cover(base_image, progress)
    frame = ImageEnhance.Color(frame).enhance(0.88)
    frame = ImageEnhance.Contrast(frame).enhance(0.96)
    canvas = overlay_tint(frame)
    draw = ImageDraw.Draw(canvas)

    draw_visual_panel(draw, scene, progress, seconds)
    draw_badge(draw, progress)
    y = draw_text_block(draw, progress, scene["title"], scene.get("subtitle"))

    if scene.get("warning"):
        y = draw_warning(draw, y, scene["warning"], progress)

    if scene.get("signal"):
        draw_signal(draw, progress)
    if scene.get("flow"):
        draw_flow(draw, 72, max(425, y + 28), progress, scale=0.86, token=bool(scene.get("token")))
    if scene.get("mini_flow"):
        draw_mini_flow(draw, scene["mini_flow"], 82, max(390, y + 22), progress)
    if scene.get("bullets"):
        offset = 68 if scene.get("mini_flow") else 0
        draw_bullets(draw, scene["bullets"], 82, max(398 + offset, y + 28 + offset), progress)
    if scene.get("compare"):
        draw_compare(draw, progress)
    if scene.get("exercise"):
        draw_exercise(draw, progress)
    if scene.get("next"):
        t = ease_out_cubic(norm(progress, 0.72, 0.20))
        draw.text((72, 622), scene["next"], font=FONT_MED, fill=with_alpha(COLORS["gold"], t))

    return canvas.convert("RGB")


def allocate_scene_durations(audio_seconds: float | None) -> list[float]:
    base = [float(scene["duration"]) for scene in SCENES]
    if not audio_seconds:
        return base
    total = sum(base)
    target = max(audio_seconds + 2.0, total * 0.65)
    factor = target / total
    return [duration * factor for duration in base]


def segment_is_usable(path: Path, expected_duration: float) -> bool:
    if not path.exists() or path.stat().st_size < 10_000:
        return False
    try:
        return audio_duration(path) >= max(0.5, expected_duration - 0.75)
    except Exception:
        path.unlink(missing_ok=True)
        return False


def render_animated_card_segment(scene: dict, image_path: Path, duration: float, output_path: Path) -> None:
    if segment_is_usable(output_path, duration):
        return
    output_path.parent.mkdir(parents=True, exist_ok=True)
    base_image = Image.open(image_path).convert("RGB")
    frames = max(1, int(round(duration * ANIMATION_FPS)))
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
        "23",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(output_path),
    ]
    process = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    assert process.stdin is not None
    try:
        for frame_index in range(frames):
            progress = frame_index / max(1, frames - 1)
            frame = draw_scene(scene, base_image, progress, frame_index, frames)
            process.stdin.write(np.asarray(frame, dtype=np.uint8).tobytes())
    except BrokenPipeError as exc:
        raise RuntimeError("ffmpeg pipe closed during animated render") from exc
    finally:
        process.stdin.close()
    stderr = process.stderr.read().decode("utf-8", errors="ignore") if process.stderr else ""
    return_code = process.wait()
    if return_code != 0:
        raise RuntimeError(stderr.strip() or f"ffmpeg failed while rendering {output_path}")


def concat_segments(entries: list[Path], output_path: Path) -> None:
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    concat_path = output_path.with_suffix(".concat.txt")
    concat_path.write_text("\n".join(f"file '{path.resolve()}'" for path in entries) + "\n", encoding="utf-8")
    try:
        run([ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_path), "-c", "copy", str(output_path)])
    except RuntimeError:
        run([
            ffmpeg,
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(concat_path),
            "-an",
            "-c:v",
            "libx264",
            "-preset",
            "ultrafast",
            "-crf",
            "23",
            "-pix_fmt",
            "yuv420p",
            str(output_path),
        ])


def render_silent_video(pilot_dir: Path, output_path: Path, audio_seconds: float | None) -> None:
    images_dir = pilot_dir / "images"
    durations = allocate_scene_durations(audio_seconds)
    segments_dir = output_path.parent / "animated_segments"
    cards_dir = output_path.parent / "scene_cards"
    segments_dir.mkdir(parents=True, exist_ok=True)
    cards_dir.mkdir(parents=True, exist_ok=True)
    entries: list[Path] = []

    for index, (scene, duration) in enumerate(zip(SCENES, durations), start=1):
        image_path = images_dir / scene["image"]
        if not image_path.exists():
            raise RuntimeError(f"Missing image asset: {image_path}")
        card_path = cards_dir / f"scene_{index:02d}.png"
        draw_scene(scene, Image.open(image_path).convert("RGB"), 0.55, 0, 1).save(card_path)
        segment_path = segments_dir / f"scene_{index:02d}_animated.mp4"
        render_animated_card_segment(scene, image_path, duration, segment_path)
        entries.append(segment_path)

    concat_segments(entries, output_path)


def render_sora_enriched_silent_video(pilot_dir: Path, output_path: Path, audio_seconds: float | None) -> list[str]:
    clips_dir = pilot_dir / "video_clips"
    missing = [name for name in SORA_CLIPS_BY_SCENE.values() if not (clips_dir / name).exists()]
    if missing:
        return []

    images_dir = pilot_dir / "images"
    durations = allocate_scene_durations(audio_seconds)
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    cards_dir = output_path.parent / "scene_cards"
    segments_dir = output_path.parent / "sora_segments_v2_accents"
    cards_dir.mkdir(parents=True, exist_ok=True)
    segments_dir.mkdir(parents=True, exist_ok=True)
    entries: list[Path] = []
    integrated: list[str] = []

    for index, (scene, duration) in enumerate(zip(SCENES, durations), start=1):
        image_path = images_dir / scene["image"]
        if not image_path.exists():
            raise RuntimeError(f"Missing image asset: {image_path}")
        card_path = cards_dir / f"scene_{index:02d}.png"
        draw_scene(scene, Image.open(image_path).convert("RGB"), 0.55, 0, 1).save(card_path)

        remaining = duration
        sora_name = SORA_CLIPS_BY_SCENE.get(index)
        if sora_name:
            sora_path = clips_dir / sora_name
            if sora_path.exists():
                clip_segment = segments_dir / f"scene_{index:02d}_sora.mp4"
                clip_duration = min(8.0, remaining)
                if not segment_is_usable(clip_segment, clip_duration):
                    run([
                        ffmpeg,
                        "-y",
                        "-i",
                        str(sora_path),
                        "-t",
                        f"{clip_duration:.3f}",
                        "-vf",
                        f"scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=increase,crop={WIDTH}:{HEIGHT},format=yuv420p,fps={FPS}",
                        "-an",
                        "-c:v",
                        "libx264",
                        "-preset",
                        "ultrafast",
                        "-crf",
                        "23",
                        str(clip_segment),
                    ])
                entries.append(clip_segment)
                integrated.append(str(sora_path))
                remaining -= clip_duration

        if remaining > 0.2:
            card_segment = segments_dir / f"scene_{index:02d}_animated_card.mp4"
            render_animated_card_segment(scene, image_path, remaining, card_segment)
            entries.append(card_segment)

    concat_segments(entries, output_path)
    return integrated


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
        "20",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "160k",
        "-shortest",
        str(output_path),
    ])


def render_thumbnail(pilot_dir: Path, output_path: Path) -> None:
    image_path = pilot_dir / "images" / "05_thumbnail_background.png"
    base = Image.open(image_path).convert("RGB")
    canvas = overlay_tint(resize_cover(base, 0.0))
    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle((70, 70, 290, 112), radius=18, fill=COLORS["green"])
    draw.text((92, 80), "DÉBUTANT - LEÇON 1", font=FONT_TINY, fill=(255, 255, 255))
    y = 170
    for line in ["Comprendre", "la BRVM"]:
        draw.text((76, y), line, font=FONT_TITLE, fill=COLORS["ink"])
        y += 58
    draw.text((80, y + 8), "Le circuit d'un ordre", font=FONT_SUBTITLE, fill=COLORS["muted"])
    draw_flow(draw, 80, 520, 1.0, scale=0.82, token=True)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(output_path, quality=94)


def extract_script_text(pilot_dir: Path) -> str:
    content = (pilot_dir / "01_script_audio_elevenlabs.md").read_text(encoding="utf-8")
    markers = ["## Texte final à envoyer à ElevenLabs", "## Texte final a envoyer a ElevenLabs"]
    marker = next((candidate for candidate in markers if candidate in content), None)
    if marker is None:
        raise RuntimeError("Audio script marker not found")
    text = content.split(marker, 1)[1].strip()
    paragraphs = []
    for paragraph in text.split("\n\n"):
        paragraph = paragraph.strip()
        if paragraph and not paragraph.startswith("#"):
            paragraphs.append(paragraph.replace("\n", " "))
    return "\n\n".join(paragraphs)


def write_placeholder_srt(pilot_dir: Path, output_path: Path, audio_seconds: float | None = None) -> None:
    paragraphs = [p.strip() for p in extract_script_text(pilot_dir).split("\n\n") if p.strip()]
    selected = paragraphs[:22]
    total = int(audio_seconds or max(120, len(selected) * 7))
    step = max(5, total // max(1, len(selected)))
    lines: list[str] = []
    start = 0
    for idx, paragraph in enumerate(selected, 1):
        end = min(total, start + step)
        lines.append(str(idx))
        lines.append(f"00:{start//60:02d}:{start%60:02d},000 --> 00:{end//60:02d}:{end%60:02d},000")
        wrapped = textwrap.wrap(paragraph.replace('"', ''), width=58)[:2]
        lines.extend(wrapped)
        lines.append("")
        start = end
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text("\n".join(lines), encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Render the BRVM academy pilot video from generated assets.")
    parser.add_argument("--pilot-dir", type=Path, default=PILOT_DIR)
    parser.add_argument("--output-name", default="debutant_D1_L01_ecosysteme_brvm.mp4")
    parser.add_argument("--no-sora", action="store_true", help="Render the animated coded version without Sora clips.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    pilot_dir = args.pilot_dir
    audio_path = pilot_dir / "audio" / "voiceover_master.mp3"
    audio_seconds = audio_duration(audio_path) if audio_path.exists() else None
    exports_dir = pilot_dir / "exports"
    exports_dir.mkdir(parents=True, exist_ok=True)
    final_path = exports_dir / args.output_name
    thumbnail_path = exports_dir / "debutant_D1_L01_ecosysteme_brvm_thumbnail.png"
    srt_path = pilot_dir / "subtitles" / "fr.srt"

    integrated_sora_clips: list[str] = []
    if not args.no_sora:
        sora_silent_path = exports_dir / "debutant_D1_L01_ecosysteme_brvm_sora_silent_v2.mp4"
        integrated_sora_clips = render_sora_enriched_silent_video(pilot_dir, sora_silent_path, audio_seconds)
        silent_path = sora_silent_path if integrated_sora_clips else exports_dir / "debutant_D1_L01_ecosysteme_brvm_silent_v2.mp4"
    else:
        silent_path = exports_dir / "debutant_D1_L01_ecosysteme_brvm_silent_v2.mp4"

    if not integrated_sora_clips:
        render_silent_video(pilot_dir, silent_path, audio_seconds)

    if audio_path.exists():
        mux_audio(silent_path, audio_path, final_path)
    else:
        shutil.copyfile(silent_path, final_path)
    render_thumbnail(pilot_dir, thumbnail_path)
    write_placeholder_srt(pilot_dir, srt_path, audio_seconds)
    summary = {
        "final_video": str(final_path),
        "silent_video": str(silent_path),
        "thumbnail": str(thumbnail_path),
        "subtitles_draft": str(srt_path),
        "audio_seconds": audio_seconds,
        "animation_version": "v2_explainer_animated_cards",
        "sora_clips_integrated": integrated_sora_clips,
    }
    (exports_dir / "render_summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
