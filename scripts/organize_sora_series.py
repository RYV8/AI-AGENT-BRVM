#!/usr/bin/env python3
import argparse
import json
from pathlib import Path

import generate_sora_series as gen


ROOT_NAME = "sora_series"



def parse_args():
    parser = argparse.ArgumentParser(description="Organize Sora series outputs by episode and scene order.")
    parser.add_argument("--project-root", default="brvm_project")
    return parser.parse_args()



def scene_output_path(output_root: Path, scene):
    return output_root / gen.scene_clip_relative_path(scene)



def rough_cut_output_path(output_root: Path, episode_number: int):
    return output_root / gen.rough_cut_relative_path(episode_number)



def episode_manifest_path(output_root: Path, episode_number: int):
    return output_root / gen.episode_scene_manifest_relative_path(episode_number)



def episode_edit_order_path(output_root: Path, episode_number: int):
    return output_root / gen.episode_edit_order_relative_path(episode_number)



def load_json(path: Path, default):
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return default



def write_json(path: Path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")



def move_if_needed(old_path: Path, new_path: Path):
    if old_path.exists() and not new_path.exists():
        new_path.parent.mkdir(parents=True, exist_ok=True)
        old_path.rename(new_path)
        return True
    return False



def build_episode_edit_markdown(episode_number, scenes, jobs, output_root: Path):
    lines = []
    lines.append(f"# Episode {episode_number:02d} - {gen.episode_title(episode_number)}")
    lines.append("")
    lines.append("Ordre de montage des scenes:")
    lines.append("")
    for scene in scenes:
        job = jobs.get(scene["slug"], {})
        clip_path = scene_output_path(output_root, scene)
        status = job.get("status", "not_submitted")
        position = job.get("position")
        position_suffix = f" | queue_position: {position}" if position is not None else ""
        lines.append(
            f"{scene['scene']}. `{clip_path.relative_to(output_root)}` | {gen.scene_title(scene)} | {scene['seconds']}s | status: {status}{position_suffix}"
        )
    lines.append("")
    lines.append(f"Rough cut cible: `{rough_cut_output_path(output_root, episode_number).relative_to(output_root)}`")
    lines.append("")
    return "\n".join(lines) + "\n"



def build_index_markdown(scenes_by_episode, jobs, output_root: Path):
    lines = []
    lines.append("# Sora Series Index")
    lines.append("")
    lines.append("Organisation des clips par episode puis par ordre de scene.")
    lines.append("")
    for episode_number in sorted(scenes_by_episode):
        episode_scenes = scenes_by_episode[episode_number]
        completed = sum(1 for scene in episode_scenes if scene_output_path(output_root, scene).exists())
        total = len(episode_scenes)
        lines.append(f"## Episode {episode_number:02d} - {gen.episode_title(episode_number)}")
        lines.append("")
        lines.append(f"- Scenes: {total}")
        lines.append(f"- Clips disponibles: {completed}/{total}")
        lines.append(f"- Dossier: `{(output_root / 'episodes' / gen.episode_dir_name(episode_number)).relative_to(output_root)}`")
        lines.append(f"- Manifeste: `{episode_manifest_path(output_root, episode_number).relative_to(output_root)}`")
        lines.append(f"- Ordre de montage: `{episode_edit_order_path(output_root, episode_number).relative_to(output_root)}`")
        lines.append("")
    return "\n".join(lines) + "\n"



def main():
    args = parse_args()
    project_root = Path(args.project_root)
    output_root = project_root / "output" / ROOT_NAME
    manifests_dir = output_root / "manifests"
    jobs_path = manifests_dir / "jobs.json"
    prompt_manifest_path = manifests_dir / "prompt_manifest.json"
    summary_path = manifests_dir / "summary.json"
    index_path = output_root / "INDEX.md"

    jobs = load_json(jobs_path, {})
    scenes = list(gen.SCENES)

    scenes_by_episode = {}
    for scene in scenes:
        scenes_by_episode.setdefault(scene["episode"], []).append(scene)

    # Move old flat clip outputs if they exist.
    legacy_clips_dir = output_root / "clips"
    legacy_episodes_dir = output_root / "episodes"
    for scene in scenes:
        new_clip_path = scene_output_path(output_root, scene)
        old_clip_path = legacy_clips_dir / f"{scene['slug']}.mp4"
        move_if_needed(old_clip_path, new_clip_path)

    for episode_number in scenes_by_episode:
        old_rough_cut = legacy_episodes_dir / f"episode_{episode_number:02d}.mp4"
        new_rough_cut = rough_cut_output_path(output_root, episode_number)
        move_if_needed(old_rough_cut, new_rough_cut)

    summary = {"episodes": []}
    for episode_number in sorted(scenes_by_episode):
        episode_scenes = sorted(scenes_by_episode[episode_number], key=lambda item: item["scene"])
        episode_dir = output_root / "episodes" / gen.episode_dir_name(episode_number)
        scenes_dir = episode_dir / "scenes"
        scenes_dir.mkdir(parents=True, exist_ok=True)

        manifest_payload = {
            "episode": episode_number,
            "episode_title": gen.episode_title(episode_number),
            "episode_dir": str(episode_dir),
            "rough_cut_path": str(rough_cut_output_path(output_root, episode_number)),
            "scenes": [],
        }

        available_clips = []
        for scene in episode_scenes:
            clip_path = scene_output_path(output_root, scene)
            job = jobs.get(scene["slug"], {})
            job["episode"] = scene["episode"]
            job["scene"] = scene["scene"]
            job["episode_title"] = gen.episode_title(scene["episode"])
            job["scene_title"] = gen.scene_title(scene)
            job["clip_path"] = str(clip_path)
            job["relative_clip_path"] = str(gen.scene_clip_relative_path(scene))
            if not job.get("provider_type"):
                if job.get("poll_url") or str(job.get("id", "")).startswith("video-"):
                    job["provider_type"] = "queue"
                elif str(job.get("video_id") or job.get("id", "")).startswith("video_"):
                    job["provider_type"] = "video"
            if job.get("id") and not job.get("status"):
                job["status"] = "queued"
            jobs[scene["slug"]] = job

            clip_exists = clip_path.exists()
            if clip_exists:
                available_clips.append(clip_path)

            manifest_payload["scenes"].append(
                {
                    "order": scene["scene"],
                    "slug": scene["slug"],
                    "scene_title": gen.scene_title(scene),
                    "seconds": scene["seconds"],
                    "clip_path": str(clip_path),
                    "relative_clip_path": str(gen.scene_clip_relative_path(scene)),
                    "clip_exists": clip_exists,
                    "status": job.get("status", "not_submitted"),
                    "provider_type": job.get("provider_type"),
                    "job_id": job.get("id"),
                    "video_id": job.get("video_id"),
                    "queue_position": job.get("position"),
                }
            )

        manifest_path = episode_manifest_path(output_root, episode_number)
        edit_path = episode_edit_order_path(output_root, episode_number)
        write_json(manifest_path, manifest_payload)
        edit_path.parent.mkdir(parents=True, exist_ok=True)
        edit_path.write_text(build_episode_edit_markdown(episode_number, episode_scenes, jobs, output_root), encoding="utf-8")

        summary["episodes"].append(
            {
                "episode": episode_number,
                "title": gen.episode_title(episode_number),
                "scene_count": len(episode_scenes),
                "clip_count": len(available_clips),
                "episode_dir": str(episode_dir),
                "rough_cut_path": str(rough_cut_output_path(output_root, episode_number)),
                "manifest_path": str(manifest_path),
                "edit_order_path": str(edit_path),
                "scenes_dir": str(scenes_dir),
            }
        )

    write_json(jobs_path, jobs)
    write_json(prompt_manifest_path, {"scenes": scenes})
    write_json(summary_path, summary)
    index_path.write_text(build_index_markdown(scenes_by_episode, jobs, output_root), encoding="utf-8")


if __name__ == "__main__":
    main()
