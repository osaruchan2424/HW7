from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

from google import genai
from google.genai import types


class LectureAgentClient:
    def __init__(self, api_key: str, model_name: str) -> None:
        self.client = genai.Client(api_key=api_key)
        self.model_name = model_name

    def _generate_json(
        self,
        prompt: str,
        image_path: Path | None = None,
    ) -> Dict[str, Any]:
        parts: List[types.Part] = [types.Part.from_text(text=prompt)]
        if image_path is not None:
            parts.append(
                types.Part.from_bytes(
                    data=image_path.read_bytes(),
                    mime_type="image/png",
                )
            )

        response = self.client.models.generate_content(
            model=self.model_name,
            contents=[types.Content(role="user", parts=parts)],
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.4,
            ),
        )
        text = response.text or "{}"
        return json.loads(text)

    def build_style_profile(self, transcript: str) -> Dict[str, Any]:
        prompt = (
            "Analyze the following lecture transcript and produce a JSON style profile "
            "for narration generation. Include fields for tone, pacing, vocabulary level, "
            "signature framing patterns, use_of_examples, filler_patterns, transitions, and "
            "guidance_for_tts_delivery. Keep output strictly valid JSON.\n\n"
            f"Transcript:\n{transcript}"
        )
        return self._generate_json(prompt)

    def describe_slide(
        self,
        slide_image: Path,
        prior_descriptions: List[Dict[str, Any]],
        slide_index: int,
    ) -> Dict[str, Any]:
        prompt = (
            "You are generating a slide-by-slide lecture understanding record.\n"
            f"Current slide index: {slide_index}\n"
            "Given this slide image and prior slide descriptions, produce JSON with fields: "
            "slide_index, title_guess, key_visuals, key_points, inferred_transition_from_prior, "
            "questions_this_slide_answers.\n"
            "Prior slide descriptions:\n"
            f"{json.dumps(prior_descriptions, ensure_ascii=True)}"
        )
        return self._generate_json(prompt, image_path=slide_image)

    def build_premise(self, slide_descriptions: List[Dict[str, Any]]) -> Dict[str, Any]:
        prompt = (
            "Given the slide descriptions JSON, create premise.json as valid JSON with fields: "
            "thesis, scope, learning_objectives, intended_audience, assumptions, exclusions.\n"
            f"Slide descriptions:\n{json.dumps(slide_descriptions, ensure_ascii=True)}"
        )
        return self._generate_json(prompt)

    def build_arc(
        self,
        premise: Dict[str, Any],
        slide_descriptions: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        prompt = (
            "Given premise JSON and slide descriptions JSON, produce arc.json as valid JSON with "
            "fields: phases (array), phase_to_slide_ranges, escalation_pattern, recap_strategy, "
            "and expected_takeaways. Keep it faithful to premise.\n"
            f"Premise:\n{json.dumps(premise, ensure_ascii=True)}\n"
            f"Slide descriptions:\n{json.dumps(slide_descriptions, ensure_ascii=True)}"
        )
        return self._generate_json(prompt)

    def narrate_slide(
        self,
        slide_image: Path,
        slide_index: int,
        slide_description: Dict[str, Any],
        style: Dict[str, Any],
        premise: Dict[str, Any],
        arc: Dict[str, Any],
        all_descriptions: List[Dict[str, Any]],
        prior_narrations: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        title_slide_instruction = (
            "This is the title slide. The narrator must introduce themselves and provide a short lecture summary."
            if slide_index == 1
            else "Continue naturally from prior content."
        )
        prompt = (
            "Generate one slide narration in valid JSON with fields: slide_index, narration, speaking_notes.\n"
            "The narration should sound like the style profile and maintain continuity with prior narrations.\n"
            f"{title_slide_instruction}\n"
            f"Style:\n{json.dumps(style, ensure_ascii=True)}\n"
            f"Premise:\n{json.dumps(premise, ensure_ascii=True)}\n"
            f"Arc:\n{json.dumps(arc, ensure_ascii=True)}\n"
            f"Current slide description:\n{json.dumps(slide_description, ensure_ascii=True)}\n"
            f"All descriptions:\n{json.dumps(all_descriptions, ensure_ascii=True)}\n"
            f"Prior narrations:\n{json.dumps(prior_narrations, ensure_ascii=True)}"
        )
        return self._generate_json(prompt, image_path=slide_image)

