import os
from dataclasses import dataclass, field

from dotenv import load_dotenv

load_dotenv()


@dataclass
class Settings:
    # Modelos da OpenAI (troque no .env se quiser outro)
    chat_model: str = field(default_factory=lambda: os.getenv("OPENAI_CHAT_MODEL", "gpt-4.1-mini"))
    embedding_model: str = field(
        default_factory=lambda: os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small")
    )

    # Chunking
    chunk_size: int = 1200       # caracteres por trecho
    chunk_overlap: int = 200     # sobreposição entre trechos vizinhos

    # Recuperação
    top_k: int = 6               # trechos recuperados por tópico

    # Agente
    max_topics: int = 6
    max_review_attempts: int = 2  # quantas vezes o agente tenta corrigir uma questão reprovada
    overview_chars: int = 12000   # quanto do material o agente "lê" para descobrir os tópicos
