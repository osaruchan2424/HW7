from __future__ import annotations

from pathlib import Path

import requests
from gtts import gTTS


def synthesize_speech(
    text: str,
    output_path: Path,
    elevenlabs_api_key: str | None = None,
    elevenlabs_voice_id: str | None = None,
) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    if elevenlabs_api_key and elevenlabs_voice_id:
        _synthesize_with_elevenlabs(
            text=text,
            output_path=output_path,
            api_key=elevenlabs_api_key,
            voice_id=elevenlabs_voice_id,
        )
        return

    # Lightweight fallback for local runs when ElevenLabs is unavailable.
    tts = gTTS(text=text, lang="en")
    tts.save(str(output_path))


def _synthesize_with_elevenlabs(
    text: str,
    output_path: Path,
    api_key: str,
    voice_id: str,
) -> None:
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
    headers = {
        "xi-api-key": api_key,
        "Content-Type": "application/json",
        "Accept": "audio/mpeg",
    }
    payload = {
        "text": text,
        "model_id": "eleven_multilingual_v2",
        "voice_settings": {"stability": 0.45, "similarity_boost": 0.75},
    }
    response = requests.post(url, json=payload, headers=headers, timeout=120)
    response.raise_for_status()
    output_path.write_bytes(response.content)

