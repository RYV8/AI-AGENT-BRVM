#!/usr/bin/env python3
from __future__ import annotations

import argparse
import base64
import json
import os
import re
import shutil
import subprocess
import time
from pathlib import Path
from typing import Any

import imageio_ffmpeg
from PIL import Image, ImageEnhance, ImageFilter, ImageOps


REPO_ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = REPO_ROOT.parent / "Configuration.txt"
PILOT_DIR = REPO_ROOT / "docs" / "academie" / "production" / "debutant_D1_L01_ecosysteme_brvm"
USER_AGENT = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"

VOICE_DESCRIPTION = (
    "Voix francaise de formateur professionnel pour une formation financiere grand public en Afrique francophone. "
    "Ton clair, calme, humain, rassurant et pedagogique. Rythme pose, pauses naturelles apres les idees importantes. "
    "Articulation nette des sigles BRVM, SGI, DC/BR et UEMOA. Energie moyenne, pas publicitaire, pas dramatique."
)

IMAGE_PROMPTS = [
    {
        "filename": "01_hook_investisseur.png",
        "prompt": """Use case: scientific-educational
Asset type: 16:9 course video background, no text
Primary request: Create a polished educational finance scene for a BRVM beginner course.
Scene/backdrop: modern West African urban office, soft daylight, calm professional atmosphere, subtle abstract financial display in the background with no readable numbers or letters.
Subject: an adult African investor looking thoughtfully at a tablet or laptop, preparing to understand how a stock order works.
Composition: leave clean empty space in the center-left for title text added later, subject on the right third, balanced and uncluttered.
Style: premium online course visual, realistic but slightly editorial, warm neutral colors, restrained green and gold accents.
Constraints: no readable text, no logos, no stock tickers, no real company names, no watermark, no distorted hands, no exaggerated trading floor.""",
    },
    {
        "filename": "02_sgi_intermediaire.png",
        "prompt": """Use case: scientific-educational
Asset type: 16:9 course video background, no text
Primary request: Create a professional scene illustrating a financial intermediary receiving and transmitting a stock order.
Scene/backdrop: clean advisory desk in a West African financial services office, document folder, tablet, subtle interface shapes without readable text.
Subject: two professionals discussing an investment order in a calm, trustworthy setting.
Composition: leave empty space on the left for labels and arrows added in editing, desk and people on the right.
Style: realistic premium training visual, clear lighting, sober colors with green accent.
Constraints: no readable text, no logos, no bank names, no paper with legible content, no dramatic trading gestures, no watermark.""",
    },
    {
        "filename": "03_marche_organise.png",
        "prompt": """Use case: scientific-educational
Asset type: 16:9 course video background, no text
Primary request: Create an abstract organized stock market visual for an educational BRVM course.
Scene/backdrop: clean modern financial market environment, abstract order flow, subtle boards and panels, no real exchange branding.
Subject: visual metaphor for buyers and sellers meeting through an organized market.
Composition: central perspective with clean negative space for a rendered diagram overlay.
Style: premium, sober, institutional, African market context through subtle warm light and refined colors.
Constraints: no readable text, no numbers, no logos, no real company names, no chaotic trading floor, no watermark.""",
    },
    {
        "filename": "04_reglement_livraison.png",
        "prompt": """Use case: scientific-educational
Asset type: 16:9 course video background, no text
Primary request: Create a clean visual metaphor for post-trade settlement and custody of securities.
Scene/backdrop: secure digital records environment, abstract documents, verified transaction flow, subtle vault-like design without being cartoonish.
Subject: final validation and safekeeping of a financial security after a stock trade.
Composition: central calm composition, generous space for overlay labels.
Style: premium fintech education, sober, trustworthy, dark gray with gold and blue accents.
Constraints: no readable text, no locks as cartoon icons, no logos, no numbers, no watermark.""",
    },
    {
        "filename": "05_thumbnail_background.png",
        "prompt": """Use case: scientific-educational
Asset type: YouTube and course platform thumbnail, 16:9, no text
Primary request: Create a premium thumbnail background for a beginner BRVM course lesson about the path of a stock order.
Scene/backdrop: clean educational finance composition with four abstract connected blocks flowing left to right, modern West African finance mood.
Subject: confident beginner investor and a simple visual path suggesting an order moving through a market system.
Composition: leave strong empty space on the left and center for large title text added later, main subject on the right, clear depth.
Style: polished, market-ready, realistic editorial with subtle infographic feel, green, gold, blue and neutral tones.
Constraints: no readable text, no logos, no tickers, no company names, no watermark.""",
    },
]

VIDEO_PROMPTS = [
    {
        "filename": "01_intro_circuit.mp4",
        "seconds": 8,
        "prompt": "Create an 8-second cinematic but sober educational finance clip in 16:9. Scene: a beginner investor in a modern West African office looks at a tablet, then abstract light lines move from the tablet toward a clean market interface. Keep the person visible enough to identify the investor role. Mood: calm, professional, premium online course. Camera: slow push-in, stable, no handheld shake. Important: no readable text, no logos, no numbers, no company names, no subtitles. Leave space for title overlays added later.",
    },
    {
        "filename": "02_transmission_sgi.mp4",
        "seconds": 8,
        "prompt": "Create an 8-second educational finance clip in 16:9. Scene: a financial intermediary receives a digital order on a tablet in a sober advisory office, and a subtle animated line moves forward, representing transmission to an organized market. Mood: professional, clear, trustworthy, not dramatic. Camera: smooth lateral movement from desk to abstract interface. Important: no readable text, no logos, no numbers, no brand names, no subtitles. Interface details must be abstract.",
    },
    {
        "filename": "03_marche_organise.mp4",
        "seconds": 8,
        "prompt": "Create an 8-second abstract educational stock market clip in 16:9. Scene: an institutional market building or abstract exchange hall, with buyer and seller flows represented by clean moving lines converging into a structured market grid, then leaving as matched transactions. Mood: sober, institutional, premium training. Camera: slow orbital movement around the abstract grid. Important: no readable text, no numbers, no logos, no real exchange names, no subtitles. Keep the visual simple enough for diagram overlays.",
    },
    {
        "filename": "04_finalisation_post_marche.mp4",
        "seconds": 8,
        "prompt": "Create an 8-second premium fintech education clip in 16:9. Scene: an abstract transaction line reaches a secure digital register for settlement and custody, then a clean verification pulse confirms finalization. Mood: calm, secure, professional. Camera: slow forward movement, minimal animation. Important: no readable text, no numbers, no logos, no company names, no subtitles. Avoid cartoon locks and exaggerated cybersecurity visuals.",
    },
    {
        "filename": "05_conclusion_schema.mp4",
        "seconds": 8,
        "prompt": "Create an 8-second clean abstract closing clip for an online finance course in 16:9. Scene: four empty connected blocks appear as a calm pathway, with light flowing from left to right, on a refined neutral background. Mood: clear, memorable, premium education. Camera: static or very slow push-in. Important: no readable text inside the blocks, no logos, no numbers, no subtitles. The actual labels will be added later in editing.",
    },
]

FALLBACK_IMAGE_SOURCES = {
    "01_hook_investisseur.png": REPO_ROOT / "frontend" / "public" / "academy" / "covers" / "lecon-01-ecosysteme-brvm.png",
    "02_sgi_intermediaire.png": REPO_ROOT / "frontend" / "public" / "academy" / "covers" / "niveau-debutant.png",
    "03_marche_organise.png": REPO_ROOT / "frontend" / "public" / "academy" / "covers" / "lecon-02-lire-une-cotation.png",
    "04_reglement_livraison.png": REPO_ROOT / "frontend" / "public" / "academy" / "covers" / "lecon-06-ouvrir-un-compte-sgi.png",
    "05_thumbnail_background.png": REPO_ROOT / "frontend" / "public" / "academy" / "covers" / "lecon-01-ecosysteme-brvm.png",
}


def parse_config(path: Path) -> dict[str, str]:
    text = path.read_text(encoding="utf-8", errors="ignore") if path.exists() else ""
    config: dict[str, str] = {}
    for key in ("base_url", "api_key"):
        match = re.search(rf'{key}\s*=\s*"([^"]+)"', text)
        if match:
            config[key] = match.group(1).strip()
    if os.environ.get("AFRI_API_KEY"):
        config["api_key"] = os.environ["AFRI_API_KEY"]
    return config


def curl_json(method: str, url: str, api_key: str, payload: dict[str, Any] | None = None, timeout: int = 300) -> dict[str, Any]:
    cmd = [
        "curl",
        "-sS",
        "-L",
        "-A",
        USER_AGENT,
        "-X",
        method,
        "-H",
        f"Authorization: Bearer {api_key}",
        "-H",
        "Accept: application/json",
    ]
    if payload is not None:
        cmd.extend(["-H", "Content-Type: application/json", "--data-binary", "@-"])
    cmd.extend(["-w", "\n%{http_code}", url])
    result = subprocess.run(
        cmd,
        input=json.dumps(payload) if payload is not None else None,
        text=True,
        capture_output=True,
        timeout=timeout,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or result.stdout.strip() or f"curl failed: {url}")
    if "\n" not in result.stdout:
        raise RuntimeError(f"Unexpected response from {url}: {result.stdout[:300]}")
    body, status = result.stdout.rsplit("\n", 1)
    if not status.startswith(("2", "3")):
        raise RuntimeError(f"HTTP {status} on {url}: {body[:1000]}")
    return json.loads(body)


def curl_download(url: str, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["curl", "-sS", "-L", "-A", USER_AGENT, "--fail-with-body", "-o", str(output_path), url]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or result.stdout.strip() or f"download failed: {url}")


def run(cmd: list[str]) -> None:
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or result.stdout.strip() or "command failed")


def extract_voice_text(script_path: Path) -> str:
    content = script_path.read_text(encoding="utf-8")
    markers = ["## Texte final à envoyer à ElevenLabs", "## Texte final a envoyer a ElevenLabs"]
    marker = next((candidate for candidate in markers if candidate in content), None)
    if marker is None:
        raise RuntimeError(f"Audio marker not found in {script_path}")
    text = content.split(marker, 1)[1].strip()
    lines = []
    for line in text.splitlines():
        if line.startswith("#"):
            continue
        lines.append(line)
    return "\n".join(lines).strip()


def split_text_for_voice(text: str, max_chars: int = 350) -> list[str]:
    raw_paragraphs = [paragraph.strip() for paragraph in text.split("\n\n") if paragraph.strip()]
    paragraphs: list[str] = []
    for paragraph in raw_paragraphs:
        if len(paragraph) <= max_chars:
            paragraphs.append(paragraph)
            continue
        sentences = re.split(r"(?<=[.!?])\s+", paragraph)
        current_sentence = ""
        for sentence in sentences:
            candidate = f"{current_sentence} {sentence}".strip()
            if len(candidate) <= max_chars or not current_sentence:
                current_sentence = candidate
            else:
                paragraphs.append(current_sentence)
                current_sentence = sentence
        if current_sentence:
            paragraphs.append(current_sentence)

    chunks: list[str] = []
    current = ""
    for paragraph in paragraphs:
        candidate = f"{current}\n\n{paragraph}".strip()
        if len(candidate) <= max_chars or not current:
            current = candidate
            continue
        chunks.append(current)
        current = paragraph
    if current:
        chunks.append(current)
    return chunks


def generate_voice_chunk(base_url: str, api_key: str, text: str, chunk_path: Path) -> dict[str, Any]:
    try:
        response = curl_json(
            "POST",
            f"{base_url}/audio/afri-voice/design",
            api_key,
            {"text": text, "description": VOICE_DESCRIPTION, "speed": 0.98},
            timeout=600,
        )
    except Exception as design_error:
        print(f"voice design chunk failed, trying afri-voice-tts: {design_error}")
        response = curl_json(
            "POST",
            f"{base_url}/audio/afri-voice/tts",
            api_key,
            {"text": text, "speed": 0.98},
            timeout=600,
        )
    if not response.get("url"):
        raise RuntimeError(f"Audio chunk response missing url: {response}")
    curl_download(str(response["url"]), chunk_path)
    return response


def concat_audio(chunks: list[Path], output_path: Path) -> None:
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    list_path = output_path.with_suffix(".concat.txt")
    lines = []
    for chunk in chunks:
        safe_path = str(chunk.resolve()).replace("'", "'\\''")
        lines.append(f"file '{safe_path}'")
    list_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    run([
        ffmpeg,
        "-y",
        "-f",
        "concat",
        "-safe",
        "0",
        "-i",
        str(list_path),
        "-c:a",
        "libmp3lame",
        "-b:a",
        "160k",
        str(output_path),
    ])



def prepare_tts_text(text: str) -> str:
    """Normalize the text that is sent to a TTS engine, without changing subtitles."""
    replacements = [
        (r"\bDC\s*/\s*BR\b", "D C B R"),
        (r"\bBRVM\b", "B R V M"),
        (r"\bSGI\b", "S G I"),
        (r"\bUEMOA\b", "U E M O A"),
    ]
    normalized = text
    for pattern, value in replacements:
        normalized = re.sub(pattern, value, normalized)

    # Frequent accent fixes that directly affect French TTS pronunciation.
    normalized = re.sub(r"\bmarche\b", "marché", normalized, flags=re.IGNORECASE)
    normalized = re.sub(r"\bpost-marche\b", "post-marché", normalized, flags=re.IGNORECASE)
    normalized = re.sub(r"chemin structure\b", "chemin structuré", normalized, flags=re.IGNORECASE)
    normalized = re.sub(r"cadre structure\b", "cadre structuré", normalized, flags=re.IGNORECASE)
    return normalized


def generate_edge_tts_audio(text: str, pilot_dir: Path) -> Path:
    audio_dir = pilot_dir / "audio"
    subtitles_dir = pilot_dir / "subtitles"
    audio_dir.mkdir(parents=True, exist_ok=True)
    subtitles_dir.mkdir(parents=True, exist_ok=True)
    output_path = audio_dir / "voiceover_master.mp3"
    input_path = audio_dir / "voiceover_edge_input.txt"
    input_path.write_text(text, encoding="utf-8")
    # Keep a provider-agnostic copy so the exact spoken text can be audited.
    (audio_dir / "voiceover_tts_input.txt").write_text(text, encoding="utf-8")

    edge_tts = shutil.which("edge-tts")
    local_edge_tts = REPO_ROOT / ".venv" / "bin" / "edge-tts"
    if not edge_tts and local_edge_tts.exists():
        edge_tts = str(local_edge_tts)
    if not edge_tts:
        raise RuntimeError("edge-tts is not available for local fallback audio generation")

    run([
        edge_tts,
        "--voice",
        "fr-FR-HenriNeural",
        "--rate=-2%",
        "--file",
        str(input_path),
        "--write-media",
        str(output_path),
        "--write-subtitles",
        str(subtitles_dir / "fr_edge.vtt"),
    ])
    print(f"generated edge-tts fallback audio: {output_path}")
    return output_path


def generate_audio(base_url: str, api_key: str, pilot_dir: Path, skip_existing: bool) -> Path:
    output_path = pilot_dir / "audio" / "voiceover_master.mp3"
    if skip_existing and output_path.exists():
        print(f"audio exists: {output_path}")
        return output_path
    raw_text = extract_voice_text(pilot_dir / "01_script_audio_elevenlabs.md")
    text = prepare_tts_text(raw_text)
    (pilot_dir / "audio").mkdir(parents=True, exist_ok=True)
    (pilot_dir / "audio" / "voiceover_tts_input.txt").write_text(text, encoding="utf-8")
    payload = {"text": text, "description": VOICE_DESCRIPTION, "speed": 0.98}
    try:
        response = curl_json("POST", f"{base_url}/audio/afri-voice/design", api_key, payload, timeout=600)
        if not response.get("url"):
            raise RuntimeError(f"Audio response missing url: {response}")
        curl_download(str(response["url"]), output_path)
        (pilot_dir / "audio" / "voiceover_response.json").write_text(json.dumps(response, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"generated audio: {output_path}")
        return output_path
    except Exception as exc:
        print(f"full audio generation failed, switching to segmented voiceover: {exc}")

    chunks_dir = pilot_dir / "audio" / "chunks"
    chunks_dir.mkdir(parents=True, exist_ok=True)
    chunk_paths: list[Path] = []
    responses: list[dict[str, Any]] = []
    try:
        for index, chunk in enumerate(split_text_for_voice(text), start=1):
            chunk_path = chunks_dir / f"voiceover_part_{index:02d}.mp3"
            if skip_existing and chunk_path.exists():
                chunk_paths.append(chunk_path)
                print(f"audio chunk exists: {chunk_path}")
                continue
            response = generate_voice_chunk(base_url, api_key, chunk, chunk_path)
            responses.append(response)
            chunk_paths.append(chunk_path)
            print(f"generated audio chunk: {chunk_path}")
            time.sleep(0.3)
        concat_audio(chunk_paths, output_path)
        (pilot_dir / "audio" / "voiceover_chunks_response.json").write_text(json.dumps(responses, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"generated segmented audio: {output_path}")
        return output_path
    except Exception as segmented_exc:
        print(f"segmented provider audio failed, switching to edge-tts fallback: {segmented_exc}")
        return generate_edge_tts_audio(text, pilot_dir)

def generate_local_image_asset(item: dict[str, Any], output_path: Path) -> None:
    source_path = FALLBACK_IMAGE_SOURCES.get(item["filename"])
    if not source_path or not source_path.exists():
        raise RuntimeError(f"No local fallback image available for {item['filename']}")
    image = Image.open(source_path).convert("RGB")
    image = ImageOps.fit(image, (1792, 1008), method=Image.Resampling.LANCZOS)
    image = ImageEnhance.Color(image).enhance(0.82)
    image = ImageEnhance.Contrast(image).enhance(0.94)
    image = image.filter(ImageFilter.GaussianBlur(radius=0.2))
    output_path.parent.mkdir(parents=True, exist_ok=True)
    image.save(output_path, quality=94)
    print(f"generated local fallback image: {output_path}")


def generate_image(base_url: str, api_key: str, item: dict[str, Any], output_path: Path, model: str) -> None:
    endpoint = f"{base_url}/images/generations"
    sizes = ["1792x1008", "1536x864", "1280x720", "1024x1024"]
    last_error: Exception | None = None
    for size in sizes:
        try:
            response = curl_json("POST", endpoint, api_key, {"model": model, "prompt": item["prompt"], "size": size, "background": "opaque", "n": 1}, timeout=600)
            data = response.get("data")
            if not isinstance(data, list) or not data:
                raise RuntimeError(f"Unexpected image response: {response}")
            first = data[0]
            if first.get("url"):
                curl_download(str(first["url"]), output_path)
            elif first.get("b64_json"):
                output_path.parent.mkdir(parents=True, exist_ok=True)
                output_path.write_bytes(base64.b64decode(str(first["b64_json"])))
            else:
                raise RuntimeError(f"No image url or b64_json: {response}")
            print(f"generated image: {output_path} ({size})")
            return
        except Exception as exc:
            last_error = exc
            print(f"image retry for {output_path.name} at {size}: {exc}")
    print(f"image API unavailable for {output_path.name}; using local fallback: {last_error}")
    generate_local_image_asset(item, output_path)


def generate_images(base_url: str, api_key: str, pilot_dir: Path, model: str, skip_existing: bool) -> None:
    images_dir = pilot_dir / "images"
    images_dir.mkdir(parents=True, exist_ok=True)
    for item in IMAGE_PROMPTS:
        output_path = images_dir / item["filename"]
        if skip_existing and output_path.exists():
            print(f"image exists: {output_path}")
            continue
        generate_image(base_url, api_key, item, output_path, model)


def queue_url(base_url: str, job: dict[str, Any]) -> str:
    poll_url = job.get("poll_url")
    if poll_url:
        if str(poll_url).startswith(("http://", "https://")):
            return str(poll_url)
        if str(poll_url).startswith("/"):
            return f"{base_url}{poll_url}"
        return f"{base_url}/{poll_url}"
    return f"{base_url}/videos/{job['id']}"


def extract_video_id(payload: dict[str, Any], fallback: str | None = None) -> str | None:
    candidates = [payload.get("video_id")]
    for container_key in ("result", "data"):
        container = payload.get(container_key)
        if isinstance(container, dict):
            candidates.extend([container.get("video_id"), container.get("id")])
    if str(payload.get("id", "")).startswith("video_"):
        candidates.append(payload.get("id"))
    if fallback:
        candidates.append(fallback)
    for candidate in candidates:
        if isinstance(candidate, str) and candidate.startswith("video_"):
            return candidate
    return None


def generate_videos(base_url: str, api_key: str, pilot_dir: Path, skip_existing: bool, timeout_minutes: int, poll_interval: int) -> None:
    clips_dir = pilot_dir / "video_clips"
    manifest_path = clips_dir / "video_jobs.json"
    clips_dir.mkdir(parents=True, exist_ok=True)
    jobs: dict[str, Any] = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {}

    for item in VIDEO_PROMPTS:
        output_path = clips_dir / item["filename"]
        slug = output_path.stem
        if skip_existing and output_path.exists():
            print(f"clip exists: {output_path}")
            continue
        job = jobs.get(slug)
        if not job or not job.get("id"):
            response = curl_json("POST", f"{base_url}/videos/generations", api_key, {"model": "sora-2", "prompt": item["prompt"], "seconds": item["seconds"], "size": "1280x720"}, timeout=300)
            job = {
                "id": response.get("id"),
                "video_id": response.get("video_id"),
                "poll_url": response.get("poll_url"),
                "status": response.get("status", "queued"),
                "prompt": item["prompt"],
                "seconds": item["seconds"],
                "output": str(output_path),
                "raw_result": response,
            }
            jobs[slug] = job
            manifest_path.write_text(json.dumps(jobs, indent=2, ensure_ascii=False), encoding="utf-8")
            print(f"submitted clip: {slug} ({job['id']})")

        deadline = time.time() + timeout_minutes * 60
        while not output_path.exists():
            video_id = job.get("video_id") or (job.get("id") if str(job.get("id", "")).startswith("video_") else None)
            if video_id:
                state = curl_json("GET", f"{base_url}/videos/{video_id}", api_key, timeout=120)
                job["video_state"] = state
                job["status"] = state.get("status", job.get("status"))
                if job["status"] == "completed":
                    content = curl_json("GET", f"{base_url}/videos/{video_id}/content", api_key, timeout=120)
                    job["content_url"] = content.get("url")
                    if not job.get("content_url"):
                        raise RuntimeError(f"Video content response missing url for {slug}: {content}")
                    curl_download(str(job["content_url"]), output_path)
                    print(f"downloaded clip: {output_path}")
                    break
                if job["status"] == "failed":
                    raise RuntimeError(f"Video failed for {slug}: {state}")
            else:
                state = curl_json("GET", queue_url(base_url, job), api_key, timeout=120)
                job["queue_state"] = state
                job["status"] = state.get("status", job.get("status"))
                resolved = extract_video_id(state, fallback=job.get("video_id"))
                if resolved:
                    job["video_id"] = resolved
                    print(f"queue resolved for {slug}: {resolved}")
                if job["status"] in {"failed", "cancelled"}:
                    raise RuntimeError(f"Queue failed for {slug}: {state}")
            manifest_path.write_text(json.dumps(jobs, indent=2, ensure_ascii=False), encoding="utf-8")
            if output_path.exists():
                break
            if time.time() > deadline:
                raise TimeoutError(f"Timed out waiting for video clip {slug}")
            print(f"waiting clip {slug}: {job.get('status')}")
            time.sleep(poll_interval)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate assets for the BRVM academy pilot video.")
    parser.add_argument("--config", type=Path, default=CONFIG_PATH)
    parser.add_argument("--pilot-dir", type=Path, default=PILOT_DIR)
    parser.add_argument("--image-model", default="gpt-image-2")
    parser.add_argument("--skip-existing", action="store_true", default=True)
    parser.add_argument("--force", action="store_true", help="Regenerate existing files.")
    parser.add_argument("--no-audio", action="store_true")
    parser.add_argument("--no-images", action="store_true")
    parser.add_argument("--no-video", action="store_true")
    parser.add_argument("--video-timeout-minutes", type=int, default=45)
    parser.add_argument("--poll-interval", type=int, default=15)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    config = parse_config(args.config)
    base_url = config.get("base_url", "https://build.lewisnote.com/v1").rstrip("/")
    api_key = config.get("api_key")
    if not api_key:
        raise SystemExit("Missing API key. Set AFRI_API_KEY or api_key in Configuration.txt.")
    skip_existing = args.skip_existing and not args.force
    args.pilot_dir.mkdir(parents=True, exist_ok=True)
    if not args.no_audio:
        generate_audio(base_url, api_key, args.pilot_dir, skip_existing)
    if not args.no_images:
        generate_images(base_url, api_key, args.pilot_dir, args.image_model, skip_existing)
    if not args.no_video:
        generate_videos(base_url, api_key, args.pilot_dir, skip_existing, args.video_timeout_minutes, args.poll_interval)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
