# 📝 Agente Gerador de Listas de Exercícios (RAG + LLM)

Um agente que recebe o material de uma aula (slides, apostilas, documentos) e gera uma
**lista de exercícios com gabarito**. Cada questão **cita a fonte** do material (arquivo e
página ou slide) e passa por uma **revisão automática** antes de entrar na lista.

> Feito em Python puro, sem framework de agentes, para deixar cada etapa explícita.

## Como funciona

```
 PDF / PPTX / DOCX / MD
          │
          ▼
 ┌──────────────────┐   texto + localização (página, slide, seção)
 │ 1. Ingestão      │──────────────────────────────────────────────┐
 └──────────────────┘                                              │
          │ chunks                                                 │
          ▼                                                        │
 ┌──────────────────┐                                              │
 │ 2. Indexação     │  embeddings OpenAI + busca por cosseno       │
 └──────────────────┘  (NumPy)                                     │
          │                                                        │
          ▼                       AGENTE                           │
 ┌─────────────────────────────────────────────────────────┐       │
 │ Planejar   → extrai os tópicos da aula                  │       │
 │ Recuperar  → busca os trechos de cada tópico (RAG)      │       │
 │ Gerar      → questões + gabarito + fontes [C7]          │       │
 │ Revisar    → um revisor confere a questão nas fontes    │       │
 │ Corrigir   → reescreve com o feedback (até N tentativas)│       │
 │              ou descarta                                │       │
 └─────────────────────────────────────────────────────────┘       │
          │                                                        │
          ▼                                                        │
  Lista (Markdown/JSON) + gabarito com citações ◄───────────────────┘
```

### Decisões de projeto

| Decisão | Por quê |
|---|---|
| Cada trecho guarda arquivo + página/slide | Permite citar a fonte de cada questão e facilita a conferência pelo professor |
| O agente **planeja** os tópicos antes de gerar | Distribui as questões por todo o conteúdo, e não só pelo começo do material |
| Fontes citadas são **validadas** contra os trechos recuperados | Uma citação inventada pelo modelo é descartada automaticamente |
| Etapa de **revisão** separada da geração (com temperatura 0) | Reduz alucinação: o gabarito precisa ser sustentado pelas fontes |
| Ciclo **revisar → corrigir** com limite de tentativas | Comportamento de agente com critério de parada, sem loop infinito |
| Saída em JSON (`response_format`) | Resposta estruturada e fácil de validar |
| Contagem de tokens **por etapa** + log de decisões | Observabilidade: mostra o custo e o que o agente fez |
| Base vetorial em NumPy | Suficiente para uma aula; a interface `add/search/get` permite trocar por Chroma ou pgvector |

## Como rodar

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate   |   Linux/Mac: source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env      # no Windows: copy .env.example .env
# coloque sua OPENAI_API_KEY no .env
```

**Interface web:**
```bash
streamlit run app.py
```

**Terminal:**
```bash
python cli.py exemplos/aula_programacao_linear.md --materia "Otimização Linear" -n 6
```

**Avaliação (métricas de qualidade):**
```bash
python -m evals.run_eval exemplos --materia "Otimização Linear" -n 6
```

**Testes** (usam um LLM falso, sem custo e sem chave):
```bash
pytest -q
```

## Métricas de avaliação

| Métrica | O que mede |
|---|---|
| `aprovacao_primeira_tentativa` | Qualidade da geração, antes de qualquer correção |
| `aprovacao_final` | Ganho do ciclo revisar → corrigir |
| `citacoes_validas` | % das questões aprovadas com fontes que existem de fato |
| `cobertura_topicos` | % dos tópicos da aula com pelo menos uma questão |
| `tipos` / `dificuldades` | Variedade da lista |
| `tokens` / `tempo_s` | Custo e latência |

## Estrutura

```
├── app.py               # interface Streamlit
├── cli.py               # uso pelo terminal
├── src/
│   ├── ingest.py        # leitura de PDF/PPTX/DOCX/MD + chunking
│   ├── vectorstore.py   # embeddings + busca por similaridade
│   ├── llm.py           # cliente OpenAI (JSON + contagem de tokens)
│   ├── prompts.py       # prompts de cada etapa
│   ├── agent.py         # planejar → recuperar → gerar → revisar → corrigir
│   ├── export.py        # Markdown e JSON
│   └── pipeline.py      # junta tudo
├── evals/run_eval.py    # métricas de qualidade
├── tests/               # testes com LLM falso
└── exemplos/            # material de exemplo
```

## Próximos passos

- Busca híbrida (BM25 + embeddings) e *reranking* dos trechos
- Ler fórmulas e imagens dos slides com um modelo multimodal
- Juiz independente (outro modelo) para a revisão
- Conjunto de avaliação com listas feitas por professores, para comparar com as geradas
- Exportar em PDF com LaTeX para as fórmulas
