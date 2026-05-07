from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Iterable, List


def _run_ffmpeg(command: List[str]) -> None:
    subprocess.run(command, check=True)


def make_video_segment(slide_image: Path, audio_path: Path, segment_path: Path) -> None:
    segment_path.parent.mkdir(parents=True, exist_ok=True)
    command = [
        "ffmpeg",
        "-y",
        "-loop",
        "1",
        "-i",
        str(slide_image),
        "-i",
        str(audio_path),
        "-vf",
        "scale=trunc(iw/2)*2:trunc(ih/2)*2",
        "-c:v",
        "libx264",
        "-tune",
        "stillimage",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-pix_fmt",
        "yuv420p",
        "-shortest",
        str(segment_path),
    ]
    _run_ffmpeg(command)


def concat_segments(segments: Iterable[Path], output_mp4: Path, working_dir: Path) -> None:
    working_dir.mkdir(parents=True, exist_ok=True)
    list_file = working_dir / "segments.txt"
    lines = [f"file '{segment.resolve()}'" for segment in segments]
    list_file.write_text("\n".join(lines), encoding="utf-8")

    command = [
        "ffmpeg",
        "-y",
        "-f",
        "concat",
        "-safe",
        "0",
        "-i",
        str(list_file),
        "-c",
        "copy",
        str(output_mp4),
    ]
    _run_ffmpeg(command)

