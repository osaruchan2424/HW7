# Homework 7 - Agentic Video Lecture Pipeline

This repository contains a Python pipeline that converts a slide deck PDF into a narrated lecture video using multi-stage AI agents.

## What the pipeline does

1. Reads `lecture_transcript.txt` and generates `style.json` in the repo root.
2. Creates a timestamped project folder at `projects/project_YYYYMMDD_HHMMSS/`.
3. Rasterizes PDF slides to PNG files in `slide_images/`.
4. Generates `slide_description.json` sequentially (each slide sees prior descriptions).
5. Generates `premise.json` from slide descriptions.
6. Generates `arc.json` from premise + slide descriptions.
7. Generates narration per slide with continuity and title-slide introduction behavior.
8. Synthesizes slide-level audio (`audio/slide_001.mp3`, etc.).
9. Builds per-slide video segments and concatenates to one final MP4 named after the PDF stem.

## Project structure

```
.
├── README.md
├── style.json
├── Lecture_17_AI_screenplays.pdf
├── requirements.txt
├── run_lecture_pipeline.py
├── lecture_transcript.txt
├── lecture_agents/
│   ├── __init__.py
│   ├── ai_agents.py
│   ├── audio.py
│   ├── io_utils.py
│   ├── models.py
│   ├── slide_processing.py
│   └── video.py
└── projects/
```

Generated files are written under each timestamped folder in `projects/`.

## Setup

1. Put `Lecture_17_AI_screenplays.pdf` in the repository root.
2. Put the full transcript in `lecture_transcript.txt`.
3. Create `.env` with:

```
GEMINI_API_KEY=your_key_here
# Optional (if set, ElevenLabs is used for TTS; otherwise gTTS fallback is used)
ELEVENLABS_API_KEY=your_key_here
ELEVENLABS_VOICE_ID=your_voice_id
```

4. Install dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

5. Ensure system tools are installed:
   - `ffmpeg`
   - Poppler tools (`pdftoppm`) for `pdf2image`

## Run

```bash
python run_lecture_pipeline.py --pdf Lecture_17_AI_screenplays.pdf --transcript lecture_transcript.txt
```

## Notes

- `slide_images/`, `audio/`, `segments/`, and generated `.mp4` files are gitignored.
- The final video is saved as `projects/project_YYYYMMDD_HHMMSS/<PDF_basename>.mp4`.

