import time
import asyncio
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import AsyncIterator
from sqlalchemy.orm import Session

from app.config import Settings
from app.schemas import InferenceLogIn
from app.services.inference_logger import best_effort_log
from app.services.redaction import preview


@dataclass
class LLMResult:
    content: str
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    total_tokens: int | None = None


class ProviderError(RuntimeError):
    pass


class LLMRouter:
    def __init__(self, settings: Settings):
        self.settings = settings

    async def chat(self, provider: str, model: str, messages: list[dict[str, str]]) -> LLMResult:
        provider = provider.lower()
        if provider in {"openai", "deepseek", "grok"}:
            return await self._openai_compatible_chat(provider, model, messages)
        if provider == "gemini":
            return await self._gemini_chat(model, messages)
        if provider in {"mock", "local"}:
            return self._local_fallback(messages)
        raise ProviderError(f"Provider '{provider}' is not configured")

    async def stream(self, provider: str, model: str, messages: list[dict[str, str]]) -> AsyncIterator[str]:
        provider = provider.lower()
        if provider in {"openai", "deepseek", "grok"}:
            async for chunk in self._openai_compatible_stream(provider, model, messages):
                yield chunk
            return
        if provider == "gemini":
            result = await self._gemini_chat(model, messages)
            for word in result.content.split(" "):
                yield f"{word} "
            return
        fallback = self._local_fallback(messages).content
        for word in fallback.split(" "):
            yield f"{word} "

    def _provider_credentials(self, provider: str) -> tuple[str | None, str | None]:
        if provider == "openai":
            return self.settings.openai_api_key, self.settings.openai_base_url
        if provider == "deepseek":
            return self.settings.deepseek_api_key, self.settings.deepseek_base_url
        if provider == "grok":
            return self.settings.grok_api_key, self.settings.grok_base_url
        return None, None

    async def _openai_compatible_chat(self, provider: str, model: str, messages: list[dict[str, str]]) -> LLMResult:
        api_key, base_url = self._provider_credentials(provider)
        if not api_key:
            return self._local_fallback(messages)
        from openai import AsyncOpenAI

        client = AsyncOpenAI(api_key=api_key, base_url=base_url, timeout=self.settings.request_timeout_seconds)
        response = await client.chat.completions.create(model=model, messages=messages)
        content = response.choices[0].message.content or ""
        usage = response.usage
        return LLMResult(
            content=content,
            prompt_tokens=getattr(usage, "prompt_tokens", None),
            completion_tokens=getattr(usage, "completion_tokens", None),
            total_tokens=getattr(usage, "total_tokens", None),
        )

    async def _openai_compatible_stream(self, provider: str, model: str, messages: list[dict[str, str]]) -> AsyncIterator[str]:
        api_key, base_url = self._provider_credentials(provider)
        if not api_key:
            fallback = self._local_fallback(messages).content
            for word in fallback.split(" "):
                yield f"{word} "
            return
        from openai import AsyncOpenAI

        client = AsyncOpenAI(api_key=api_key, base_url=base_url, timeout=self.settings.request_timeout_seconds)
        stream = await client.chat.completions.create(model=model, messages=messages, stream=True)
        async for event in stream:
            delta = event.choices[0].delta.content
            if delta:
                yield delta

    async def _gemini_chat(self, model: str, messages: list[dict[str, str]]) -> LLMResult:
        api_key = self.settings.gemini_api_key or self.settings.google_api_key
        if not api_key:
            return self._local_fallback(messages)

        models = [model]
        models.extend(
            fallback.strip()
            for fallback in self.settings.gemini_fallback_models.split(",")
            if fallback.strip() and fallback.strip() != model
        )

        def call_gemini() -> LLMResult:
            from google import genai

            client = genai.Client(api_key=api_key)
            prompt = self._messages_to_prompt(messages)
            last_error: Exception | None = None
            used_model = model
            for candidate_model in models:
                try:
                    response = client.models.generate_content(model=candidate_model, contents=prompt)
                    used_model = candidate_model
                    break
                except Exception as exc:
                    last_error = exc
            else:
                return self._local_fallback(messages)

            content = getattr(response, "text", "") or ""
            usage = getattr(response, "usage_metadata", None)
            prompt_tokens = getattr(usage, "prompt_token_count", None) if usage else None
            completion_tokens = getattr(usage, "candidates_token_count", None) if usage else None
            total_tokens = getattr(usage, "total_token_count", None) if usage else None
            return LLMResult(
                content=content,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                total_tokens=total_tokens,
            )

        return await asyncio.to_thread(call_gemini)

    def _messages_to_prompt(self, messages: list[dict[str, str]]) -> str:
        lines = [
            "You are a concise, helpful chatbot in an LLM inference observability demo.",
            "Answer normal general-knowledge and productivity questions directly.",
            "Use the observability project context only when the user asks about this system, AI pipelines, logging, or architecture.",
            "Use the recent conversation below to answer the final user message.",
        ]
        for message in messages[-8:]:
            role = message["role"].title()
            lines.append(f"{role}: {message['content']}")
        return "\n".join(lines)

    def _local_fallback(self, messages: list[dict[str, str]]) -> LLMResult:
        user_message = next((m["content"] for m in reversed(messages) if m["role"] == "user"), "")
        lower_message = user_message.lower()
        if "metadata" in lower_message or "logging" in lower_message:
            content = (
                "An inference logging system should capture the provider, model, latency, request status, "
                "token usage, timestamps, session ID, and safe input/output previews. Those fields make it "
                "possible to debug failures, track cost, measure quality, and understand production behavior."
            )
        elif "scale" in lower_message or "traffic" in lower_message or "ingestion" in lower_message:
            content = (
                "To scale this pipeline, move logs through a durable queue, run separate ingestion workers, "
                "batch database writes, and partition high-volume tables by time. Dashboards should read from "
                "aggregated metrics or a monitoring backend instead of scanning raw logs for every request."
            )
        elif "latency" in lower_message:
            content = (
                "Latency monitoring matters because LLM applications are interactive and users notice slow "
                "responses quickly. Tracking average and p95 latency helps teams catch provider issues, slow "
                "prompts, overloaded workers, and database bottlenecks before they become user-facing incidents."
            )
        elif "50lpa" in lower_message or "50 lpa" in lower_message or "job" in lower_message:
            content = (
                "A 50 LPA job in 90 days is possible only if you aim at high-paying roles with proof of strong "
                "execution. Pick one target role, build two polished production-style projects, publish clean "
                "GitHub READMEs and demos, apply to 15-25 relevant roles daily, ask for referrals, and practice "
                "DSA, system design, and project explanation every day. Your strongest story should be: I can "
                "build, deploy, monitor, and explain real systems end to end."
            )
        elif "system" in lower_message or "does" in lower_message:
            content = (
                "This system is a lightweight observability layer for an LLM application. It stores chat "
                "messages, captures inference metadata, ingests logs, and turns that data into operational "
                "dashboards for latency, throughput, errors, and token usage."
            )
        else:
            content = (
                "This request has been processed through the chat pipeline, stored with conversation context, "
                "and logged through the inference observability layer. The same path records latency, status, "
                "provider details, token estimates, and safe previews for dashboard analysis."
            )
        return LLMResult(content=content, prompt_tokens=len(user_message.split()), completion_tokens=len(content.split()), total_tokens=len(user_message.split()) + len(content.split()))


async def call_llm_with_logging(
    db: Session,
    settings: Settings,
    conversation_id,
    messages: list[dict[str, str]],
    provider: str,
    model: str,
) -> LLMResult:
    router = LLMRouter(settings)
    started_at = datetime.now(UTC)
    start = time.perf_counter()
    input_text = "\n".join(f"{m['role']}: {m['content']}" for m in messages[-6:])
    try:
        result = await router.chat(provider, model, messages)
        completed_at = datetime.now(UTC)
        best_effort_log(
            db,
            InferenceLogIn(
                conversation_id=conversation_id,
                provider=provider,
                model=model,
                status="success",
                latency_ms=int((time.perf_counter() - start) * 1000),
                input_preview=preview(input_text, settings.log_input_chars),
                output_preview=preview(result.content, settings.log_output_chars),
                prompt_tokens=result.prompt_tokens,
                completion_tokens=result.completion_tokens,
                total_tokens=result.total_tokens,
                started_at=started_at,
                completed_at=completed_at,
            ),
        )
        return result
    except Exception as exc:
        completed_at = datetime.now(UTC)
        best_effort_log(
            db,
            InferenceLogIn(
                conversation_id=conversation_id,
                provider=provider,
                model=model,
                status="error",
                latency_ms=int((time.perf_counter() - start) * 1000),
                input_preview=preview(input_text, settings.log_input_chars),
                error_message=str(exc),
                started_at=started_at,
                completed_at=completed_at,
            ),
        )
        raise
