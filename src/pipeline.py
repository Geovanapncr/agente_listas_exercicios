from __future__ import annotations

from pathlib import Path
from typing import Callable

from .agent import ExerciseAgent, ExerciseList
from .config import Settings
from .ingest import load_documents
from .vectorstore import VectorStore


def build_agent(
    paths: list[str | Path],
    llm=None,
    settings: Settings | None = None,
    on_log: Callable[[str], None] | None = None,
) -> tuple[ExerciseAgent, VectorStore]:
    settings = settings or Settings()
    if llm is None:
        from .llm import OpenAILLM  # importado aqui para os testes rodarem sem a OpenAI

        llm = OpenAILLM(settings)

    chunks = load_documents(paths, settings.chunk_size, settings.chunk_overlap)
    if not chunks:
        raise ValueError("Nenhum texto foi extraído dos arquivos enviados.")

    store = VectorStore(llm)
    store.add(chunks)
    return ExerciseAgent(llm, store, settings, on_log=on_log), store


def generate_list(paths: list[str | Path], subject: str, n_questions: int = 10, llm=None,
                  settings: Settings | None = None, on_log=None, **kwargs) -> tuple[ExerciseList, VectorStore]:
    agent, store = build_agent(paths, llm=llm, settings=settings, on_log=on_log)
    return agent.run(subject, n_questions=n_questions, **kwargs), store
