"""Ingestão dos documentos de exemplo no RAG.

Uso: python scripts/ingest.py        (ou: python -m app.main --ingest)
Precisa de OPENAI_API_KEY (embeddings). Idempotente (skip_if_exists).
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.knowledge import build_knowledge, ingest_docs  # noqa: E402
from app.main import cmd_ingest  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(cmd_ingest())
