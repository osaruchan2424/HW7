from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class PipelinePaths:
    repo_root: Path
    pdf_path: Path
    transcript_path: Path
    project_dir: Path
    slide_images_dir: Path
    audio_dir: Path
    segments_dir: Path

