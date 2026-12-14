"""Interface web simples com Streamlit.

Rode com:  streamlit run app.py
"""
import tempfile
from pathlib import Path

import streamlit as st

from src.export import to_json, to_markdown
from src.ingest import SUPPORTED_EXTENSIONS
from src.pipeline import generate_list

st.set_page_config(page_title="Gerador de Listas de Exercícios", page_icon="📝", layout="wide")
st.title("📝 Gerador de Listas de Exercícios")
st.caption("Envie os slides, apostilas e documentos da aula. O agente lê o material, gera as questões "
           "com gabarito e revisa cada uma contra as fontes.")

with st.sidebar:
    st.header("Configurações")
    subject = st.text_input("Matéria", placeholder="Ex.: Otimização Linear")
    n_questions = st.slider("Quantidade de questões", 3, 20, 8)
    difficulty = st.selectbox("Dificuldade", ["mista (fácil, média e difícil)", "facil", "media", "dificil"])
    types = st.multiselect(
        "Tipos de questão",
        ["dissertativa", "multipla_escolha", "calculo"],
        default=["dissertativa", "multipla_escolha", "calculo"],
    )
    instructions = st.text_area("Instruções extras (opcional)", placeholder="Ex.: foque em exercícios do método simplex")

files = st.file_uploader(
    "Material da aula",
    type=[ext.lstrip(".") for ext in sorted(SUPPORTED_EXTENSIONS)],
    accept_multiple_files=True,
)

if st.button("Gerar lista", type="primary", disabled=not (files and subject and types)):
    with tempfile.TemporaryDirectory() as tmp:
        paths = []
        for f in files:
            p = Path(tmp) / f.name
            p.write_bytes(f.getvalue())
            paths.append(p)

        with st.status("O agente está trabalhando...", expanded=True) as status:
            try:
                result, store = generate_list(
                    paths, subject=subject, n_questions=n_questions, on_log=st.write,
                    difficulty=difficulty, types=", ".join(types), instructions=instructions,
                )
                status.update(label="Lista pronta!", state="complete", expanded=False)
            except Exception as exc:  # mostra o erro na tela em vez de quebrar a página
                status.update(label="Algo deu errado", state="error")
                st.error(str(exc))
                st.stop()

        st.session_state["markdown"] = to_markdown(result, store)
        st.session_state["json"] = to_json(result)
        st.session_state["result"] = result

if "result" in st.session_state:
    result = st.session_state["result"]
    total = len(result.questions) + len(result.discarded)
    first_try = sum(q.approved_first_try for q in result.questions)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Questões aprovadas", len(result.questions))
    c2.metric("Descartadas pelo revisor", len(result.discarded))
    c3.metric("Aprovadas de primeira", f"{first_try}/{total}" if total else "—")
    c4.metric("Tempo", f"{result.elapsed_seconds:.0f}s")

    tab_list, tab_log, tab_discarded = st.tabs(["Lista", "Raciocínio do agente", "Descartadas"])
    with tab_list:
        st.markdown(st.session_state["markdown"])
        d1, d2 = st.columns(2)
        d1.download_button("Baixar Markdown", st.session_state["markdown"], "lista.md")
        d2.download_button("Baixar JSON", st.session_state["json"], "lista.json")
    with tab_log:
        st.code("\n".join(result.log), language=None)
        st.json(result.usage)
    with tab_discarded:
        if not result.discarded:
            st.write("Nenhuma questão foi descartada.")
        for q in result.discarded:
            st.markdown(f"**{q.statement}**")
            for note in q.review_notes:
                st.caption(f"Revisor: {note}")
