from __future__ import annotations

from pathlib import Path
from typing import List

from pdf2image import convert_from_path


def rasterize_pdf_to_pngs(pdf_path: Path, output_dir: Path, dpi: int = 150) -> List[Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    pages = convert_from_path(str(pdf_path), dpi=dpi)
    image_paths: List[Path] = []

    for idx, page in enumerate(pages, start=1):
        image_path = output_dir / f"slide_{idx:03d}.png"
        page.save(str(image_path), "PNG")
        image_paths.append(image_path)

    return image_paths

