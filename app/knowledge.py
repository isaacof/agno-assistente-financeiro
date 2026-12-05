"""RAG: Knowledge + ChromaDB persistente + embeddings.

Embeddings padrão (grátis, sem chave): modelo local ONNX
``all-MiniLM-L6-v2`` (384 dimensões), via a função de embedding padrão do
ChromaDB. O modelo (~80 MB) é baixado uma única vez, na primeira ingestão,
e fica em cache no computador — depois disso tudo roda offline.
``EMBEDDINGS_PROVIDER=openai`` volta a usar ``OpenAIEmbedder``
(``text-embedding-3-small``) quando há ``OPENAI_API_KEY``.

ATENÇÃO ao trocar de provedor de embeddings: uma coleção ChromaDB criada
com 1536 dimensões (OpenAI) não aceita vetores de 384 dimensões (local) e
vice-versa. Ao trocar, apague a pasta ``data/chromadb/`` e ingira de novo.

Evolução do arquivo agent_finance_rag_3_195i.py da Clara, com correções:
- `chunck_strategy` (erro de digitação nos arquivos antigos) não existe:
  no Agno 3.3.0 o parâmetro correto do reader é `chunking_strategy`
  (PDFReader e MarkdownReader). Aqui usamos o chunking padrão do reader,
  que não exige embeddings extras em tempo de ingestão;
- ingestão idempotente via `skip_if_exists=True`;
- documentos de exemplo em Markdown (data/docs/), em vez de PDFs que não
  existem neste repositório;
- busca híbrida quando o ChromaDb instalado suportar `search_type`.
"""

from __future__ import annotations

import inspect
from dataclasses import dataclass, field
from typing import Any

from agno.knowledge.embedder.base import Embedder
from agno.knowledge.knowledge import Knowledge
from agno.knowledge.reader.markdown_reader import MarkdownReader
from agno.vectordb.chroma import ChromaDb
from agno.vectordb.search import SearchType

from app.config import Settings, get_settings


@dataclass
class LocalEmbedder(Embedder):
    """Embedder local e gratuito, sem chave e sem nuvem.

    Usa a função de embedding padrão do ChromaDB (ONNX MiniLM-L6-v2,
    384 dimensões). O modelo é baixado uma vez (~80 MB) na primeira
    chamada e fica em cache (``~/.cache/chroma/``); depois, tudo é local.

    Implementa a interface mínima que o Agno espera de um Embedder
    (``get_embedding`` + variantes assíncronas e com uso).
    """

    dimensions: int = 384
    _ef: Any = field(default=None, repr=False)

    def _get_ef(self):
        if self._ef is None:
            from chromadb.utils.embedding_functions import DefaultEmbeddingFunction

            self._ef = DefaultEmbeddingFunction()
        return self._ef

    def get_embedding(self, text: str) -> list[float]:
        return [float(v) for v in self._get_ef()([text])[0]]

    def get_embedding_and_usage(self, text: str):
        return self.get_embedding(text), None

    def get_embeddings(self, texts: list[str]) -> list[list[float]]:
        return [[float(v) for v in emb] for emb in self._get_ef()(texts)]

    async def async_get_embedding(self, text: str) -> list[float]:
        return self.get_embedding(text)

    async def async_get_embedding_and_usage(self, text: str):
        return self.get_embedding(text), None


def build_embedder(settings: Settings | None = None) -> Embedder:
    """Escolhe o embedder conforme EMBEDDINGS_PROVIDER (padrão: local)."""
    s = settings or get_settings()
    if s.embeddings_provider == "openai":
        if not s.openai_api_key:
            raise ValueError(
                "EMBEDDINGS_PROVIDER=openai exige OPENAI_API_KEY. "
                "Sem chave, use o padrão EMBEDDINGS_PROVIDER=local (grátis)."
            )
        from agno.knowledge.embedder.openai import OpenAIEmbedder

        return OpenAIEmbedder(id="text-embedding-3-small")
    if s.embeddings_provider not in ("local",):
        raise ValueError(
            f"EMBEDDINGS_PROVIDER inválido: {s.embeddings_provider!r}. "
            "Use 'local' (grátis) ou 'openai'."
        )
    return LocalEmbedder()


def build_knowledge(settings: Settings | None = None) -> Knowledge:
    """Cria o Knowledge com ChromaDB persistente e embeddings locais (padrão)."""
    s = settings or get_settings()
    s.ensure_data_dir()
    chroma_kwargs: dict = {
        "collection": s.knowledge_collection,
        "path": str(s.chroma_path),
        "embedder": build_embedder(s),
        "persistent_client": True,
    }
    # Busca híbrida, se o ChromaDb instalado suportar o parâmetro.
    if "search_type" in inspect.signature(ChromaDb).parameters:
        chroma_kwargs["search_type"] = SearchType.hybrid
    vector_db = ChromaDb(**chroma_kwargs)
    return Knowledge(vector_db=vector_db)


def ingest_docs(knowledge: Knowledge, settings: Settings | None = None) -> list[str]:
    """Ingere os documentos de exemplo (data/docs/). Idempotente.

    Retorna a lista de arquivos ingeridos. Com skip_if_exists=True, rodar
    duas vezes não duplica o conteúdo.
    """
    s = settings or get_settings()
    docs = sorted(s.docs_dir.glob("*.md"))
    if not docs:
        return []
    for doc in docs:
        empresa = "Petrobras" if "petrobras" in doc.name else "Vale"
        knowledge.insert(
            path=str(doc),
            reader=MarkdownReader(),
            metadata={"company": empresa, "sector": "Exemplo", "country": "Brazil"},
            skip_if_exists=True,
        )
    return [d.name for d in docs]


def search_knowledge(knowledge: Knowledge, query: str, num_documents: int = 5) -> list:
    """Busca no Knowledge e retorna os documentos mais relevantes.

    No Agno 3.3.0 a assinatura é search(query, max_results=...).
    """
    return knowledge.search(query, max_results=num_documents)
