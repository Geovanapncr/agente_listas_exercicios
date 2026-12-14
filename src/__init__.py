"""Agente RAG que gera listas de exercícios a partir de material de aula."""
from .agent import ExerciseAgent, ExerciseList, Question, Topic
from .config import Settings
from .ingest import Chunk, load_documents
from .vectorstore import VectorStore

__all__ = [
    "ExerciseAgent", "ExerciseList", "Question", "Topic",
    "Settings", "Chunk", "load_documents", "VectorStore",
]
