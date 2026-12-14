"""Testes da lógica do agente com um LLM falso (rodam sem chave da OpenAI e sem custo).

    pytest -q
"""
import re
import zlib
from pathlib import Path

import numpy as np

from evals.run_eval import compute_metrics
from src.config import Settings
from src.export import to_markdown
from src.ingest import load_documents, split_text
from src.pipeline import generate_list

EXAMPLE = Path(__file__).parent.parent / "exemplos" / "aula_programacao_linear.md"


class FakeLLM:
    """Imita o OpenAILLM: embeddings por bag-of-words e respostas JSON fixas por etapa."""

    def __init__(self, reject_first_review: bool = False, always_reject: bool = False):
        self.calls = []
        self.reject_first_review = reject_first_review
        self.always_reject = always_reject
        self._reviews = 0

    def embed(self, texts):
        vecs = np.zeros((len(texts), 256), dtype=np.float32)
        for i, t in enumerate(texts):
            for w in re.findall(r"\w+", t.lower()):
                vecs[i, zlib.crc32(w.encode()) % 256] += 1
        return vecs

    def chat_json(self, system, user, task="chat", temperature=None):
        self.calls.append(task)
        if task == "topics":
            return {"topicos": [
                {"nome": "Método gráfico", "descricao": "região factível e vértices"},
                {"nome": "Forma padrão", "descricao": "variáveis de folga"},
                {"nome": "Simplex", "descricao": "variável que entra e teste da razão"},
            ]}
        ids = re.findall(r"\[(C\d+)\]", user)
        if task in ("questions", "fix"):
            n = int(m.group(1)) if (m := re.search(r"Quantidade de questões: (\d+)", user)) else 1
            return {"questoes": [{
                "enunciado": f"Questão {task} {k} sobre o material",
                "tipo": "calculo",
                "dificuldade": "media",
                "alternativas": [],
                "resposta": "Resposta com resolução.",
                "fontes": ids[:2] + ["C999"],  # C999 não existe: deve ser filtrada
            } for k in range(n)]}
        if task == "review":
            self._reviews += 1
            if self.always_reject or (self.reject_first_review and self._reviews == 1):
                return {"aprovada": False, "problemas": ["gabarito incompleto"], "sugestao": "detalhar"}
            return {"aprovada": True, "problemas": []}
        raise AssertionError(task)


def test_split_text_respects_size_and_overlap():
    text = " ".join(f"palavra{i}" for i in range(500))
    pieces = split_text(text, size=300, overlap=50)
    assert len(pieces) > 1
    assert all(len(p) <= 300 for p in pieces)
    assert pieces[0][-20:].split()[-1] in pieces[1]  # há sobreposição


def test_load_documents_keeps_source():
    chunks = load_documents([EXAMPLE], chunk_size=800, chunk_overlap=100)
    assert chunks and all(c.source == EXAMPLE.name for c in chunks)
    assert len({c.id for c in chunks}) == len(chunks)


def test_full_run_generates_requested_questions_with_valid_sources():
    llm = FakeLLM()
    result, store = generate_list([EXAMPLE], "Otimização Linear", n_questions=5, llm=llm, settings=Settings())
    assert len(result.questions) == 5
    assert [t.name for t in result.topics] == ["Método gráfico", "Forma padrão", "Simplex"]
    for q in result.questions:
        assert q.status == "aprovada"
        assert "C999" not in q.sources and all(store.get(s) for s in q.sources)
    md = to_markdown(result, store)
    assert "## Gabarito" in md and "Fonte:" in md
    metrics = compute_metrics(result, store)
    assert metrics["citacoes_validas"] == 1.0 and metrics["cobertura_topicos"] == 1.0


def test_rejected_question_is_fixed():
    llm = FakeLLM(reject_first_review=True)
    result, _ = generate_list([EXAMPLE], "Otimização Linear", n_questions=3, llm=llm)
    assert "fix" in llm.calls
    assert len(result.questions) == 3
    assert sum(not q.approved_first_try for q in result.questions) == 1


def test_always_rejected_question_is_discarded():
    settings = Settings()
    settings.max_review_attempts = 1
    llm = FakeLLM(always_reject=True)
    result, _ = generate_list([EXAMPLE], "Otimização Linear", n_questions=2, llm=llm, settings=settings)
    assert result.questions == [] and len(result.discarded) == 2
    assert all(len(q.review_notes) == 2 for q in result.discarded)
