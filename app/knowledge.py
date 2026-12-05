"""RAG: Knowledge + ChromaDB persistente + embeddings OpenAI.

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

from agno.knowledge.embedder.openai import OpenAIEmbedder
from agno.knowledge.knowledge import Knowledge
from agno.knowledge.reader.markdown_reader import MarkdownReader
from agno.vectordb.chroma import ChromaDb
from agno.vectordb.search import SearchType

from app.config import Settings, get_settings


def build_knowledge(settings: Settings | None = None) -> Knowledge:
    """Cria o Knowledge com ChromaDB persistente e embeddings OpenAI."""
    s = settings or get_settings()
    s.ensure_data_dir()
    chroma_kwargs: dict = {
        "collection": s.knowledge_collection,
        "path": str(s.chroma_path),
        "embedder": OpenAIEmbedder(id="text-embedding-3-small"),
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
