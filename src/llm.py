from __future__ import annotations

import json
from collections import defaultdict

import numpy as np
from openai import OpenAI

from .config import Settings


class OpenAILLM:
    def __init__(self, settings: Settings | None = None, client: OpenAI | None = None):
        self.settings = settings or Settings()
        self.client = client or OpenAI()  # lê OPENAI_API_KEY do ambiente
        # tokens gastos por etapa ("topics", "questions", "review", "fix", "embeddings")
        self.usage: dict[str, dict[str, int]] = defaultdict(lambda: {"input": 0, "output": 0, "calls": 0})

    def chat_json(self, system: str, user: str, task: str = "chat", temperature: float | None = 0.4) -> dict:
        """Chama o modelo pedindo um objeto JSON. Tenta de novo uma vez se o JSON vier inválido."""
        kwargs = {}
        if temperature is not None:
            kwargs["temperature"] = temperature

        last_error = None
        for _ in range(2):
            resp = self.client.chat.completions.create(
                model=self.settings.chat_model,
                response_format={"type": "json_object"},
                messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
                **kwargs,
            )
            self._track(task, resp.usage.prompt_tokens, resp.usage.completion_tokens)
            try:
                return json.loads(resp.choices[0].message.content)
            except (json.JSONDecodeError, TypeError) as exc:
                last_error = exc
        raise ValueError(f"O modelo não devolveu um JSON válido: {last_error}")

    def embed(self, texts: list[str]) -> np.ndarray:
        resp = self.client.embeddings.create(model=self.settings.embedding_model, input=texts)
        self._track("embeddings", resp.usage.total_tokens, 0)
        return np.array([d.embedding for d in resp.data], dtype=np.float32)

    def _track(self, task: str, tokens_in: int, tokens_out: int) -> None:
        u = self.usage[task]
        u["input"] += tokens_in or 0
        u["output"] += tokens_out or 0
        u["calls"] += 1

    def usage_summary(self) -> dict:
        total_in = sum(u["input"] for u in self.usage.values())
        total_out = sum(u["output"] for u in self.usage.values())
        return {"por_etapa": dict(self.usage), "tokens_entrada": total_in, "tokens_saida": total_out}
