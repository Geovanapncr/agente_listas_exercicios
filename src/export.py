from __future__ import annotations

import json
import string

from .agent import ExerciseList
from .vectorstore import VectorStore

DIFFICULTY_LABEL = {"facil": "Fácil", "media": "Média", "dificil": "Difícil"}
TYPE_LABEL = {"dissertativa": "Dissertativa", "multipla_escolha": "Múltipla escolha", "calculo": "Cálculo"}


def to_markdown(result: ExerciseList, store: VectorStore | None = None) -> str:
    lines = [f"# Lista de Exercícios — {result.subject}", ""]
    lines.append("**Tópicos:** " + ", ".join(t.name for t in result.topics))
    lines += ["", "---", ""]

    for i, q in enumerate(result.questions, 1):
        tag = f"{TYPE_LABEL.get(q.qtype, q.qtype)} · {DIFFICULTY_LABEL.get(q.difficulty, q.difficulty)}"
        lines.append(f"### Questão {i}  _({tag} · {q.topic})_")
        lines.append("")
        lines.append(q.statement)
        if q.options:
            lines.append("")
            for letter, opt in zip(string.ascii_lowercase, q.options):
                opt = opt.strip()
                # evita "a) a) texto" se o modelo já tiver colocado a letra
                if len(opt) > 2 and opt[0].lower() == letter and opt[1] in ").":
                    opt = opt[2:].strip()
                lines.append(f"{letter}) {opt}")
        lines.append("")

    lines += ["---", "", "## Gabarito", ""]
    for i, q in enumerate(result.questions, 1):
        lines.append(f"**Questão {i}.** {q.answer}")
        if store is not None:
            refs = [store.get(s).citation for s in q.sources if store.get(s)]
            if refs:
                lines.append(f"> 📎 Fonte: {'; '.join(refs)}")
        lines.append("")
    return "\n".join(lines)


def to_json(result: ExerciseList) -> str:
    return json.dumps(result.to_dict(), ensure_ascii=False, indent=2)
