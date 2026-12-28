from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
from typing import Any

from .config import RuntimeEnv


class LLMClient:
    """Zero-dependency multi-provider LLM client with JSON parsing and clean fallback.

    Supports:
    - Gemini REST API (GEMINI_API_KEY)
    - OpenAI or OpenAI-compatible Chat Completions (OPENAI_API_KEY + OPENAI_BASE_URL)
    - Local Ollama (OLLAMA_HOST)
    - Offline template fallback when no provider is configured/reachable
    """

    def __init__(self, env: RuntimeEnv):
        self.env = env
        self.active_provider = self._resolve_provider()

    def _resolve_provider(self) -> str:
        pref = (self.env.llm_provider or "auto").lower()
        if pref == "template":
            return "template"
        if pref == "gemini":
            return "gemini" if self.env.gemini_api_key else "template"
        if pref == "openai":
            return "openai" if self.env.openai_api_key else "template"
        if pref == "ollama":
            return "ollama"
        # auto priority
        if self.env.gemini_api_key:
            return "gemini"
        if self.env.openai_api_key:
            return "openai"
        return "template"

    def is_live(self) -> bool:
        return self.active_provider != "template"

    def generate_json(self, system_prompt: str, user_prompt: str, temperature: float = 0.7) -> tuple[dict[str, Any] | None, str]:
        """Return (parsed_json_or_none, provider_used)."""
        if self.active_provider == "template":
            return None, "template"

        try:
            if self.active_provider == "gemini":
                text = self._call_gemini(system_prompt, user_prompt, temperature)
            elif self.active_provider == "openai":
                text = self._call_openai(system_prompt, user_prompt, temperature)
            elif self.active_provider == "ollama":
                text = self._call_ollama(system_prompt, user_prompt, temperature)
            else:
                return None, "template"
            parsed = _extract_json(text)
            if isinstance(parsed, dict):
                return parsed, self.active_provider
        except (urllib.error.URLError, TimeoutError, ValueError, KeyError, json.JSONDecodeError):
            pass
        return None, "template"

    def generate_chat(
        self,
        system_prompt: str,
        messages: list[dict[str, str]],
        temperature: float = 0.85,
    ) -> tuple[str | None, str]:
        """Multi-turn conversational reply returning (plain_text_or_none, provider_used)."""
        if self.active_provider == "template":
            return None, "template"
        try:
            if self.active_provider == "gemini":
                url = (
                    f"https://generativelanguage.googleapis.com/v1beta/models/"
                    f"{self.env.gemini_model}:generateContent?key={self.env.gemini_api_key}"
                )
                contents = [
                    {
                        "role": "model" if m.get("role") == "assistant" else "user",
                        "parts": [{"text": str(m.get("content", ""))}],
                    }
                    for m in messages
                    if str(m.get("content", "")).strip()
                ]
                payload = {
                    "system_instruction": {"parts": [{"text": system_prompt}]},
                    "contents": contents or [{"role": "user", "parts": [{"text": "Hello"}]}],
                    "generationConfig": {"temperature": temperature, "maxOutputTokens": 420},
                }
                data = _post_json(url, payload, headers={"Content-Type": "application/json"})
                text = data["candidates"][0]["content"]["parts"][0]["text"].strip()
                return (text or None), "gemini"
            if self.active_provider == "openai":
                url = f"{self.env.openai_base_url}/chat/completions"
                oai_msgs = [{"role": "system", "content": system_prompt}] + [
                    {"role": m.get("role", "user"), "content": str(m.get("content", ""))}
                    for m in messages
                    if str(m.get("content", "")).strip()
                ]
                payload = {"model": self.env.openai_model, "temperature": temperature, "messages": oai_msgs}
                data = _post_json(
                    url,
                    payload,
                    headers={"Content-Type": "application/json", "Authorization": f"Bearer {self.env.openai_api_key}"},
                )
                text = str(data["choices"][0]["message"]["content"]).strip()
                return (text or None), "openai"
            if self.active_provider == "ollama":
                url = f"{self.env.ollama_host}/api/chat"
                oll_msgs = [{"role": "system", "content": system_prompt}] + [
                    {"role": m.get("role", "user"), "content": str(m.get("content", ""))}
                    for m in messages
                    if str(m.get("content", "")).strip()
                ]
                payload = {"model": self.env.ollama_model, "stream": False, "options": {"temperature": temperature}, "messages": oll_msgs}
                data = _post_json(url, payload, headers={"Content-Type": "application/json"})
                text = str(data["message"]["content"]).strip()
                return (text or None), "ollama"
        except (urllib.error.URLError, TimeoutError, ValueError, KeyError, json.JSONDecodeError):
            pass
        return None, "template"

    def _call_gemini(self, system_prompt: str, user_prompt: str, temperature: float) -> str:
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.env.gemini_model}:generateContent?key={self.env.gemini_api_key}"
        )
        payload = {
            "system_instruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {
                "temperature": temperature,
                "responseMimeType": "application/json",
            },
        }
        data = _post_json(url, payload, headers={"Content-Type": "application/json"})
        return data["candidates"][0]["content"]["parts"][0]["text"]

    def _call_openai(self, system_prompt: str, user_prompt: str, temperature: float) -> str:
        url = f"{self.env.openai_base_url}/chat/completions"
        payload = {
            "model": self.env.openai_model,
            "temperature": temperature,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        data = _post_json(
            url,
            payload,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.env.openai_api_key}",
            },
        )
        return data["choices"][0]["message"]["content"]

    def _call_ollama(self, system_prompt: str, user_prompt: str, temperature: float) -> str:
        url = f"{self.env.ollama_host}/api/chat"
        payload = {
            "model": self.env.ollama_model,
            "stream": False,
            "format": "json",
            "options": {"temperature": temperature},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        data = _post_json(url, payload, headers={"Content-Type": "application/json"})
        return data["message"]["content"]


def _post_json(url: str, payload: dict[str, Any], headers: dict[str, str], timeout: int = 45) -> dict[str, Any]:
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _extract_json(text: str) -> dict[str, Any] | None:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", cleaned, re.DOTALL)
        if match:
            return json.loads(match.group(0))
        return None
