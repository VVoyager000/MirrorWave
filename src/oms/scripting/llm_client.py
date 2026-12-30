from __future__ import annotations

import json
import re
from typing import Protocol, TypeVar

from pydantic import BaseModel

from oms.core.config import Settings

T = TypeVar("T", bound=BaseModel)


class StructuredLLMClient(Protocol):
    """统一结构化 LLM 协议：支持 Gemini / Vertex AI / OpenAI 兼容 / 本地 Ollama 热切换。"""

    def generate_structured(
        self,
        *,
        model: str,
        system_prompt: str,
        user_prompt: str,
        schema: type[T],
        temperature: float = 0.2,
    ) -> T: ...


def _extract_json_block(text: str) -> str:
    raw = text.strip()
    m = re.search(r"```(?:json)?\s*(\{.*\})\s*```", raw, re.DOTALL)
    if m:
        return m.group(1)
    first = raw.find("{")
    last = raw.rfind("}")
    if first != -1 and last > first:
        return raw[first : last + 1]
    return raw


class GeminiStructuredClient:
    """支持 Google AI Studio (gemini_api) 与 Google Cloud Vertex AI (vertex_ai) 零改代码切换。"""

    def __init__(self, settings: Settings) -> None:
        from google import genai

        self.settings = settings
        if settings.llm_provider == "vertex_ai":
            if not settings.google_cloud_project:
                raise RuntimeError("Vertex AI 模式必须配置 GOOGLE_CLOUD_PROJECT")
            self.client = genai.Client(
                vertexai=True,
                project=settings.google_cloud_project,
                location=settings.google_cloud_location,
            )
        else:
            if not settings.gemini_api_key:
                raise RuntimeError("请先配置 GEMINI_API_KEY")
            self.client = genai.Client(api_key=settings.gemini_api_key)

    def generate_structured(
        self,
        *,
        model: str,
        system_prompt: str,
        user_prompt: str,
        schema: type[T],
        temperature: float = 0.2,
    ) -> T:
        from google.genai import types

        resp = self.client.models.generate_content(
            model=model,
            contents=user_prompt,
            config=types.GenerateContentConfig(
                system_instruction=system_prompt,
                temperature=temperature,
                response_mime_type="application/json",
                response_schema=schema,
            ),
        )
        if not resp.text:
            raise RuntimeError(f"Gemini 模型 {model} 返回空文本")
        return schema.model_validate_json(resp.text)


class OpenAICompatibleClient:
    """支持 OpenAI / DeepSeek / OpenRouter / Qwen / Kimi 以及本地 Ollama (http://127.0.0.1:11434/v1)。"""

    def __init__(self, settings: Settings) -> None:
        from openai import OpenAI

        self.settings = settings
        is_ollama = settings.llm_provider == "ollama"
        base_url = "http://127.0.0.1:11434/v1" if is_ollama else settings.openai_base_url
        api_key = "ollama" if is_ollama else (settings.openai_api_key or "")
        if not api_key:
            raise RuntimeError("请先配置 OPENAI_API_KEY（或切换至本地 Ollama 模式）")
        self.default_model = settings.openai_model or ("qwen2.5:14b" if is_ollama else "gpt-4o-mini")
        self.client = OpenAI(api_key=api_key, base_url=base_url)

    def generate_structured(
        self,
        *,
        model: str,
        system_prompt: str,
        user_prompt: str,
        schema: type[T],
        temperature: float = 0.2,
    ) -> T:
        chosen_model = self.default_model if model.startswith("gemini-") else (model or self.default_model)
        schema_json = json.dumps(schema.model_json_schema(), ensure_ascii=False)
        full_sys = (
            f"{system_prompt}\n\n"
            f"You MUST reply with ONLY a valid JSON object strictly matching this JSON Schema:\n{schema_json}"
        )
        resp = self.client.chat.completions.create(
            model=chosen_model,
            temperature=temperature,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": full_sys},
                {"role": "user", "content": user_prompt},
            ],
        )
        content = (resp.choices[0].message.content or "").strip()
        return schema.model_validate_json(_extract_json_block(content))


def is_llm_configured(settings: Settings) -> bool:
    p = (settings.llm_provider or "gemini_api").lower()
    if p == "vertex_ai":
        return bool(settings.google_cloud_project)
    if p == "openai_compatible":
        return bool(settings.openai_api_key)
    if p == "ollama":
        return True
    return bool(settings.gemini_api_key and settings.gemini_api_key != "CHANGE_ME")


def create_llm_client(settings: Settings) -> StructuredLLMClient:
    p = (settings.llm_provider or "gemini_api").lower()
    if p in ("openai_compatible", "ollama"):
        return OpenAICompatibleClient(settings)
    return GeminiStructuredClient(settings)
