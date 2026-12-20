import json
import logging
import re
from typing import Any, Dict, List, Optional
import requests

logger = logging.getLogger(__name__)


class LLMClient:
    """Unified LLM client supporting Gemini, Groq, and OpenAI-compatible APIs."""

    def __init__(
        self,
        provider: str = "auto",
        gemini_api_key: str = "",
        gemini_model: str = "gemini-2.5-flash",
        groq_api_key: str = "",
        groq_model: str = "llama-3.3-70b-versatile",
        openai_api_key: str = "",
        openai_base_url: str = "https://api.openai.com/v1",
        openai_model: str = "gpt-4o-mini",
    ) -> None:
        self.provider = provider.lower()
        self.gemini_api_key = gemini_api_key
        self.gemini_model = gemini_model
        self.groq_api_key = groq_api_key
        self.groq_model = groq_model
        self.openai_api_key = openai_api_key
        self.openai_base_url = openai_base_url.rstrip("/")
        self.openai_model = openai_model

    def active_provider(self) -> str:
        if self.provider == "local":
            return "local"
        if self.provider == "gemini" and self.gemini_api_key:
            return "gemini"
        if self.provider == "groq" and self.groq_api_key:
            return "groq"
        if self.provider == "openai" and self.openai_api_key:
            return "openai"
        if self.provider == "auto":
            if self.gemini_api_key:
                return "gemini"
            if self.groq_api_key:
                return "groq"
            if self.openai_api_key:
                return "openai"
        return "local"

    def generate_mcqs_json(
        self,
        prompt: str,
        system_instruction: str,
    ) -> Optional[List[Dict[str, Any]]]:
        provider = self.active_provider()
        if provider == "local":
            return None

        try:
            if provider == "gemini":
                raw = self._call_gemini(prompt, system_instruction)
            elif provider == "groq":
                raw = self._call_groq(prompt, system_instruction)
            elif provider == "openai":
                raw = self._call_openai(prompt, system_instruction)
            else:
                return None

            return self._parse_json_array(raw)
        except Exception as exc:
            logger.warning("LLM provider '%s' failed (%s); falling back to local grounded engine.", provider, exc)
            return None

    def _call_gemini(self, prompt: str, system_instruction: str) -> str:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=self.gemini_api_key)
        response = client.models.generate_content(
            model=self.gemini_model,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
                temperature=0.35,
                response_mime_type="application/json",
            ),
        )
        return response.text or "[]"

    def _call_groq(self, prompt: str, system_instruction: str) -> str:
        from groq import Groq

        client = Groq(api_key=self.groq_api_key)
        completion = client.chat.completions.create(
            model=self.groq_model,
            temperature=0.35,
            messages=[
                {"role": "system", "content": system_instruction},
                {"role": "user", "content": prompt},
            ],
        )
        return completion.choices[0].message.content or "[]"

    def _call_openai(self, prompt: str, system_instruction: str) -> str:
        resp = requests.post(
            f"{self.openai_base_url}/chat/completions",
            headers={
                "Authorization": f"Bearer {self.openai_api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": self.openai_model,
                "temperature": 0.35,
                "messages": [
                    {"role": "system", "content": system_instruction},
                    {"role": "user", "content": prompt},
                ],
            },
            timeout=45,
        )
        resp.raise_for_status()
        data = resp.json()
        return data["choices"][0]["message"]["content"] or "[]"

    @staticmethod
    def _parse_json_array(raw: str) -> Optional[List[Dict[str, Any]]]:
        text = raw.strip()
        # Strip markdown fences if present
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
        try:
            parsed = json.loads(text)
            if isinstance(parsed, dict) and "questions" in parsed and isinstance(parsed["questions"], list):
                return parsed["questions"]
            if isinstance(parsed, list):
                return parsed
        except json.JSONDecodeError:
            match = re.search(r"\[.*\]", text, flags=re.DOTALL)
            if match:
                try:
                    parsed = json.loads(match.group(0))
                    if isinstance(parsed, list):
                        return parsed
                except json.JSONDecodeError:
                    return None
        return None

