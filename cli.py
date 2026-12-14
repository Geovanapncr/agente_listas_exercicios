"""Uso pelo terminal.

Exemplo:
    python cli.py exemplos/aula_programacao_linear.md --materia "Otimização Linear" -n 6
"""
import argparse
from pathlib import Path

from src.export import to_json, to_markdown
from src.pipeline import generate_list


def main() -> None:
    parser = argparse.ArgumentParser(description="Gera uma lista de exercícios a partir do material da aula.")
    parser.add_argument("arquivos", nargs="+", help="PDF, PPTX, DOCX, TXT ou MD")
    parser.add_argument("--materia", required=True, help="Nome da matéria")
    parser.add_argument("-n", "--questoes", type=int, default=10, help="Quantidade de questões")
    parser.add_argument("--dificuldade", default="mista (fácil, média e difícil)")
    parser.add_argument("--tipos", default="dissertativa, multipla_escolha, calculo")
    parser.add_argument("--instrucoes", default="", help="Instruções extras para o agente")
    parser.add_argument("--saida", default="saida", help="Pasta onde salvar os resultados")
    args = parser.parse_args()

    result, store = generate_list(
        args.arquivos,
        subject=args.materia,
        n_questions=args.questoes,
        on_log=print,
        difficulty=args.dificuldade,
        types=args.tipos,
        instructions=args.instrucoes,
    )

    out = Path(args.saida)
    out.mkdir(parents=True, exist_ok=True)
    (out / "lista.md").write_text(to_markdown(result, store), encoding="utf-8")
    (out / "lista.json").write_text(to_json(result), encoding="utf-8")
    print(f"\nArquivos salvos em {out.resolve()}")
    print(f"Tokens: {result.usage.get('tokens_entrada', 0)} entrada / {result.usage.get('tokens_saida', 0)} saída")


if __name__ == "__main__":
    main()
