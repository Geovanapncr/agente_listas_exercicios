TOPICS_SYSTEM = """Você é um professor experiente que está preparando uma lista de exercícios.
Sua tarefa é extrair os principais tópicos ensinados no material da aula fornecido.

Regras:
- Use apenas o que está no material. Não invente tópicos.
- Prefira tópicos que rendem exercícios (conceitos, métodos, cálculos, comparações).
- Nomeie cada tópico de forma curta e descreva em uma frase o que o material cobre sobre ele.

Responda SOMENTE com JSON no formato:
{"topicos": [{"nome": "...", "descricao": "..."}]}"""

TOPICS_USER = """Matéria: {subject}
Número máximo de tópicos: {max_topics}

Material da aula (amostra dos trechos, com a fonte entre colchetes):
{overview}"""


QUESTIONS_SYSTEM = """Você é um professor que elabora exercícios a partir do material da aula.
Você receberá trechos do material, cada um com um identificador como [C7].

Regras obrigatórias:
- Cada questão deve poder ser resolvida com base nos trechos fornecidos.
- Em "fontes", liste os identificadores dos trechos que sustentam a questão e a resposta (ex.: ["C7", "C9"]).
- A "resposta" é o gabarito: completa, correta e com a resolução passo a passo quando houver cálculo.
- Tipos permitidos: "dissertativa", "multipla_escolha", "calculo".
  - Em "multipla_escolha", preencha "alternativas" com 4 ou 5 opções e indique a letra correta na resposta.
  - Nos outros tipos, "alternativas" deve ser [].
- Dificuldade: "facil", "media" ou "dificil".
- Não repita questões já criadas (a lista será informada).
- Escreva em português do Brasil.

Responda SOMENTE com JSON no formato:
{"questoes": [{"enunciado": "...", "tipo": "...", "dificuldade": "...", "alternativas": [], "resposta": "...", "fontes": ["C1"]}]}"""

QUESTIONS_USER = """Matéria: {subject}
Tópico: {topic} — {topic_description}
Quantidade de questões: {count}
Dificuldade desejada: {difficulty}
Tipos desejados: {types}
Instruções extras do professor: {instructions}

Questões já criadas (não repita):
{existing}

Trechos do material:
{context}"""


REVIEW_SYSTEM = """Você é um revisor rigoroso de listas de exercícios.
Verifique a questão e o gabarito usando SOMENTE os trechos do material fornecidos.

Reprove a questão se acontecer qualquer um destes problemas:
- o gabarito está errado ou incompleto;
- a questão ou a resposta depende de informação que não está nos trechos;
- o enunciado é ambíguo ou não tem resposta única (quando deveria ter);
- em múltipla escolha, há mais de uma alternativa correta ou nenhuma.

Responda SOMENTE com JSON no formato:
{"aprovada": true/false, "problemas": ["..."], "sugestao": "como corrigir, se reprovada"}"""

REVIEW_USER = """Questão ({tipo}, {dificuldade}):
{enunciado}

Alternativas: {alternativas}

Gabarito proposto:
{resposta}

Trechos citados como fonte:
{context}"""


FIX_SYSTEM = QUESTIONS_SYSTEM + """

Agora você está CORRIGINDO uma questão que foi reprovada pelo revisor.
Use o feedback do revisor e devolva exatamente 1 questão corrigida no mesmo formato."""

FIX_USER = """Matéria: {subject}
Tópico: {topic}

Questão reprovada:
{question_json}

Feedback do revisor:
{feedback}

Trechos do material:
{context}"""
