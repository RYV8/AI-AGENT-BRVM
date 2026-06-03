#!/usr/bin/env python3
import argparse
import json
import time
from pathlib import Path

import generate_sora_series as gen


def parse_args():
    parser = argparse.ArgumentParser(description="Resume or submit Sora 2 series generation with queue-aware polling.")
    parser.add_argument("--config", default="Configuration.txt")
    parser.add_argument("--project-root", default="brvm_project")
    parser.add_argument("--episodes", nargs="*", type=int)
    parser.add_argument("--poll-interval", type=int, default=15)
    parser.add_argument("--timeout-minutes", type=int, default=240)
    return parser.parse_args()


def scene_list(episodes_filter):
    if not episodes_filter:
        return list(gen.SCENES)
    wanted = set(episodes_filter)
    return [scene for scene in gen.SCENES if scene["episode"] in wanted]


def build_job_record(scene, clip_path, result):
    job_id = result["id"]
    poll_url = result.get("poll_url")
    provider_type = "queue" if poll_url or str(job_id).startswith("video-") else "video"
    return {
        "episode": scene["episode"],
        "scene": scene["scene"],
        "seconds": scene["seconds"],
        "id": job_id,
        "video_id": result.get("video_id"),
        "status": result.get("status", "queued"),
        "poll_url": poll_url,
        "provider_type": provider_type,
        "clip_path": str(clip_path),
        "prompt": scene["prompt"],
        "created_at": result.get("created_at"),
        "raw_result": result,
    }



def extract_video_id(payload, fallback=None):
    if not isinstance(payload, dict):
        return fallback
    candidates = [
        payload.get("video_id"),
        payload.get("result", {}).get("video_id") if isinstance(payload.get("result"), dict) else None,
        payload.get("result", {}).get("id") if isinstance(payload.get("result"), dict) else None,
        payload.get("data", {}).get("video_id") if isinstance(payload.get("data"), dict) else None,
        payload.get("data", {}).get("id") if isinstance(payload.get("data"), dict) else None,
    ]
    if str(payload.get("id", "")).startswith("video_"):
        candidates.insert(0, payload.get("id"))
    if fallback:
        candidates.append(fallback)
    for candidate in candidates:
        if isinstance(candidate, str) and candidate.startswith("video_"):
            return candidate
    return None



def queue_url(base_url, job):
    poll_url = job.get("poll_url")
    if poll_url:
        if poll_url.startswith("http://") or poll_url.startswith("https://"):
            return poll_url
        if poll_url.startswith("/"):
            return f"{base_url}{poll_url}"
        return f"{base_url}/{poll_url}"
    return f"{base_url}/jobs/{job['id']}"



def load_state(project_root: Path):
    output_root = project_root / "output" / "sora_series"
    manifests_dir = output_root / "manifests"
    jobs_path = manifests_dir / "jobs.json"
    summary_path = manifests_dir / "summary.json"
    prompt_manifest_path = manifests_dir / "prompt_manifest.json"
    jobs = gen.load_json(jobs_path, {})
    return {
        "output_root": output_root,
        "clips_dir": output_root / "clips",
        "episodes_dir": output_root / "episodes",
        "manifests_dir": manifests_dir,
        "jobs_path": jobs_path,
        "summary_path": summary_path,
        "prompt_manifest_path": prompt_manifest_path,
        "jobs": jobs,
    }



def save_jobs(state):
    gen.save_json(state["jobs_path"], state["jobs"])


def clip_path_for_scene(state, scene, job=None):
    if job and job.get("clip_path"):
        return Path(job["clip_path"])
    return state["output_root"] / gen.scene_clip_relative_path(scene)



def rough_cut_path_for_episode(state, episode_number):
    return state["output_root"] / gen.rough_cut_relative_path(episode_number)



def submit_missing_jobs(base_url, headers, scenes, state):
    for scene in scenes:
        slug = scene["slug"]
        job = state["jobs"].get(slug)
        clip_path = clip_path_for_scene(state, scene, job)
        if clip_path.exists() and job and job.get("status") == "completed":
            continue
        if job and job.get("id"):
            continue
        payload = {
            "model": "sora-2",
            "prompt": scene["prompt"],
            "seconds": scene["seconds"],
            "size": "1280x720",
        }
        result = gen.request_json("POST", f"{base_url}/videos/generations", headers, payload)
        state["jobs"][slug] = build_job_record(scene, clip_path, result)
        save_jobs(state)
        print(f"Submitted {slug}: {result['id']}")
        time.sleep(0.5)



def process_one_scene(base_url, headers, scene, state):
    slug = scene["slug"]
    job = state["jobs"].get(slug)
    clip_path = clip_path_for_scene(state, scene, job)
    if clip_path.exists() and job and job.get("status") == "completed":
        return True, False
    if not job:
        return False, False

    provider_type = job.get("provider_type")
    if not provider_type:
        provider_type = "queue" if job.get("poll_url") or str(job.get("id", "")).startswith("video-") else "video"
        job["provider_type"] = provider_type

    if provider_type == "queue":
        qurl = queue_url(base_url, job)
        payload = gen.request_json("GET", qurl, headers)
        job["queue_state"] = payload
        job["status"] = payload.get("status", job.get("status", "queued"))
        if payload.get("position") is not None:
            job["position"] = payload.get("position")
        video_id = extract_video_id(payload, fallback=job.get("video_id"))
        if video_id:
            job["video_id"] = video_id
            job["provider_type"] = "video"
            save_jobs(state)
            print(f"Queue resolved for {slug}: {video_id}")
            return False, True
        if job["status"] in {"failed", "cancelled"}:
            raise RuntimeError(f"Queue failed for {slug}: {json.dumps(payload, ensure_ascii=False)}")
        save_jobs(state)
        position = payload.get("position")
        if position is not None:
            print(f"Queued {slug}: position {position}")
        else:
            print(f"Queued {slug}: status {job['status']}")
        return False, False

    video_id = job.get("video_id") or job.get("id")
    payload = gen.request_json("GET", f"{base_url}/videos/{video_id}", headers)
    job["video_state"] = payload
    job["status"] = payload.get("status", job.get("status"))
    job["progress"] = payload.get("progress")
    job["completed_at"] = payload.get("completed_at")
    job["error"] = payload.get("error")
    save_jobs(state)

    if job["status"] == "completed":
        if not clip_path.exists():
            content = gen.request_json("GET", f"{base_url}/videos/{video_id}/content", headers)
            job["content_url"] = content["url"]
            gen.download_file(content["url"], clip_path)
            save_jobs(state)
            print(f"Downloaded {slug}")
        return True, True
    if job["status"] == "failed":
        raise RuntimeError(f"Video failed for {slug}: {json.dumps(payload, ensure_ascii=False)}")
    print(f"Processing {slug}: {job['status']}")
    return False, False



def assemble_outputs(scenes, state):
    summary = {"episodes": []}
    for episode_number in sorted({scene["episode"] for scene in scenes}):
        episode_scenes = [scene for scene in scenes if scene["episode"] == episode_number]
        clip_paths = [clip_path_for_scene(state, scene, state["jobs"].get(scene["slug"])) for scene in episode_scenes if clip_path_for_scene(state, scene, state["jobs"].get(scene["slug"])).exists()]
        episode_output = rough_cut_path_for_episode(state, episode_number)
        if clip_paths:
            gen.ffmpeg_concat(clip_paths, episode_output)
        summary["episodes"].append(
            {
                "episode": episode_number,
                "title": gen.episode_title(episode_number),
                "clip_count": len(clip_paths),
                "output": str(episode_output),
                "clips": [str(path) for path in clip_paths],
                "duration_seconds": sum(scene["seconds"] for scene in episode_scenes if clip_path_for_scene(state, scene, state["jobs"].get(scene["slug"])).exists()),
            }
        )
    gen.save_json(state["summary_path"], summary)
    return summary



def main():
    args = parse_args()
    config = gen.load_config(Path(args.config))
    headers = {"Authorization": f"Bearer {config['api_key']}"}
    base_url = config["base_url"]
    project_root = Path(args.project_root)
    scenes = scene_list(args.episodes)
    state = load_state(project_root)
    gen.save_json(state["prompt_manifest_path"], {"scenes": scenes})

    submit_missing_jobs(base_url, headers, scenes, state)

    deadline = time.time() + (args.timeout_minutes * 60)
    while True:
        all_done = True
        any_progress = False
        for scene in scenes:
            slug = scene["slug"]
            job = state["jobs"].get(slug)
            clip_path = clip_path_for_scene(state, scene, job)
            if clip_path.exists():
                continue
            all_done = False
            done, progressed = process_one_scene(base_url, headers, scene, state)
            any_progress = any_progress or progressed
            if done:
                continue
        summary = assemble_outputs(scenes, state)
        if all_done:
            print(json.dumps(summary, indent=2, ensure_ascii=False))
            return
        if time.time() > deadline:
            print(json.dumps(summary, indent=2, ensure_ascii=False))
            raise TimeoutError("Queue processing did not finish before timeout")
        if not any_progress:
            time.sleep(args.poll_interval)


if __name__ == "__main__":
    main()
