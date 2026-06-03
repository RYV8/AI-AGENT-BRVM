#!/usr/bin/env python3
import argparse
import json
import time
from pathlib import Path

import generate_sora_series as gen


FILM_ROOT = "skydiving_video"
STYLE_PREFIX = (
    "Ultra realistic cinematic documentary style, portrait 9:16, same young adult first-time skydiver in every shot, "
    "short dark hair, plain dark jumpsuit, tandem harness, emotionally authentic face, realistic skin texture, "
    "natural body movement, subtle camera shake, no text, no watermark, no fantasy, no exaggerated acting. "
)

SCENES = [
    {
        "order": 1,
        "slug": "s01_confession_plane",
        "seconds": 8,
        "prompt": STYLE_PREFIX
        + "Close-up inside a small aircraft before the jump, the skydiver looks down at trembling hands and breathes nervously, "
        + "soft daylight from the open door, cold gray-blue grade, shallow depth of field, intimate framing, plane vibration, documentary realism.",
    },
    {
        "order": 2,
        "slug": "s02_internal_fear",
        "seconds": 8,
        "prompt": STYLE_PREFIX
        + "Inside the aircraft, an instructor tightens the harness on the nervous beginner, the skydiver forces a small smile, "
        + "then looks down through the open door, wind entering the cabin, tight grip on the metal bar, restrained tension, natural motion.",
    },
    {
        "order": 3,
        "slug": "s03_open_door_hesitation",
        "seconds": 8,
        "prompt": STYLE_PREFIX
        + "The aircraft door is fully open, intense wind fills the frame, the skydiver hesitates at the threshold for a beat, "
        + "then commits to the jump, brief camera instability, motion blur, believable physics, no glamour, documentary style.",
    },
    {
        "order": 4,
        "slug": "s04_leap_freefall",
        "seconds": 12,
        "prompt": STYLE_PREFIX
        + "The jump and immediate freefall above clouds, one second of wind-only impact right after leaving the aircraft, "
        + "then stable falling, fear turns into shock, natural body movement, neutral daylight, cinematic but restrained, realistic aerial motion.",
    },
    {
        "order": 5,
        "slug": "s05_transformation",
        "seconds": 12,
        "prompt": STYLE_PREFIX
        + "Freefall above clouds continues, the skydiver shifts from fear to amazement, expression softens into a small authentic smile, "
        + "arms open naturally, sunlight on the face, balanced colors, smooth aerial tracking, believable physics, emotional freedom.",
    },
    {
        "order": 6,
        "slug": "s06_landing_reflection",
        "seconds": 8,
        "prompt": STYLE_PREFIX
        + "Parachute opens smoothly with a realistic jolt, then peaceful descent under warm golden sunlight, soft bloom, relieved laughter, "
        + "looking back at the sky in silence, gentle camera movement, documentary realism, quiet emotional ending.",
    },
]


def parse_args():
    parser = argparse.ArgumentParser(description="Generate the skydiving emotional video with Sora 2.")
    parser.add_argument("--config", default="Configuration.txt")
    parser.add_argument("--project-root", default="brvm_project")
    parser.add_argument("--poll-interval", type=int, default=10)
    parser.add_argument("--timeout-minutes", type=int, default=240)
    return parser.parse_args()


def output_root(project_root: Path) -> Path:
    return project_root / "output" / FILM_ROOT


def scene_clip_path(root: Path, scene) -> Path:
    return root / "clips" / f"{scene['order']:02d}_{scene['slug']}.mp4"


def jobs_path(root: Path) -> Path:
    return root / "manifests" / "jobs.json"


def summary_path(root: Path) -> Path:
    return root / "manifests" / "summary.json"


def prompt_manifest_path(root: Path) -> Path:
    return root / "manifests" / "prompt_manifest.json"


def load_jobs(path: Path):
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return {}


def save_jobs(path: Path, jobs):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(jobs, indent=2, ensure_ascii=False), encoding="utf-8")


def scene_payload(scene):
    return {
        "model": "sora-2",
        "prompt": scene["prompt"],
        "seconds": scene["seconds"],
        "size": "720x1280",
    }


def qurl(base_url: str, job: dict) -> str:
    if job.get("provider_type") == "video" and job.get("video_id"):
        return f"{base_url}/videos/{job['video_id']}"
    poll_url = job.get("poll_url")
    if poll_url:
        if poll_url.startswith("http://") or poll_url.startswith("https://"):
            return poll_url
        if poll_url.startswith("/"):
            return f"{base_url}{poll_url}"
        return f"{base_url}/{poll_url}"
    return f"{base_url}/videos/{job['id']}"


def content_url(base_url: str, video_id: str) -> str:
    return f"{base_url}/videos/{video_id}/content"


def job_record(scene, result, clip_path: Path):
    return {
        "order": scene["order"],
        "slug": scene["slug"],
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


def submit_scene(base_url: str, headers: dict, scene: dict):
    return gen.request_json("POST", f"{base_url}/videos/generations", headers, scene_payload(scene))


def poll_scene(base_url: str, headers: dict, job: dict):
    return gen.request_json("GET", qurl(base_url, job), headers)


def download_content(base_url: str, headers: dict, job: dict, clip_path: Path):
    video_id = job.get("video_id") or job["id"]
    content = gen.request_json("GET", content_url(base_url, video_id), headers)
    job["content_url"] = content["url"]
    gen.download_file(content["url"], clip_path)


def build_summary(scenes, root: Path, jobs):
    summary = {"clips": [], "rough_cut": str(root / "skydiving_rough_cut.mp4")}
    for scene in scenes:
        clip_path = scene_clip_path(root, scene)
        job = jobs.get(scene["slug"], {})
        summary["clips"].append(
            {
                "order": scene["order"],
                "slug": scene["slug"],
                "seconds": scene["seconds"],
                "clip_path": str(clip_path),
                "status": job.get("status", "not_submitted"),
                "id": job.get("id"),
                "video_id": job.get("video_id"),
            }
        )
    return summary


def assemble_rough_cut(root: Path, scenes):
    clips = [scene_clip_path(root, scene) for scene in scenes if scene_clip_path(root, scene).exists()]
    output_path = root / "skydiving_rough_cut.mp4"
    if clips:
        gen.ffmpeg_concat(clips, output_path)
    return output_path


def main():
    args = parse_args()
    config = gen.load_config(Path(args.config))
    headers = {"Authorization": f"Bearer {config['api_key']}"}
    base_url = config["base_url"]

    project_root = Path(args.project_root)
    root = output_root(project_root)
    clips_root = root / "clips"
    manifests_root = root / "manifests"
    clips_root.mkdir(parents=True, exist_ok=True)
    manifests_root.mkdir(parents=True, exist_ok=True)

    jobs_file = jobs_path(root)
    jobs = load_jobs(jobs_file)
    save_jobs(jobs_file, jobs)
    gen.save_json(prompt_manifest_path(root), {"scenes": SCENES})

    for scene in SCENES:
        clip_path = scene_clip_path(root, scene)
        job = jobs.get(scene["slug"])
        if clip_path.exists() and job and job.get("status") == "completed":
            print(f"Skipping {scene['slug']}, clip already downloaded")
            continue
        if job and job.get("id"):
            continue

        while True:
            try:
                result = submit_scene(base_url, headers, scene)
                job = job_record(scene, result, clip_path)
                jobs[scene["slug"]] = job
                save_jobs(jobs_file, jobs)
                print(f"Submitted {scene['slug']}: {result['id']}")
                break
            except Exception as exc:
                message = str(exc)
                if "HTTP 429" in message or "user_concurrent_limit" in message:
                    print(f"Waiting for a slot before submitting {scene['slug']}")
                    time.sleep(args.poll_interval)
                    continue
                raise

    deadline = time.time() + (args.timeout_minutes * 60)

    while True:
        all_done = True
        for scene in SCENES:
            clip_path = scene_clip_path(root, scene)
            job = jobs.get(scene["slug"])
            if clip_path.exists() and job and job.get("status") == "completed":
                continue
            all_done = False

            if not job or not job.get("id"):
                break

            try:
                status = poll_scene(base_url, headers, job)
            except Exception as exc:
                message = str(exc)
                if "HTTP 429" in message or "HTTP 404" in message or "user_concurrent_limit" in message:
                    print(f"Waiting on {scene['slug']}: transient API response")
                    continue
                raise

            job["status"] = status.get("status", job.get("status", "queued"))
            job["progress"] = status.get("progress")
            job["completed_at"] = status.get("completed_at")
            job["error"] = status.get("error")
            if status.get("video_id"):
                job["video_id"] = status.get("video_id")
                job["provider_type"] = "video"
            jobs[scene["slug"]] = job
            save_jobs(jobs_file, jobs)

            if job["status"] == "completed":
                if not clip_path.exists():
                    download_content(base_url, headers, job, clip_path)
                    save_jobs(jobs_file, jobs)
                    print(f"Downloaded {scene['slug']}")
                continue

            if job["status"] == "failed":
                raise RuntimeError(f"Generation failed for {scene['slug']}: {json.dumps(status, ensure_ascii=False)}")

            print(f"Processing {scene['slug']}: {job['status']}")

        summary = build_summary(SCENES, root, jobs)
        summary["rough_cut"] = str(assemble_rough_cut(root, SCENES))
        gen.save_json(summary_path(root), summary)

        if all_done:
            print(json.dumps(summary, indent=2, ensure_ascii=False))
            return

        if time.time() > deadline:
            print(json.dumps(summary, indent=2, ensure_ascii=False))
            raise TimeoutError("Skydiving video generation did not finish before timeout")

        time.sleep(args.poll_interval)


if __name__ == "__main__":
    main()
