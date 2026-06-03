#!/usr/bin/env python3
from __future__ import annotations

import argparse
import base64
import json
import math
import os
import re
import subprocess
import sys
import textwrap
import urllib.error
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

REPO_ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = REPO_ROOT.parent / "Configuration.txt"
DEFAULT_OUTPUT_DIR = REPO_ROOT / "frontend" / "public" / "academy" / "covers"
DEFAULT_CONTACT_SHEET = Path("/tmp/academy_covers_contact.png")
DEFAULT_MODEL = "gpt-image-2"
PREFERRED_SIZES = ("1792x1008", "1536x864", "1280x720", "1024x1024")
RESAMPLE_FILTER = getattr(getattr(Image, "Resampling", Image), "LANCZOS")

if str(REPO_ROOT / "backend") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "backend"))

from app.academy.seed import ACADEMY_SEED  # noqa: E402

LEVEL_STYLES = {
    "debutant": {
        "scene": "bright practical training room or small office, daylight, simple desks, notebooks, calculator, papers, and visible human guidance",
        "style": "friendly, calm, and concrete. The image should feel accessible for a beginner and use obvious learning objects instead of abstract symbolism.",
    },
    "intermediaire": {
        "scene": "focused analysis desk, annual reports, annotated spreadsheets, comparison boards, and a more serious work atmosphere",
        "style": "analytical and structured. The image should look like a real desk review session with documents, notes, and evidence-driven decision making.",
    },
    "expert": {
        "scene": "executive review room, multi-screen analysis, valuation models, risk dashboards, scenario tables, and a sober professional tone",
        "style": "technical and disciplined. The image should feel like a serious investment review, with clear process and no decorative staging.",
    },
}

LESSON_CUES = {
    "ecosysteme-brvm": "a mentor pointing at a wall map of the BRVM ecosystem with SGI, custodian, listed companies, brochures, notebooks, and a laptop on the table",
    "lire-une-cotation": "a learner studying a live quotation table on a monitor while comparing a printed price sheet, a pen, and a calculator",
    "objectif-horizon-budget": "an investment planning desk with a calendar, a budget notebook, an envelope of savings, and a timeline sketched on paper",
    "risque-et-volatilite": "a calm price chart on a monitor, a balance sheet page, and a person comparing risk notes instead of reacting emotionally to movement",
    "liquidite-et-volume": "an order book screen, thin volume bars, a trade ticket, and a trader watching the spread and execution depth",
    "ouvrir-un-compte-sgi": "a SGI reception desk with identity documents, an application form, and an adviser explaining the account opening process",
    "diversification-et-types-dordres": "a desk with several tickers on sticky notes, a limit order form, and portfolio allocation cards showing risk spread",
    "frais-et-cout-total": "a calculator, a brokerage fee sheet, a printed tariff page, and a person comparing total cost line by line",
    "passer-son-premier-ordre": "a laptop with an order entry screen, a limit price field, a hand hovering before confirmation, and a notepad beside it",
    "suivi-premier-portefeuille": "a simple portfolio notebook, a spreadsheet on a monitor, colored tabs, and one monitored line reviewed with care",
    "lire-un-bilan": "an annual report open on balance sheet pages, assets and liabilities highlighted, with a finger underlining key lines",
    "compte-resultat-cashflow": "two reports side by side, a cash flow statement, a highlighter, and a laptop chart used to compare profit with cash",
    "profil-investisseur-brvm": "an adviser and an investor filling a profile questionnaire, with a printed risk profile sheet and a calm office scene",
    "horizon-taille-position": "a timeline ruler, a position sizing grid, a notebook with scenario sizing, and a calculator on the desk",
    "lire-rapport-annuel": "an annual report with tabs, sticky notes, underlined executive summary pages, and a serious reading posture",
    "gouvernance-red-flags": "a boardroom discussion with red sticky notes, a governance checklist, and a serious review of warning signs",
    "ratios-essentiels-brvm": "a financial ratio dashboard, printed ratio cards, a spreadsheet with highlighted cells, and a calculator nearby",
    "dividende-brvm": "a dividend notice, a payout calendar, a calculator, and a person comparing yield with price and cash timing",
    "analyse-sectorielle-brvm": "sector comparison charts for banks, telecoms, and industry names, with two analysts reviewing the matrix",
    "rediger-une-these": "an investment thesis memo, a structured outline, sticky notes, a pen, and a laptop used to draft the decision",
    "valorisation-simple": "a valuation worksheet, a P/E and P/B comparison table, a fair value band, and a hand marking a range",
    "liquidite-et-execution": "an order book and trade execution ladder, with an analyst deciding how to split the order across sessions",
    "dcf-pragmatique": "a model spreadsheet on multiple monitors, an assumptions sheet, and a scenario table with valuation bridges",
    "comparables-et-moat": "a company comparison board with moat drivers, peer multiples, and notes on competitive advantage",
    "normalisation-comptable": "an analyst adjusting accounting line items on paper and in a spreadsheet, with before and after columns",
    "sensibilites-dcf": "a large sensitivity table on a screen, a heatmap, and a finger tracing downside and upside ranges",
    "comparables-sectoriels": "side by side sector comparison charts, peer multiples, printer pages, and marker pens across the desk",
    "capital-allocation-moat": "an executive meeting around capital allocation, with reinvestment, dividend, and moat decision boards",
    "banques-et-valeur-comptable": "a banking valuation desk with book value tables, branch network charts, and loan book analysis",
    "macro-uemoa-et-risque": "a macro dashboard with a UEMOA map, rates, inflation, FX, and market risk indicators on screens",
    "discipline-de-suivi": "a weekly portfolio review board, a checklist, a calendar, and a disciplined review routine",
    "position-sizing-et-liquidite": "a portfolio sizing grid, order size versus volume, a spread table, and a measured execution plan",
    "suivi-et-invalidation": "a thesis tracker with green, amber, and red status notes, an invalidation checklist, and a cork board",
    "gestion-des-biais": "a behavioral bias note board, a decision journal, post-mortem sheets, and a reflective office setting",
    "corporate-actions-et-dilution": "a corporate actions calendar, a rights issue and dilution table, and shareholder notices laid out on the desk",
    "portefeuille-par-profil": "four portfolio cards for different investor styles, an allocation wheel, and a client profile sheet",
    "stress-tests-macro-uemoa": "a stress scenario control room with a macro shock table, portfolio impact charts, and a contingency plan",
}

LEVEL_CUES = {
    "debutant": "a beginner-friendly training scene with a mentor guiding a small group through BRVM basics, notebooks, a calculator, printed checklists, and a wall map of the market",
    "intermediaire": "an analytical workspace with annual reports, comparison sheets, highlighted ratios, and two or three analysts reviewing the evidence",
    "expert": "a serious portfolio review room with multi-screen dashboards, scenario tables, stress-testing materials, and a disciplined investment committee",
}

def parse_config(path: Path) -> dict[str, str]:
    settings: dict[str, str] = {}
    if not path.is_file():
        return settings

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        match = re.match(r"^([A-Za-z0-9_]+)\s*=\s*(.*)$", line)
        if not match:
            continue
        key, value = match.groups()
        cleaned = value.strip()
        if cleaned and cleaned[0] in {'"', "'"} and cleaned[-1:] == cleaned[0]:
            cleaned = cleaned[1:-1]
        settings[key] = cleaned
    return settings


def resolve_setting(env_name: str, config: dict[str, str], key: str, default: str | None = None) -> str | None:
    value = os.environ.get(env_name)
    if value:
        return value
    value = config.get(key)
    if value:
        return value
    return default


def iter_lesson_specs() -> list[dict[str, object]]:
    specs: list[dict[str, object]] = []
    lesson_index = 1
    for track in ACADEMY_SEED:
        for course in track.get("courses", []):
            for lesson in course.get("lessons", []):
                specs.append(
                    {
                        "index": lesson_index,
                        "track_slug": track["slug"],
                        "track_title": track["title"],
                        "course_slug": course["slug"],
                        "course_title": course["title"],
                        "lesson_slug": lesson["slug"],
                        "lesson_title": lesson["title"],
                        "lesson_summary": lesson["summary"],
                        "cue": LESSON_CUES.get(lesson["slug"], "a realistic West African finance learning scene with concrete desk objects and a strong editorial documentary feel"),
                    }
                )
                lesson_index += 1
    return specs

def iter_level_specs() -> list[dict[str, object]]:
    specs: list[dict[str, object]] = []
    for track in ACADEMY_SEED:
        course_titles = [str(course.get("title") or "") for course in track.get("courses", [])]
        lesson_count = sum(len(course.get("lessons", [])) for course in track.get("courses", []))
        specs.append(
            {
                "track_slug": track["slug"],
                "track_title": track["title"],
                "level_label": track.get("level", track["slug"]),
                "callout": track.get("callout"),
                "course_count": len(track.get("courses", [])),
                "lesson_count": lesson_count,
                "course_titles": course_titles,
            }
        )
    return specs

def build_prompt(spec: dict[str, object]) -> str:
    level = LEVEL_STYLES[str(spec["track_slug"])]
    return textwrap.dedent(
        f"""
        Use case: photorealistic-natural
        Asset type: BRVM Academy cover photo
        Primary request: Create a realistic editorial cover image for the lesson \"{spec['lesson_title']}\" in the BRVM Academy.
        Scene/backdrop: {level['scene']}
        Subject: {spec['cue']}
        Context: Level {spec['track_title']} | Course {spec['course_title']} | Lesson summary: {spec['lesson_summary']}
        Style: {level['style']}
        Composition: Wide horizontal 16:9 frame, authentic West African finance learning environment, natural daylight or controlled office lighting, clear real-world objects, and a calm documentary feel.
        Avoid: stock-photo smiles, generic handshakes, floating charts, decorative icons, abstract symbolism, collage layouts, fake UI overlays, visible watermarks, and any in-image text.
        """
    ).strip()

def build_level_prompt(spec: dict[str, object]) -> str:
    level = LEVEL_STYLES[str(spec["track_slug"])]
    course_titles = ", ".join(title for title in spec["course_titles"] if title)
    callout = str(spec.get("callout") or "")
    return textwrap.dedent(
        f"""
        Use case: photorealistic-natural
        Asset type: BRVM Academy level cover photo
        Primary request: Create a realistic editorial cover image for the BRVM Academy level "{spec['track_title']}".
        Scene/backdrop: {level['scene']}
        Subject: {LEVEL_CUES[str(spec['track_slug'])]}
        Context: Level {spec['track_title']} | {spec['level_label']} | {spec['course_count']} courses | {spec['lesson_count']} lessons | Courses in this level: {course_titles} | Callout: {callout}
        Style: {level['style']}
        Composition: Wide horizontal 16:9 frame, authentic West African finance learning environment, documentary realism, strong subject focus, clear depth, and enough negative space for the UI.
        Constraints: Make the scene read as the banner for the whole level, not a single lesson.
        Avoid: stock-photo smiles, generic handshakes, floating charts, decorative icons, collage layouts, fake UI overlays, visible watermarks, and any readable text or checklist text in the image.
        """
    ).strip()

def post_json(url: str, api_key: str, payload: dict[str, object]) -> dict[str, object]:
    cmd = [
        "curl",
        "-sS",
        "--fail-with-body",
        "-A",
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
        "-H",
        f"Authorization: Bearer {api_key}",
        "-H",
        "Content-Type: application/json",
        "-H",
        "Accept: application/json",
        "--data-binary",
        "@-",
        url,
    ]
    result = subprocess.run(
        cmd,
        input=json.dumps(payload),
        text=True,
        capture_output=True,
    )
    if result.returncode != 0:
        message = result.stdout.strip() or result.stderr.strip() or f"curl exited with code {result.returncode}"
        raise RuntimeError(message)
    return json.loads(result.stdout)


def download_image(url: str, output_path: Path) -> None:
    cmd = [
        "curl",
        "-sS",
        "--fail-with-body",
        "-A",
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
        "-o",
        str(output_path),
        url,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        message = result.stdout.strip() or result.stderr.strip() or f"curl exited with code {result.returncode}"
        raise RuntimeError(message)


def generate_cover(
    *,
    base_url: str,
    api_key: str,
    model: str,
    prompt: str,
    output_path: Path,
    sizes: tuple[str, ...] = PREFERRED_SIZES,
) -> str:
    last_error: Exception | None = None
    endpoint = f"{base_url.rstrip('/')}/images/generations"

    for size in sizes:
        payload = {
            "model": model,
            "prompt": prompt,
            "size": size,
            "background": "opaque",
            "n": 1,
        }
        try:
            response = post_json(endpoint, api_key, payload)
            data = response.get("data")
            if not isinstance(data, list) or not data:
                raise RuntimeError(f"Unexpected image response shape: {response!r}")
            item = data[0]
            if isinstance(item, dict) and item.get("url"):
                download_image(str(item["url"]), output_path)
            elif isinstance(item, dict) and item.get("b64_json"):
                output_path.write_bytes(base64.b64decode(str(item["b64_json"])))
            else:
                raise RuntimeError(f"Image response did not include a url or b64_json field: {response!r}")
            return size
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", "replace")
            last_error = RuntimeError(f"Image generation failed for {output_path.name} at size {size}: {exc.code} {body.strip()}")
        except Exception as exc:  # pragma: no cover - surfaced to the CLI
            last_error = RuntimeError(f"Image generation failed for {output_path.name} at size {size}: {exc}")

    if last_error is not None:
        raise last_error
    raise RuntimeError(f"Image generation failed for {output_path.name}")


def build_contact_sheet(items: list[dict[str, object]], output_path: Path, columns: int = 4) -> None:
    if not items:
        return

    thumb_width = 480
    thumb_height = 270
    caption_height = 46
    margin = 20
    rows = math.ceil(len(items) / columns)
    sheet_width = margin + columns * (thumb_width + margin)
    sheet_height = margin + rows * (thumb_height + caption_height + margin)
    sheet = Image.new("RGB", (sheet_width, sheet_height), "white")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default()

    for index, item in enumerate(items):
        row = index // columns
        col = index % columns
        x = margin + col * (thumb_width + margin)
        y = margin + row * (thumb_height + caption_height + margin)
        image = Image.open(Path(str(item["path"]))).convert("RGB")
        thumb = ImageOps.fit(image, (thumb_width, thumb_height), method=RESAMPLE_FILTER)
        sheet.paste(thumb, (x, y))
        draw.rectangle([x, y + thumb_height, x + thumb_width, y + thumb_height + caption_height], fill=(245, 245, 245))
        label = str(item["label"])
        draw.text((x + 10, y + thumb_height + 9), label, fill=(25, 25, 25), font=font)
        draw.text((x + 10, y + thumb_height + 24), str(item["title"]), fill=(70, 70, 70), font=font)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(output_path)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate academy cover images with gpt-image-2")
    parser.add_argument("--config-path", type=Path, default=CONFIG_PATH, help="Path to Configuration.txt")
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR, help="Directory for generated PNG covers")
    parser.add_argument("--contact-sheet", type=Path, default=DEFAULT_CONTACT_SHEET, help="Optional contact sheet output path")
    parser.add_argument("--model", default=None, help="Override the image model")
    parser.add_argument("--only", nargs="*", default=None, help="Generate only the listed lesson slugs")
    parser.add_argument("--levels", action="store_true", help="Generate the three level covers instead of lesson covers")
    parser.add_argument("--tracks", nargs="*", default=None, help="Generate only the listed track slugs when using --levels")
    parser.add_argument("--limit", type=int, default=None, help="Limit the number of generated covers")
    parser.add_argument("--dry-run", action="store_true", help="Print the prompt set without calling the API")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    config = parse_config(args.config_path)
    base_url = resolve_setting("OPENAI_BASE_URL", config, "base_url", "https://api.openai.com/v1")
    api_key = resolve_setting("OPENAI_API_KEY", config, "api_key")
    model = args.model or resolve_setting("ACADEMY_COVER_MODEL", config, "image_gen_model", DEFAULT_MODEL) or DEFAULT_MODEL

    if not base_url:
        raise SystemExit("Missing API base URL. Set OPENAI_BASE_URL or base_url in Configuration.txt.")
    if not api_key:
        raise SystemExit("Missing API key. Set OPENAI_API_KEY or api_key in Configuration.txt.")

    output_dir = args.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)

    if args.levels:
        selected = {slug.strip() for slug in args.tracks or [] if slug.strip()}
        specs = iter_level_specs()
    else:
        selected = {slug.strip() for slug in args.only or [] if slug.strip()}
        specs = iter_lesson_specs()

    generated: list[dict[str, object]] = []
    generated_count = 0

    for spec in specs:
        if args.levels:
            if selected and str(spec["track_slug"]) not in selected:
                continue
            filename = f"niveau-{spec['track_slug']}.png"
            prompt = build_level_prompt(spec)
            item_label = str(spec["track_title"])
            item_title = str(spec["track_title"])
        else:
            if selected and str(spec["lesson_slug"]) not in selected:
                continue
            index = int(spec["index"])
            filename = f"lecon-{index:02d}-{spec['lesson_slug']}.png"
            prompt = build_prompt(spec)
            item_label = f"{index:02d}"
            item_title = str(spec["lesson_title"])

        output_path = output_dir / filename

        if args.dry_run:
            print(filename)
            print(prompt)
            print()
            generated.append({"label": item_label, "title": item_title, "path": output_path, "filename": filename})
            continue

        size_used = generate_cover(
            base_url=base_url,
            api_key=api_key,
            model=model,
            prompt=prompt,
            output_path=output_path,
        )
        generated.append(
            {
                "label": item_label,
                "title": item_title,
                "path": output_path,
                "filename": filename,
                "size": size_used,
            }
        )
        generated_count += 1
        print(f"generated {filename} ({size_used})")
        if args.limit is not None and generated_count >= args.limit:
            break

    if not args.dry_run and generated:
        if args.contact_sheet:
            build_contact_sheet(generated, args.contact_sheet)
            print(f"contact sheet: {args.contact_sheet}")
        print(f"covers saved in {output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
