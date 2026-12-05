# Assistente Financeiro Multiagente com Agno

Assistente financeiro em Python que explora o framework **Agno**: um `Team`
coordenador com 5 agentes especialistas, RAG sobre relatórios, SQLite
(histórico do Agno + carteira própria), Google Calendar e mensagens
(Slack + mensageiro offline local).

> Evolução dos 5 exercícios soltos da Clara (`agent_calendar`,
> `agent_finance_rag`, `agent_finance_RAG_MultiAgent`,
> `agent_finance_tool_bd`, `minha_tool`) — agora num único projeto
> arquitetado, testado e versionado. Os arquivos antigos tinham erros
> (ver "Correções de API" abaixo); aqui tudo foi verificado contra o
> **Agno 3.3.0 instalado**.

## Arquitetura

```mermaid
flowchart TD
    U[Usuário] --> T["Team 'Equipe Financeira'\napp/team.py — coordena e consolida"]
    T --> R["analista_relatorios\nRAG: Knowledge + ChromaDB"]
    T --> C["analista_cotacoes\nYFinanceTools + carteira SQLite"]
    T --> N["analista_noticias\nDuckDuckGoTools (+ Tavily)"]
    T --> A["agendador\nGoogleCalendarTools"]
    T --> M["mensageiro\nSlackTools + offline local"]
    R --> K["Knowledge\nChromaDB persistente\nembeddings text-embedding-3-small"]
    K --> D["data/docs/*.md\nrelatórios de EXEMPLO"]
    C --> P["PortfolioStore\nSQLite: holdings"]
    M --> O["OfflineMessenger\nSQLite: outbox"]
    T --> S["SqliteDb (Agno)\ndata/agents.db — sessões e histórico"]
```

### Roteamento do Team (`app/team.py`)

| Pedido | Especialista | Ferramentas |
| --- | --- | --- |
| Balanço, DRE, lucro, CAPEX, relatórios | `analista_relatorios` | RAG (`search_knowledge=True`) |
| Cotação, preço, variação, carteira | `analista_cotacoes` | `YFinanceTools`, carteira SQLite, `calcular_variacao_percentual` |
| Notícias de empresas | `analista_noticias` | `DuckDuckGoTools` (news), `TavilyTools` se houver chave |
| Agendar / remarcar / ver agenda | `agendador` | `GoogleCalendarTools` |
| Enviar resumo / aviso | `mensageiro` | `SlackTools` ou mensageiro offline |

## Estrutura do projeto

```
agno-assistente-financeiro/
├── app/
│   ├── config.py          # Settings (pydantic-settings, só env vars, sem segredos)
│   ├── db.py              # SqliteDb do Agno + carteira SQLAlchemy (holdings)
│   ├── knowledge.py       # RAG: Knowledge + ChromaDb + OpenAIEmbedder
│   ├── agents.py          # os 5 agentes especialistas
│   ├── team.py            # Team coordenador
│   ├── main.py            # CLI: --check / --ingest / --demo / --pergunta / --interativo
│   └── tools/
│       ├── custom.py      # celsius_para_fahrenheit, calcular_variacao_percentual, juros compostos
│       ├── portfolio.py   # tools da carteira (adicionar/listar/buscar/remover/valor)
│       ├── messaging.py   # OfflineMessenger (SQLite outbox) + funções p/ o Agno
│       └── calendar_tools.py  # GoogleCalendarTools com degradação graciosa
├── scripts/
│   ├── demo.py            # demo offline (sem LLM, sem chaves)
│   └── ingest.py          # ingestão dos docs de exemplo no RAG
├── data/docs/             # relatórios de EXEMPLO (dados fictícios, marcados como tal)
├── tests/                 # pytest, sem LLM e sem rede (18 testes)
├── pyproject.toml
├── Makefile
└── .env.example
```

## Como rodar

```bash
# 1. Criar o ambiente e instalar (Agno 3.3.0 pinado)
python3 -m venv .venv
.venv/bin/pip install -e ".[dev,google]"

# 2. Verificar sem gastar nenhuma chave (não chama o LLM)
.venv/bin/python -m app.main --check

# 3. Testes e demo offline (sem LLM, sem chaves)
.venv/bin/python -m pytest -q
.venv/bin/python scripts/demo.py        # ou: make demo

# 4. Configurar chaves e rodar de verdade
cp .env.example .env   # preencha as chaves (ver tabela abaixo)
.venv/bin/python -m app.main --ingest
.venv/bin/python -m app.main --pergunta "Qual foi o lucro líquido da Petrobras no relatório de exemplo?"
.venv/bin/python -m app.main --interativo
```

## O que precisa de chave/credencial

| Recurso | Variável / arquivo | Sem ele, o que acontece |
| --- | --- | --- |
| Modelo Groq (padrão) | `GROQ_API_KEY` | `--pergunta`/`--interativo` recusam e explicam; `--check`, testes e demo funcionam |
| Modelo OpenAI (alternativa) | `OPENAI_API_KEY` + `MODEL_PROVIDER=openai` | idem |
| RAG (embeddings) | `OPENAI_API_KEY` | `--ingest` recusa; agente de relatórios fica sem base |
| Notícias Tavily (opcional) | `TAVILY_API_KEY` | notícias usam só DuckDuckGo |
| Slack (opcional) | `SLACK_TOKEN` | mensageiro usa só o offline local |
| Google Calendar (opcional) | `credentials.json` (+ `token.json` gerado no 1º uso) | agente de agenda avisa que não está conectado e **não quebra** |

Nenhum segredo vai para o git: `.env`, `credentials.json`, `token.json`,
`*.db` e `data/chromadb/` estão no `.gitignore`.

## RAG

- `Knowledge` + `ChromaDb` persistente em `data/chromadb/`, coleção
  `empresas_relatorios`, embeddings `text-embedding-3-small`,
  busca híbrida (`SearchType.hybrid`) quando suportada.
- Ingestão idempotente: `python -m app.main --ingest`
  (`skip_if_exists=True` — rodar 2x não duplica).
- Documentos em `data/docs/`: relatórios de **exemplo, com números
  fictícios e aviso explícito** — não são resultados reais da Petrobras
  nem da Vale. Servem para testar o RAG sem depender de PDFs externos.

## Banco de dados

1. **Agno** — `SqliteDb` em `data/agents.db`, compartilhado por agentes e
   Team, com `add_history_to_context=True`, `num_history_runs=3` e memória
   agêntica (`enable_agentic_memory`, `update_memory_on_run`,
   `add_memories_to_context`, quando suportados pela versão instalada).
2. **Carteira própria** — SQLAlchemy em `data/portfolio.db`, tabela
   `holdings` (ticker, quantidade, preço médio), exposta como tools
   (`adicionar_posicao`, `listar_carteira`, `buscar_posicao`,
   `remover_posicao`, `valor_da_carteira`).
3. **Mensageiro offline** — SQLite em `data/messenger.db`, tabela `outbox`.

## Correções de API (arquivos antigos → Agno 3.3.0)

Tudo abaixo foi verificado por introspecção do pacote instalado
(`inspect.signature`), não por snippets da web:

| Nos arquivos antigos | Correto no Agno 3.3.0 |
| --- | --- |
| `PDFReader(chunck_strategy=...)` | `chunking_strategy` é o nome do parâmetro (e `chunck_strategy` nem existe) |
| `DuckDuckGoTools` com `duckduckgo-search` | precisa do pacote `ddgs` (`pip install ddgs`) |
| `SqliteDb` sem dependência extra | precisa de `greenlet` (`sqlalchemy[asyncio]`) |
| `OpenAIEmbedder` / `Groq` / `OpenAIChat` sem pacotes | precisam de `openai` e `groq` instalados |
| `GoogleCalendarTools` sem pacotes | precisa de `google-api-python-client`, `google-auth-httplib2`, `google-auth-oauthlib` |
| `SlackTools` sem pacote | precisa de `slack-sdk` |
| `SemanticChunking` sem pacote | precisa de `chonkie[semantic]` |
| `Knowledge.search(query, num_documents=...)` | assinatura é `search(query, max_results=...)` |
| Fuso `America/Bahia` no agente de agenda | corrigido para `America/Sao_Paulo` (fuso da Clara) |
| `from agno.team.team import Team` | continua válido, mas o canônico é `from agno.team import Team` |

Além disso, os kwargs de memória (`enable_agentic_memory` etc.) só são
passados se a classe instalada os aceitar (`app/agents.py::_memory_kwargs`),
para o código não quebrar numa próxima versão do Agno.

## Testes

```bash
.venv/bin/python -m pytest -q   # 18 testes, sem LLM e sem rede
```

Cobrem: tools customizadas, carteira SQLite (CRUD + valor total),
mensageiro offline (envio, limite, validação) e configuração
(padrões, ausência de chaves, segredos fora do relatório de status).

## Limitações conhecidas

- Sem `GROQ_API_KEY`/`OPENAI_API_KEY` não há chamada ao LLM: `--check`,
  testes e demo foram executados; perguntas ao vivo não foram testadas
  aqui e precisam da chave da Clara.
- Sem `OPENAI_API_KEY` não há ingestão nem busca no RAG (embeddings).
- O Google Calendar precisa do OAuth do Google Cloud (`credentials.json`);
  sem ele, o agente só explica a limitação.
- `YFinanceTools` e `DuckDuckGoTools` dependem de serviços externos
  (Yahoo Finance / DuckDuckGo) e podem falhar sem rede.
