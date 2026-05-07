from __future__ import annotations

import argparse
from datetime import datetime
import os
from pathlib import Path
from typing import Any, Dict, List

from dotenv import load_dotenv

from lecture_agents.ai_agents import LectureAgentClient
from lecture_agents.audio import synthesize_speech
from lecture_agents.io_utils import read_text, write_json
from lecture_agents.models import PipelinePaths
from lecture_agents.slide_processing import rasterize_pdf_to_pngs
from lecture_agents.video import concat_segments, make_video_segment


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run lecture PDF-to-video pipeline.")
    parser.add_argument(
        "--pdf",
        default="Lecture_17_AI_screenplays.pdf",
        help="Path to lecture slides PDF.",
    )
    parser.add_argument(
        "--transcript",
        default="lecture_transcript.txt",
        help="Path to lecture transcript text file.",
    )
    parser.add_argument(
        "--model",
        default="gemini-2.5-flash",
        help="Model used for structured agent stages.",
    )
    parser.add_argument(
        "--dpi",
        type=int,
        default=150,
        help="Rasterization DPI for slide images.",
    )
    return parser.parse_args()


def build_paths(repo_root: Path, pdf_path: Path, transcript_path: Path) -> PipelinePaths:
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    project_dir = repo_root / "projects" / f"project_{ts}"
    slide_images_dir = project_dir / "slide_images"
    audio_dir = project_dir / "audio"
    segments_dir = project_dir / "segments"
    project_dir.mkdir(parents=True, exist_ok=True)
    slide_images_dir.mkdir(parents=True, exist_ok=True)
    audio_dir.mkdir(parents=True, exist_ok=True)
    segments_dir.mkdir(parents=True, exist_ok=True)
    return PipelinePaths(
        repo_root=repo_root,
        pdf_path=pdf_path,
        transcript_path=transcript_path,
        project_dir=project_dir,
        slide_images_dir=slide_images_dir,
        audio_dir=audio_dir,
        segments_dir=segments_dir,
    )


def main() -> None:
    load_dotenv()
    args = parse_args()
    repo_root = Path(__file__).resolve().parent
    pdf_path = (repo_root / args.pdf).resolve()
    transcript_path = (repo_root / args.transcript).resolve()

    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF not found: {pdf_path}")
    if not transcript_path.exists():
        raise FileNotFoundError(f"Transcript not found: {transcript_path}")

    gemini_api_key = os.getenv("GEMINI_API_KEY")
    if not gemini_api_key:
        raise ValueError("Set GEMINI_API_KEY in environment or .env file.")

    paths = build_paths(repo_root=repo_root, pdf_path=pdf_path, transcript_path=transcript_path)
    agent = LectureAgentClient(api_key=gemini_api_key, model_name=args.model)

    transcript = read_text(transcript_path)
    style = agent.build_style_profile(transcript=transcript)
    write_json(repo_root / "style.json", style)

    slide_images = rasterize_pdf_to_pngs(pdf_path=pdf_path, output_dir=paths.slide_images_dir, dpi=args.dpi)

    slide_descriptions: List[Dict[str, Any]] = []
    for idx, image_path in enumerate(slide_images, start=1):
        description = agent.describe_slide(
            slide_image=image_path,
            prior_descriptions=slide_descriptions,
            slide_index=idx,
        )
        slide_descriptions.append(description)
    write_json(paths.project_dir / "slide_description.json", slide_descriptions)

    premise = agent.build_premise(slide_descriptions=slide_descriptions)
    write_json(paths.project_dir / "premise.json", premise)

    arc = agent.build_arc(premise=premise, slide_descriptions=slide_descriptions)
    write_json(paths.project_dir / "arc.json", arc)

    combined: List[Dict[str, Any]] = []
    prior_narrations: List[Dict[str, Any]] = []
    elevenlabs_api_key = os.getenv("ELEVENLABS_API_KEY")
    elevenlabs_voice_id = os.getenv("ELEVENLABS_VOICE_ID")

    segment_paths: List[Path] = []
    for idx, (image_path, description) in enumerate(zip(slide_images, slide_descriptions), start=1):
        narration_obj = agent.narrate_slide(
            slide_image=image_path,
            slide_index=idx,
            slide_description=description,
            style=style,
            premise=premise,
            arc=arc,
            all_descriptions=slide_descriptions,
            prior_narrations=prior_narrations,
        )
        narration_text = narration_obj.get("narration", "").strip()
        if not narration_text:
            raise ValueError(f"Empty narration generated for slide {idx}")

        audio_path = paths.audio_dir / f"slide_{idx:03d}.mp3"
        synthesize_speech(
            text=narration_text,
            output_path=audio_path,
            elevenlabs_api_key=elevenlabs_api_key,
            elevenlabs_voice_id=elevenlabs_voice_id,
        )

        segment_path = paths.segments_dir / f"segment_{idx:03d}.mp4"
        make_video_segment(slide_image=image_path, audio_path=audio_path, segment_path=segment_path)
        segment_paths.append(segment_path)

        combined_item = {
            "slide_index": idx,
            "slide_description": description,
            "narration": narration_obj,
            "audio_file": str(audio_path.relative_to(paths.project_dir)),
        }
        combined.append(combined_item)
        prior_narrations.append(
            {"slide_index": idx, "narration": narration_text, "speaking_notes": narration_obj.get("speaking_notes", "")}
        )

    write_json(paths.project_dir / "slide_description_narration.json", combined)

    output_video = paths.project_dir / f"{pdf_path.stem}.mp4"
    concat_segments(segment_paths, output_video, paths.segments_dir)
    print(f"Pipeline complete. Project output: {paths.project_dir}")
    print(f"Final video: {output_video}")


if __name__ == "__main__":
    main()

