# apps/content/services/llm_service.py

import json
import re
from typing import Any

from django.conf import settings
from openai import OpenAI

from apps.scripts.services.prompt_engine import PromptEngine


class LLMService:
    MODEL = "gpt-4o-mini"

    def __init__(self):
        if not settings.OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY is not configured")

        self.client = OpenAI(api_key=settings.OPENAI_API_KEY)

    def generate_conversation_plan(self, content):
        return self._request_json(
            system_prompt=PromptEngine.build_system_prompt(),
            user_prompt=PromptEngine.build_conversation_plan_prompt(content),
            temperature=0.45,
            max_tokens=3200,
        )

    def generate_dialogue_section(self, content, plan, section, previous_dialogue):
        return self._request_json(
            system_prompt=PromptEngine.build_system_prompt(),
            user_prompt=PromptEngine.build_section_prompt(
                content=content,
                plan=plan,
                section=section,
                previous_dialogue=previous_dialogue,
            ),
            temperature=0.78,
            max_tokens=3800,
        )

    def review_dialogue_section(
        self,
        content,
        previous_dialogue,
        current_section_dialogue,
        section,
    ):
        return self._request_json(
            system_prompt=PromptEngine.build_system_prompt(),
            user_prompt=PromptEngine.build_section_review_prompt(
                content=content,
                previous_dialogue=previous_dialogue,
                current_section_dialogue=current_section_dialogue,
                section=section,
            ),
            temperature=0.15,
            max_tokens=1400,
        )

    def rewrite_dialogue_section(
        self,
        content,
        section,
        previous_dialogue,
        current_section_dialogue,
        review,
    ):
        return self._request_json(
            system_prompt=PromptEngine.build_system_prompt(),
            user_prompt=PromptEngine.build_section_rewrite_prompt(
                content=content,
                section=section,
                previous_dialogue=previous_dialogue,
                current_section_dialogue=current_section_dialogue,
                review=review,
            ),
            temperature=0.7,
            max_tokens=3800,
        )

    def polish_dialogue(self, content, dialogue, target_word_count):
        return self._request_json(
            system_prompt=PromptEngine.build_system_prompt(),
            user_prompt=PromptEngine.build_polish_prompt(
                content=content,
                dialogue=dialogue,
                target_word_count=target_word_count,
            ),
            temperature=0.4,
            max_tokens=10000,
        )

    def expand_dialogue(
        self,
        content,
        polished_result,
        target_word_count,
        current_word_count,
    ):
        return self._request_json(
            system_prompt=PromptEngine.build_system_prompt(),
            user_prompt=PromptEngine.build_expand_prompt(
                content=content,
                polished_result=polished_result,
                target_word_count=target_word_count,
                current_word_count=current_word_count,
            ),
            temperature=0.65,
            max_tokens=8500,
        )

    def _request_json(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.7,
        max_tokens: int = 4000,
    ) -> dict[str, Any]:
        response = self.client.chat.completions.create(
            model=self.MODEL,
            messages=[
                {
                    "role": "system",
                    "content": system_prompt,
                },
                {
                    "role": "user",
                    "content": user_prompt,
                },
            ],
            temperature=temperature,
            max_tokens=max_tokens,
            response_format={"type": "json_object"},
        )

        raw_text = response.choices[0].message.content or ""

        try:
            return self._parse_json(raw_text)
        except json.JSONDecodeError:
            repaired_text = self._repair_json(raw_text)
            return self._parse_json(repaired_text)

    def _repair_json(self, raw_text: str) -> str:
        repair_prompt = PromptEngine.build_repair_json_prompt(raw_text)

        response = self.client.chat.completions.create(
            model=self.MODEL,
            messages=[
                {
                    "role": "system",
                    "content": "You fix invalid JSON. Return valid JSON only.",
                },
                {
                    "role": "user",
                    "content": repair_prompt,
                },
            ],
            temperature=0.0,
            max_tokens=8500,
            response_format={"type": "json_object"},
        )

        return response.choices[0].message.content or "{}"

    @classmethod
    def _parse_json(cls, text: str) -> dict[str, Any]:
        cleaned_text = cls._clean_json(text)
        parsed = json.loads(cleaned_text)

        if not isinstance(parsed, dict):
            raise ValueError("LLM response must be a JSON object")

        return parsed

    @staticmethod
    def _clean_json(text: str) -> str:
        text = (text or "").strip()

        if text.startswith("```"):
            text = re.sub(r"^```(?:json)?", "", text)
            text = re.sub(r"```$", "", text)
            text = text.strip()

        return text