#!/usr/bin/env python3
import argparse
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

STYLE_PREFIX = (
    "Live-action realistic African drama film, West African setting. Human characters only. "
    "No animation, no CGI, no cartoon look, no fantasy, no text overlay, no subtitles, no watermark. "
    "Realistic skin, realistic eyes, realistic hands, realistic anatomy, natural lighting, emotional restraint, cinematic but natural camera. "
    "Keep character continuity across clips: Samuel is a lean young Black West African male with short natural hair, calm face, gentle smile, simple neat clothes. "
    "Melissa is a young Black West African female with expressive eyes, neat braids, modest elegant student clothes. "
)

SCENES = [
    {
        "episode": 1,
        "scene": 1,
        "slug": "e01_s01_cour_ecole",
        "seconds": 8,
        "prompt": STYLE_PREFIX + (
            "Teenage Samuel, younger version of the same character, sits at a wooden table under a tree in a dusty school courtyard, "
            "helping two classmates with math exercises. Beige school uniforms, open notebooks, gentle smiles, calm confidence, warm midday light, medium wide shot."
        ),
    },
    {
        "episode": 1,
        "scene": 2,
        "slug": "e01_s02_resultats_bac",
        "seconds": 8,
        "prompt": STYLE_PREFIX + (
            "Outside a secondary school exam center, Samuel reads results pinned to a wall while other students celebrate around him. "
            "He passed but feels disappointed, becoming still as the crowd moves behind him. Natural daylight, slow push in, realistic human emotion."
        ),
    },
    {
        "episode": 1,
        "scene": 3,
        "slug": "e01_s03_maison_mere",
        "seconds": 8,
        "prompt": STYLE_PREFIX + (
            "Warm evening interior in a modest West African home. Samuel's mother smiles with pride while Samuel holds his exam paper and smiles politely, "
            "but his eyes stay thoughtful and regretful. Amber practical light, intimate medium shot, realistic family emotion."
        ),
    },
    {
        "episode": 1,
        "scene": 4,
        "slug": "e01_s04_premiere_rencontre_campus",
        "seconds": 8,
        "prompt": STYLE_PREFIX + (
            "Bright university campus afternoon. Melissa stops Samuel to ask for directions. He answers kindly, then they walk side by side with notebooks in hand and share a first sincere smile. "
            "Passing students, handheld but stable camera, quiet realistic charm."
        ),
    },
    {
        "episode": 2,
        "scene": 1,
        "slug": "e02_s01_amitie_campus",
        "seconds": 8,
        "prompt": STYLE_PREFIX + (
            "Samuel and Melissa walk together across a university campus carrying math notebooks, then pause to compare notes and laugh softly. "
            "Their friendship feels easy and innocent, with one longer look from Samuel. Late afternoon natural light, cinematic realism."
        ),
    },
    {
        "episode": 2,
        "scene": 2,
        "slug": "e02_s02_confidence_arnaud",
        "seconds": 8,
        "prompt": STYLE_PREFIX + (
            "Quiet study corner in the evening. Melissa confides something difficult while Samuel listens closely and hides disappointment behind a small supportive smile. "
            "Low ambient light, still two shot, subtle facial emotion, realistic live action."
        ),
    },
    {
        "episode": 2,
        "scene": 3,
        "slug": "e02_s03_revisions_rattrapage",
        "seconds": 8,
        "prompt": STYLE_PREFIX + (
            "Intense exam preparation in a classroom. Papers, formulas and pens cover the desk. Samuel patiently explains math to Melissa, pointing to her notebook while she slowly understands. "
            "Focused atmosphere, daylight through windows, subtle camera slide, realistic human drama."
        ),
    },
    {
        "episode": 2,
        "scene": 4,
        "slug": "e02_s04_tete_sur_epaule",
        "seconds": 8,
        "prompt": STYLE_PREFIX + (
            "Campus bench at golden hour after exam results. Samuel and Melissa sit side by side, exhausted and relieved. Melissa gently rests her head on Samuel's shoulder for a brief moment. "
            "He stays still, touched and unsure. Soft orange light, shallow depth of field, quiet realism."
        ),
    },
    {
        "episode": 3,
        "scene": 1,
        "slug": "e03_s01_premier_baiser",
        "seconds": 12,
        "prompt": STYLE_PREFIX + (
            "Empty study room at the end of afternoon. Samuel plays a simple game on Melissa's phone while they sit very close, shoulders touching. "
            "Melissa smiles, kisses his cheek unexpectedly, he freezes, they look at each other, then share a tender first kiss on the lips. "
            "Adult romantic scene, respectful and natural, no explicit sexuality, slow push in."
        ),
    },
    {
        "episode": 3,
        "scene": 2,
        "slug": "e03_s02_aveu_message_nuit",
        "seconds": 8,
        "prompt": STYLE_PREFIX + (
            "Small student bedroom at night. Samuel sits on the edge of his bed, lit by the cool glow of his phone, hesitating before sending an honest love confession in a chat app. "
            "Nervous hands, hopeful face, intimate close up, realistic live action."
        ),
    },
    {
        "episode": 3,
        "scene": 3,
        "slug": "e03_s03_debut_couple",
        "seconds": 8,
        "prompt": STYLE_PREFIX + (
            "Young couple in early love walking through campus streets at sunset with books in hand. They stop beneath a tree, smile closely and continue walking side by side with discreet intimacy. "
            "Warm gentle colors, natural pace, realistic human romance."
        ),
    },
    {
        "episode": 3,
        "scene": 4,
        "slug": "e03_s04_stage_mairie",
        "seconds": 8,
        "prompt": STYLE_PREFIX + (
            "Outside a modest town hall building in West Africa at evening, Melissa leaves work tired, checks her phone and smiles softly at a tender message from Samuel. "
            "Street lamps begin to glow, restrained emotion, realistic office clothes and human movement."
        ),
    },
    {
        "episode": 4,
        "scene": 1,
        "slug": "e04_s01_rentree_froide",
        "seconds": 8,
        "prompt": STYLE_PREFIX + (
            "Back to school on a university campus. Samuel approaches Melissa with genuine joy, but she greets him politely, avoids eye contact and walks away too quickly. "
            "He remains behind, confused and hurt. Cooler daylight, medium long shot, realistic awkwardness."
        ),
    },
    {
        "episode": 4,
        "scene": 2,
        "slug": "e04_s02_question_sans_reponse",
        "seconds": 12,
        "prompt": STYLE_PREFIX + (
            "Empty university corridor at dusk. Samuel asks what he did wrong. Melissa says he did nothing but cannot hold his gaze. "
            "He looks hurt and searching while she stays evasive and emotionally closed. Slow static two shot on a bench, realistic human tension."
        ),
    },
    {
        "episode": 4,
        "scene": 3,
        "slug": "e04_s03_relation_irreguliere",
        "seconds": 8,
        "prompt": STYLE_PREFIX + (
            "On a quiet campus bench, Melissa briefly returns to tenderness, taking Samuel's hand and leaning closer, but her energy is uncertain and unstable. "
            "Samuel looks hopeful yet fragile, sensing something is wrong. Overcast afternoon, intimate close framing, realistic behavior."
        ),
    },
    {
        "episode": 4,
        "scene": 4,
        "slug": "e04_s04_dernier_baiser_campus",
        "seconds": 8,
        "prompt": STYLE_PREFIX + (
            "Last day of the academic year at twilight. Alone near campus, Samuel and Melissa share a brief kiss and embrace filled with doubt rather than joy. "
            "Blue orange dusk light, gentle handheld camera, realistic emotional tension."
        ),
    },
    {
        "episode": 5,
        "scene": 1,
        "slug": "e05_s01_rupture_message",
        "seconds": 8,
        "prompt": STYLE_PREFIX + (
            "Night breakup by phone. In his bedroom, Samuel reads a message ending the relationship. He sits still on his bed, phone in hand, face controlled but breaking inside. "
            "Cool low light, close up, silent pain, realistic live action."
        ),
    },
    {
        "episode": 5,
        "scene": 2,
        "slug": "e05_s02_statut_whatsapp_choc",
        "seconds": 8,
        "prompt": STYLE_PREFIX + (
            "Late at night, Samuel scrolls a phone status feed and sees affectionate photos of Melissa with another man. "
            "His breathing changes and he stares in shock, lit only by the phone screen. Dark room, realistic human reaction, no legible on screen text needed."
        ),
    },
    {
        "episode": 5,
        "scene": 3,
        "slug": "e05_s03_aveu_trahison",
        "seconds": 12,
        "prompt": STYLE_PREFIX + (
            "Same bedroom later that night. Samuel reads a final confession of betrayal on his phone, then lowers the device slowly and stares into empty space, devastated but dignified. "
            "Long still frame, no forced tears, raw realistic human pain."
        ),
    },
    {
        "episode": 6,
        "scene": 1,
        "slug": "e06_s01_messages_apres_rupture",
        "seconds": 8,
        "prompt": STYLE_PREFIX + (
            "Several days later, Samuel sits alone in his room rereading old chat messages on his phone. He scrolls, pauses, locks the screen, then unlocks it again, unable to let go. "
            "Quiet repetitive grief, natural night lighting, realistic live action."
        ),
    },
    {
        "episode": 6,
        "scene": 2,
        "slug": "e06_s02_retour_lieux_vides",
        "seconds": 12,
        "prompt": STYLE_PREFIX + (
            "At sunset, Samuel revisits an empty university bench and a silent study building where their story happened. He walks slowly, sits alone and looks around at the absence. "
            "Lonely golden hour realism, wide cinematic frame, human actors only."
        ),
    },
    {
        "episode": 6,
        "scene": 3,
        "slug": "e06_s03_lecons_de_vie",
        "seconds": 8,
        "prompt": STYLE_PREFIX + (
            "Night interior. Samuel opens a math notebook and writes two life lessons by hand with calm determination. He places the phone face down beside the notebook and breathes deeply. "
            "Soft lamp light, close up on pen and hands, realistic healing mood."
        ),
    },
    {
        "episode": 6,
        "scene": 4,
        "slug": "e06_s04_marche_aube",
        "seconds": 8,
        "prompt": STYLE_PREFIX + (
            "Dawn on a quiet West African street. Samuel walks alone but upright, wounded yet calmer, as the first light rises behind him. "
            "Slow tracking shot, natural atmosphere, realistic human ending, no melodrama."
        ),
    },
]

EPISODE_TITLES = {
    1: "La mention passable",
    2: "L'ami ideal",
    3: "Le premier baiser",
    4: "Le froid",
    5: "La verite tardive",
    6: "La cicatrice",
}

SCENE_TITLES = {
    "e01_s01_cour_ecole": "Montage - Cour d'ecole",
    "e01_s02_resultats_bac": "Resultats du bac",
    "e01_s03_maison_mere": "Maison familiale",
    "e01_s04_premiere_rencontre_campus": "Premiere rencontre au campus",
    "e02_s01_amitie_campus": "Amitie sur le campus",
    "e02_s02_confidence_arnaud": "Confidence sur Arnaud",
    "e02_s03_revisions_rattrapage": "Revisions de rattrapage",
    "e02_s04_tete_sur_epaule": "Tete sur l'epaule",
    "e03_s01_premier_baiser": "Premier baiser",
    "e03_s02_aveu_message_nuit": "Aveu par message",
    "e03_s03_debut_couple": "Debut du couple",
    "e03_s04_stage_mairie": "Stage a la mairie",
    "e04_s01_rentree_froide": "Rentree froide",
    "e04_s02_question_sans_reponse": "Question sans reponse",
    "e04_s03_relation_irreguliere": "Relation irreguliere",
    "e04_s04_dernier_baiser_campus": "Dernier baiser",
    "e05_s01_rupture_message": "Message de rupture",
    "e05_s02_statut_whatsapp_choc": "Choc WhatsApp",
    "e05_s03_aveu_trahison": "Aveu de trahison",
    "e06_s01_messages_apres_rupture": "Messages apres la rupture",
    "e06_s02_retour_lieux_vides": "Retour aux lieux vides",
    "e06_s03_lecons_de_vie": "Lecons de vie",
    "e06_s04_marche_aube": "Marche a l'aube",
}


def episode_dir_name(episode_number):
    return f"episode_{episode_number:02d}"



def episode_title(episode_number):
    return EPISODE_TITLES.get(episode_number, f"Episode {episode_number:02d}")



def scene_title(scene):
    return SCENE_TITLES.get(scene["slug"], scene["slug"])



def ordered_scene_basename(scene, ext=".mp4"):
    return f"{scene['scene']:02d}_{scene['slug']}{ext}"



def scene_clip_relative_path(scene):
    return Path("episodes") / episode_dir_name(scene["episode"]) / "scenes" / ordered_scene_basename(scene)



def rough_cut_relative_path(episode_number):
    return Path("episodes") / episode_dir_name(episode_number) / f"{episode_dir_name(episode_number)}_rough_cut.mp4"



def episode_scene_manifest_relative_path(episode_number):
    return Path("episodes") / episode_dir_name(episode_number) / "scene_manifest.json"



def episode_edit_order_relative_path(episode_number):
    return Path("episodes") / episode_dir_name(episode_number) / "EDIT_ORDER.md"



def parse_args():
    parser = argparse.ArgumentParser(description="Generate Sora 2 scene clips and assemble rough cuts by episode.")
    parser.add_argument("--config", default="Configuration.txt")
    parser.add_argument("--project-root", default="brvm_project")
    parser.add_argument("--episodes", nargs="*", type=int)
    parser.add_argument("--poll-interval", type=int, default=5)
    parser.add_argument("--timeout-minutes", type=int, default=45)
    return parser.parse_args()


def load_config(path: Path):
    text = path.read_text(encoding="utf-8", errors="ignore")
    base_url_match = re.search(r'base_url\s*=\s*"([^"]+)"', text)
    api_key_match = re.search(r'api_key\s*=\s*"([^"]+)"', text)
    if not base_url_match or not api_key_match:
        raise RuntimeError(f"Configuration incomplete in {path}")
    return {
        "base_url": base_url_match.group(1).rstrip("/"),
        "api_key": api_key_match.group(1),
    }


def request_json(method, url, headers, payload=None, retries=5, retry_delay=2):
    cmd = ["curl", "-sS", "-L", "-X", method]
    for key, value in headers.items():
        cmd.extend(["-H", f"{key}: {value}"])
    if payload is not None:
        cmd.extend(["-H", "Content-Type: application/json", "--data", json.dumps(payload)])
    cmd.extend(["-w", "\n%{http_code}", url])

    last_error = None
    for attempt in range(retries):
        try:
            result = subprocess.run(cmd, check=True, capture_output=True, text=True)
        except subprocess.CalledProcessError as exc:
            last_error = exc
            if attempt < retries - 1:
                time.sleep(retry_delay)
                continue
            stderr = (exc.stderr or "").strip()
            stdout = (exc.stdout or "").strip()
            raise RuntimeError(f"curl failed on {url}: {stderr or stdout or exc}") from exc

        if "\n" not in result.stdout:
            last_error = RuntimeError(f"Unexpected response from {url}: {result.stdout}")
            if attempt < retries - 1:
                time.sleep(retry_delay)
                continue
            raise last_error

        body, status_code = result.stdout.rsplit("\n", 1)
        if not status_code.startswith(("2", "3")):
            raise RuntimeError(f"HTTP {status_code} on {url}: {body}")

        try:
            return json.loads(body)
        except json.JSONDecodeError as exc:
            last_error = exc
            if attempt < retries - 1:
                time.sleep(retry_delay)
                continue
            raise RuntimeError(f"Invalid JSON from {url}: {body}") from exc

    raise RuntimeError(f"Request failed after retries for {url}: {last_error}")


def download_file(url, dest: Path):
    dest.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["curl", "-sS", "-L", url, "-o", str(dest)], check=True)


def save_json(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def load_json(path: Path, default):
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return default


def selected_scenes(episodes_filter):
    if not episodes_filter:
        return list(SCENES)
    wanted = set(episodes_filter)
    return [scene for scene in SCENES if scene["episode"] in wanted]


def ffmpeg_concat(clips, output_path: Path):
    if not clips:
        return
    list_file = output_path.with_suffix(".txt")
    list_file.parent.mkdir(parents=True, exist_ok=True)
    lines = []
    for clip in clips:
        lines.append(f"file '{clip.as_posix()}'")
    list_file.write_text("\n".join(lines) + "\n", encoding="utf-8")
    cmd = [
        "ffmpeg",
        "-y",
        "-f",
        "concat",
        "-safe",
        "0",
        "-i",
        str(list_file),
        "-c:v",
        "libx264",
        "-preset",
        "medium",
        "-crf",
        "18",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "128k",
        str(output_path),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def main():
    args = parse_args()
    config = load_config(Path(args.config))
    headers = {"Authorization": f"Bearer {config['api_key']}"}

    project_root = Path(args.project_root)
    output_root = project_root / "output" / "sora_series"
    manifests_dir = output_root / "manifests"
    jobs_path = manifests_dir / "jobs.json"
    summary_path = manifests_dir / "summary.json"
    prompt_manifest_path = manifests_dir / "prompt_manifest.json"

    scenes = selected_scenes(args.episodes)
    jobs = load_json(jobs_path, {})
    save_json(prompt_manifest_path, {"scenes": scenes})
    base_url = config["base_url"]

    for scene in scenes:
        slug = scene["slug"]
        clip_path = output_root / scene_clip_relative_path(scene)
        job = jobs.get(slug, {})

        if clip_path.exists() and job.get("status") == "completed":
            print(f"Skipping {slug}, clip already downloaded")
            continue

        reusable = bool(job.get("id", "").startswith("video_"))
        if not reusable:
            while True:
                payload = {
                    "model": "sora-2",
                    "prompt": scene["prompt"],
                    "seconds": scene["seconds"],
                    "size": "1280x720",
                }
                try:
                    result = request_json("POST", f"{base_url}/videos/generations", headers, payload)
                    break
                except Exception as exc:
                    message = str(exc)
                    if "user_concurrent_limit" in message or "HTTP 429" in message:
                        print(f"Waiting for concurrency slot before {slug}")
                        time.sleep(args.poll_interval)
                        continue
                    raise
            job = {
                "episode": scene["episode"],
                "scene": scene["scene"],
                "seconds": scene["seconds"],
                "id": result["id"],
                "status": result.get("status", "queued"),
                "poll_url": result.get("poll_url"),
                "provider_type": "queue" if result.get("poll_url") or str(result.get("id", "")).startswith("video-") else "video",
                "clip_path": str(clip_path),
                "prompt": scene["prompt"],
                "created_at": result.get("created_at"),
                "raw_result": result,
            }
            jobs[slug] = job
            save_json(jobs_path, jobs)
            print(f"Queued {slug}: {result['id']}")

        deadline = time.time() + (args.timeout_minutes * 60)
        while True:
            try:
                status = request_json("GET", f"{base_url}/videos/{job['id']}", headers)
            except Exception as exc:
                if not str(job.get("id", "")).startswith("video_"):
                    print(f"Invalid provider queue id for {slug}, resubmitting")
                    job = {}
                    jobs[slug] = job
                    save_json(jobs_path, jobs)
                    reusable = False
                    break
                raise

            job["status"] = status.get("status", job.get("status"))
            job["progress"] = status.get("progress")
            job["completed_at"] = status.get("completed_at")
            job["error"] = status.get("error")
            save_json(jobs_path, jobs)

            if job["status"] == "completed":
                if not clip_path.exists():
                    content = request_json("GET", f"{base_url}/videos/{job['id']}/content", headers)
                    job["content_url"] = content["url"]
                    download_file(content["url"], clip_path)
                    save_json(jobs_path, jobs)
                    print(f"Downloaded {slug}")
                break
            if job["status"] == "failed":
                raise RuntimeError(f"Generation failed for {slug}: {job.get('error')}")
            if time.time() > deadline:
                raise TimeoutError(f"Timed out waiting for {slug}")
            print(f"Waiting on {slug}: {job['status']}")
            time.sleep(args.poll_interval)

        if not clip_path.exists():
            # The loop broke because the queue id was invalid; retry the same scene.
            if not jobs.get(slug, {}).get("id"):
                while True:
                    payload = {
                        "model": "sora-2",
                        "prompt": scene["prompt"],
                        "seconds": scene["seconds"],
                        "size": "1280x720",
                    }
                    try:
                        result = request_json("POST", f"{base_url}/videos/generations", headers, payload)
                        break
                    except Exception as exc:
                        message = str(exc)
                        if "user_concurrent_limit" in message or "HTTP 429" in message:
                            print(f"Waiting for concurrency slot before retry {slug}")
                            time.sleep(args.poll_interval)
                            continue
                        raise
                job = {
                    "episode": scene["episode"],
                    "scene": scene["scene"],
                    "seconds": scene["seconds"],
                    "id": result["id"],
                    "status": result.get("status", "queued"),
                    "poll_url": result.get("poll_url"),
                    "provider_type": "queue" if result.get("poll_url") or str(result.get("id", "")).startswith("video-") else "video",
                    "clip_path": str(clip_path),
                    "prompt": scene["prompt"],
                    "created_at": result.get("created_at"),
                    "raw_result": result,
                }
                jobs[slug] = job
                save_json(jobs_path, jobs)
                print(f"Queued retry {slug}: {result['id']}")
                deadline = time.time() + (args.timeout_minutes * 60)
                while True:
                    status = request_json("GET", f"{base_url}/videos/{job['id']}", headers)
                    job["status"] = status.get("status", job.get("status"))
                    job["progress"] = status.get("progress")
                    job["completed_at"] = status.get("completed_at")
                    job["error"] = status.get("error")
                    save_json(jobs_path, jobs)
                    if job["status"] == "completed":
                        content = request_json("GET", f"{base_url}/videos/{job['id']}/content", headers)
                        job["content_url"] = content["url"]
                        download_file(content["url"], clip_path)
                        save_json(jobs_path, jobs)
                        print(f"Downloaded {slug}")
                        break
                    if job["status"] == "failed":
                        raise RuntimeError(f"Generation failed for {slug}: {job.get('error')}")
                    if time.time() > deadline:
                        raise TimeoutError(f"Timed out waiting for retry {slug}")
                    print(f"Waiting on retry {slug}: {job['status']}")
                    time.sleep(args.poll_interval)

    summary = {"episodes": []}
    for episode_number in sorted({scene["episode"] for scene in scenes}):
        episode_scenes = [scene for scene in scenes if scene["episode"] == episode_number]
        clip_paths = [output_root / scene_clip_relative_path(scene) for scene in episode_scenes if (output_root / scene_clip_relative_path(scene)).exists()]
        episode_output = output_root / rough_cut_relative_path(episode_number)
        if clip_paths:
            ffmpeg_concat(clip_paths, episode_output)
        summary["episodes"].append(
            {
                "episode": episode_number,
                "title": episode_title(episode_number),
                "clip_count": len(clip_paths),
                "output": str(episode_output),
                "clips": [str(path) for path in clip_paths],
                "duration_seconds": sum(scene["seconds"] for scene in episode_scenes if (clips_dir / f"{scene['slug']}.mp4").exists()),
            }
        )
    save_json(summary_path, summary)
    print(json.dumps(summary, indent=2, ensure_ascii=False))



if __name__ == "__main__":
    main()
