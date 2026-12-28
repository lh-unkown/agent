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
                convo_lines = [system_prompt, ""]
                for m in messages:
                    body = str(m.get("content", "")).strip()
                    if not body:
                        continue
                    role_lbl = "Assistant" if m.get("role") == "assistant" else "Boss"
                    convo_lines.append(f"{role_lbl}: {body}")
                convo_lines.append("Assistant:")
                prompt_text = "\n".join(convo_lines)

                text = self._call_gemini_interactions(prompt_text)
                if not text:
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
                    data = _post_json(url, payload, headers={"Content-Type": "application/json", "x-goog-api-key": self.env.gemini_api_key})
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

    def _call_gemini_interactions(self, input_text: str) -> str:
        """Call the Gemini v1beta/interactions endpoint with x-goog-api-key header."""
        url = "https://generativelanguage.googleapis.com/v1beta/interactions"
        payload = {
            "model": self.env.gemini_model,
            "input": input_text,
        }
        try:
            data = _post_json(
                url,
                payload,
                headers={
                    "Content-Type": "application/json",
                    "x-goog-api-key": self.env.gemini_api_key,
                },
            )
            return _extract_interaction_text(data)
        except Exception:
            return ""

    def _call_gemini(self, system_prompt: str, user_prompt: str, temperature: float) -> str:
        combined = f"{system_prompt}\n\n{user_prompt}"
        text = self._call_gemini_interactions(combined)
        if text:
            return text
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
        data = _post_json(url, payload, headers={"Content-Type": "application/json", "x-goog-api-key": self.env.gemini_api_key})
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


def _extract_interaction_text(data: dict[str, Any]) -> str:
    """Extract plain text from a Gemini v1beta/interactions JSON response."""
    if not isinstance(data, dict):
        return ""
    steps = data.get("steps")
    if isinstance(steps, list):
        step_parts: list[str] = []
        for step in steps:
            if not isinstance(step, dict) or step.get("type") != "model_output":
                continue
            content = step.get("content")
            if isinstance(content, list):
                for item in content:
                    if isinstance(item, dict) and isinstance(item.get("text"), str) and item["text"].strip():
                        step_parts.append(item["text"].strip())
            elif isinstance(content, str) and content.strip():
                step_parts.append(content.strip())
        if step_parts:
            return "\n".join(step_parts).strip()
    if isinstance(data.get("output_text"), str) and data["output_text"].strip():
        return data["output_text"].strip()
    if isinstance(data.get("text"), str) and data["text"].strip():
        return data["text"].strip()
    outputs = data.get("outputs")
    if isinstance(outputs, list):
        parts: list[str] = []
        for item in outputs:
            if isinstance(item, dict) and isinstance(item.get("text"), str) and item["text"].strip():
                parts.append(item["text"].strip())
        if parts:
            return "\n".join(parts).strip()
    output = data.get("output")
    if isinstance(output, str) and output.strip():
        return output.strip()
    if isinstance(output, list):
        parts = []
        for item in output:
            if isinstance(item, dict) and isinstance(item.get("text"), str) and item["text"].strip():
                parts.append(item["text"].strip())
        if parts:
            return "\n".join(parts).strip()
    candidates = data.get("candidates")
    if isinstance(candidates, list) and candidates:
        try:
            return str(candidates[0]["content"]["parts"][0]["text"]).strip()
        except Exception:
            pass
    return ""

