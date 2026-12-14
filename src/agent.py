from __future__ import annotations

import json
import time
from dataclasses import asdict, dataclass, field
from typing import Callable

from . import prompts
from .config import Settings
from .ingest import Chunk
from .vectorstore import VectorStore

VALID_TYPES = {"dissertativa", "multipla_escolha", "calculo"}
VALID_DIFFICULTIES = {"facil", "media", "dificil"}


@dataclass
class Topic:
    name: str
    description: str


@dataclass
class Question:
    topic: str
    statement: str
    qtype: str
    difficulty: str
    options: list[str]
    answer: str
    sources: list[str]
    status: str = "pendente"          # "aprovada" | "descartada"
    attempts: int = 0
    review_notes: list[str] = field(default_factory=list)
    approved_first_try: bool = False


@dataclass
class ExerciseList:
    subject: str
    topics: list[Topic]
    questions: list[Question]
    discarded: list[Question]
    log: list[str]
    elapsed_seconds: float = 0.0
    usage: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return asdict(self)


class ExerciseAgent:
    def __init__(
        self,
        llm,
        store: VectorStore,
        settings: Settings | None = None,
        on_log: Callable[[str], None] | None = None,
    ):
        self.llm = llm
        self.store = store
        self.settings = settings or Settings()
        self.on_log = on_log
        self._log: list[str] = []

    # ------------------------------------------------------------ utilidades
    def log(self, message: str) -> None:
        self._log.append(message)
        if self.on_log:
            self.on_log(message)

    @staticmethod
    def format_context(chunks: list[Chunk]) -> str:
        return "\n\n".join(f"[{c.id}] ({c.citation})\n{c.text}" for c in chunks)

    def _overview(self) -> str:
        """Amostra espalhada do material, dentro de um limite de caracteres."""
        chunks = self.store.chunks
        if not chunks:
            return ""
        per_chunk = 600
        max_chunks = max(1, self.settings.overview_chars // per_chunk)
        step = max(1, len(chunks) // max_chunks)
        sample = chunks[::step][:max_chunks]
        return "\n\n".join(f"[{c.citation}]\n{c.text[:per_chunk]}" for c in sample)

    @staticmethod
    def _distribute(total: int, n: int) -> list[int]:
        base, extra = divmod(total, n)
        return [base + (1 if i < extra else 0) for i in range(n)]

    # ------------------------------------------------------------ 1. planejar
    def extract_topics(self, subject: str) -> list[Topic]:
        data = self.llm.chat_json(
            prompts.TOPICS_SYSTEM,
            prompts.TOPICS_USER.format(
                subject=subject, max_topics=self.settings.max_topics, overview=self._overview()
            ),
            task="topics",
            temperature=0.2,
        )
        topics = [
            Topic(t["nome"].strip(), t.get("descricao", "").strip())
            for t in data.get("topicos", [])
            if t.get("nome")
        ][: self.settings.max_topics]
        if not topics:
            raise RuntimeError("Não foi possível identificar tópicos no material.")
        return topics

    # ------------------------------------------------------------ 3. gerar
    def _parse_question(self, raw: dict, topic: Topic, allowed_ids: set[str]) -> Question | None:
        statement = (raw.get("enunciado") or "").strip()
        answer = (raw.get("resposta") or "").strip()
        if not statement or not answer:
            return None
        qtype = raw.get("tipo", "dissertativa")
        difficulty = raw.get("dificuldade", "media")
        # Guarda só as fontes que realmente foram recuperadas (evita citação inventada)
        sources = [s for s in raw.get("fontes", []) if s in allowed_ids]
        return Question(
            topic=topic.name,
            statement=statement,
            qtype=qtype if qtype in VALID_TYPES else "dissertativa",
            difficulty=difficulty if difficulty in VALID_DIFFICULTIES else "media",
            options=list(raw.get("alternativas") or []),
            answer=answer,
            sources=sources,
        )

    def generate_questions(
        self, subject: str, topic: Topic, context: list[Chunk], count: int,
        difficulty: str, types: str, instructions: str, existing: list[str],
    ) -> list[Question]:
        data = self.llm.chat_json(
            prompts.QUESTIONS_SYSTEM,
            prompts.QUESTIONS_USER.format(
                subject=subject,
                topic=topic.name,
                topic_description=topic.description,
                count=count,
                difficulty=difficulty,
                types=types,
                instructions=instructions or "nenhuma",
                existing="\n".join(f"- {s[:150]}" for s in existing) or "nenhuma",
                context=self.format_context(context),
            ),
            task="questions",
        )
        allowed = {c.id for c in context}
        parsed = [self._parse_question(q, topic, allowed) for q in data.get("questoes", [])]
        return [q for q in parsed if q is not None][:count]

    # ------------------------------------------------------------ 4. revisar
    def review(self, question: Question) -> tuple[bool, str]:
        if not question.sources:
            return False, "A questão não cita nenhum trecho válido do material."
        cited = [c for c in (self.store.get(s) for s in question.sources) if c]
        data = self.llm.chat_json(
            prompts.REVIEW_SYSTEM,
            prompts.REVIEW_USER.format(
                tipo=question.qtype,
                dificuldade=question.difficulty,
                enunciado=question.statement,
                alternativas=question.options or "—",
                resposta=question.answer,
                context=self.format_context(cited),
            ),
            task="review",
            temperature=0.0,
        )
        approved = bool(data.get("aprovada"))
        feedback = "; ".join(data.get("problemas", [])) + (
            f" Sugestão: {data['sugestao']}" if data.get("sugestao") else ""
        )
        return approved, feedback.strip()

    # ------------------------------------------------------------ 5. corrigir
    def fix(self, subject: str, question: Question, feedback: str, context: list[Chunk]) -> Question | None:
        topic = Topic(question.topic, "")
        payload = {
            "enunciado": question.statement,
            "tipo": question.qtype,
            "dificuldade": question.difficulty,
            "alternativas": question.options,
            "resposta": question.answer,
            "fontes": question.sources,
        }
        data = self.llm.chat_json(
            prompts.FIX_SYSTEM,
            prompts.FIX_USER.format(
                subject=subject,
                topic=question.topic,
                question_json=json.dumps(payload, ensure_ascii=False, indent=2),
                feedback=feedback,
                context=self.format_context(context),
            ),
            task="fix",
        )
        items = data.get("questoes") or [data]
        return self._parse_question(items[0], topic, {c.id for c in context}) if items else None

    def review_and_fix(self, subject: str, question: Question, context: list[Chunk]) -> Question:
        current = question
        for attempt in range(self.settings.max_review_attempts + 1):
            current.attempts = attempt + 1
            approved, feedback = self.review(current)
            if approved:
                current.status = "aprovada"
                current.approved_first_try = attempt == 0
                return current
            current.review_notes.append(feedback)
            self.log(f"   ✗ reprovada (tentativa {attempt + 1}): {feedback[:140]}")
            if attempt == self.settings.max_review_attempts:
                break
            fixed = self.fix(subject, current, feedback, context)
            if fixed is None:
                break
            fixed.review_notes = current.review_notes
            current = fixed
        current.status = "descartada"
        return current

    # ------------------------------------------------------------ orquestração
    def run(
        self,
        subject: str,
        n_questions: int = 10,
        difficulty: str = "mista (fácil, média e difícil)",
        types: str = "dissertativa, multipla_escolha, calculo",
        instructions: str = "",
    ) -> ExerciseList:
        start = time.time()
        self._log = []
        self.log(f"📚 Material indexado: {len(self.store)} trechos")

        topics = self.extract_topics(subject)
        self.log("🧭 Tópicos identificados: " + ", ".join(t.name for t in topics))

        topics = topics[:n_questions]  # nunca mais tópicos do que questões
        approved: list[Question] = []
        discarded: list[Question] = []

        for topic, count in zip(topics, self._distribute(n_questions, len(topics))):
            hits = self.store.search(f"{topic.name}: {topic.description}", k=self.settings.top_k)
            context = [c for c, _ in hits]
            self.log(f"🔎 {topic.name}: {len(context)} trechos recuperados ({', '.join(c.id for c in context)})")

            existing = [q.statement for q in approved]
            questions = self.generate_questions(
                subject, topic, context, count, difficulty, types, instructions, existing
            )
            self.log(f"✍️  {topic.name}: {len(questions)} questões geradas")

            for q in questions:
                result = self.review_and_fix(subject, q, context)
                if result.status == "aprovada":
                    approved.append(result)
                    self.log(f"   ✓ aprovada: {result.statement[:80]}...")
                else:
                    discarded.append(result)
                    self.log(f"   🗑️ descartada: {result.statement[:80]}...")

        elapsed = time.time() - start
        self.log(f"✅ Fim: {len(approved)} aprovadas, {len(discarded)} descartadas em {elapsed:.1f}s")
        usage = self.llm.usage_summary() if hasattr(self.llm, "usage_summary") else {}
        return ExerciseList(subject, topics, approved, discarded, list(self._log), elapsed, usage)
