import argparse
import json
from collections import Counter
from pathlib import Path

from src.ingest import SUPPORTED_EXTENSIONS
from src.pipeline import generate_list


def compute_metrics(result, store) -> dict:
    approved, discarded = result.questions, result.discarded
    total = len(approved) + len(discarded)
    covered = {q.topic for q in approved}
    valid_citations = sum(1 for q in approved if q.sources and all(store.get(s) for s in q.sources))

    def ratio(a, b):
        return round(a / b, 3) if b else 0.0

    return {
        "questoes_geradas": total,
        "aprovadas": len(approved),
        "descartadas": len(discarded),
        "aprovacao_primeira_tentativa": ratio(sum(q.approved_first_try for q in approved), total),
        "aprovacao_final": ratio(len(approved), total),
        "citacoes_validas": ratio(valid_citations, len(approved)),
        "cobertura_topicos": ratio(len(covered), len(result.topics)),
        "tipos": dict(Counter(q.qtype for q in approved)),
        "dificuldades": dict(Counter(q.difficulty for q in approved)),
        "tempo_s": round(result.elapsed_seconds, 1),
        "tokens": {k: v for k, v in result.usage.items() if k != "por_etapa"},
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("pasta", help="Pasta com o material da aula")
    parser.add_argument("--materia", required=True)
    parser.add_argument("-n", "--questoes", type=int, default=8)
    args = parser.parse_args()

    paths = [p for p in Path(args.pasta).iterdir() if p.suffix.lower() in SUPPORTED_EXTENSIONS]
    result, store = generate_list(paths, subject=args.materia, n_questions=args.questoes)
    print(json.dumps(compute_metrics(result, store), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
