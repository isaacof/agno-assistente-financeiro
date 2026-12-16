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

## Usar de graça (R$ 0)

O projeto foi desenhado para custar **zero**: nada aqui exige cartão nem
assinatura. O que é grátis, o que não é, e o limite honesto de cada um:

| Recurso | Opção grátis (padrão) | Limite honesto |
| --- | --- | --- |
| LLM — chat com a equipe | Groq, plano gratuito (`GROQ_API_KEY`) | Limite medido nesta conta (dez/2026): **100 requisições/dia por modelo** (e ~8.000 tokens/min). O limite é **por modelo**: se o `gpt-oss-20b` esgotar, troque `MODEL_ID` para `openai/gpt-oss-120b` e reinicie a UI — a cota é separada. A UI avisa quando a cota acaba e quando ela reinicia. |
| LLM — 100% local | Ollama (`MODEL_PROVIDER=ollama`, modelo `llama3.1:8b`) | Precisa instalar o Ollama, baixar o modelo (~4,7 GB) e ter RAM/CPU; responde mais devagar que a nuvem e não usa a internet. |
| RAG — embeddings | Modelo ONNX local `all-MiniLM-L6-v2` (384 dimensões) | Download único de ~80 MB na primeira ingestão; depois, tudo offline. |
| Interface web | Gradio local (`python -m app.ui`) ou Hugging Face Spaces (CPU gratuito) | O Space gratuito **dorme quando fica sem uso** e demora alguns segundos para acordar. |
| Site de demonstração | GitHub Pages (grátis) | **Site estático: não roda o agente Python.** É só a vitrine + demo de cálculos offline (abaixo). |
| Cotações e notícias | YFinance (cotações) e Tavily (notícias, grátis com chave) | Dependem dos serviços externos. Sem `TAVILY_API_KEY`, o agente de notícias cai para o DuckDuckGo. |
| Agenda e Slack | Google Calendar e Slack (contas gratuitas) | Opcionais; sem eles, o projeto degrada com elegância. |

**Não precisa mais de chave paga da OpenAI:** a OpenAI virou opcional
(modelo alternativo e embeddings alternativos). Com o padrão, o único
cadastro necessário é a chave **gratuita** da Groq — e mesmo ela é
dispensável se você usar o Ollama local.

### Rodar localmente (PC)

```bash
python3 -m venv .venv
.venv/bin/pip install -e ".[dev,google,web]"   # web = interface Gradio
cp .env.example .env        # coloque só a GROQ_API_KEY (grátis)
.venv/bin/python -m app.main --check
.venv/bin/python -m app.main --ingest   # RAG local, sem chave da OpenAI
.venv/bin/python -m app.main --pergunta "Qual foi o lucro líquido da Petrobras no relatório de exemplo?"
```

**Windows (PowerShell/CMD):** os caminhos do venv são outros
(`.venv\Scripts\` em vez de `.venv/bin/`):

```powershell
python -m venv .venv
.venv\Scripts\pip install -e ".[dev,google,web]"
Copy-Item .env.example .env        # coloque só a GROQ_API_KEY (grátis)
.venv\Scripts\python -m app.main --check
.venv\Scripts\python -m app.main --ingest
.venv\Scripts\python -m app.main --pergunta "Qual foi o lucro líquido da Petrobras no relatório de exemplo?"
```

O projeto foi validado em **Python 3.12**. Em 3.14, dependências como
`onnxruntime` podem não ter wheel — nesse caso use 3.12/3.13.

### Interface web local (celular e PC na mesma rede)

```bash
.venv/bin/pip install -e ".[web]"
.venv/bin/python -m app.ui        # ou: make ui — abre em http://localhost:7860
```

A UI tem barra lateral com o status e quatro abas: **Conversar** (chat
com streaming e memória), **Carteira** (totais, tabela e adicionar/remover),
**Mercado** (cotações da B3 via Yahoo Finance) e **Status e RAG**. O chat
mantém o contexto até você clicar em **Nova conversa**; recarregar a página
também começa uma conversa nova. Sem `GROQ_API_KEY`, o chat explica o que
falta e carteira/mercado continuam funcionando.

**Por padrão a UI escuta só em localhost (127.0.0.1)** — ninguém na rede
alcança a UI. Para abrir no celular na mesma rede Wi-Fi, defina no `.env`
as três linhas (senha obrigatória para expor na rede):

```bash
GRADIO_SERVER_NAME=0.0.0.0
GRADIO_USER=clara
GRADIO_PASSWORD=<redacted>
```

Depois abra no celular o IP do PC com a porta 7860
(`http://<IP-do-PC>:7860`) e entre com o usuário e a senha. Sem senha, a
UI recusa subir em `0.0.0.0`.

### Hugging Face Spaces (grátis, para usar do celular e do PC)

1. Crie uma conta gratuita em https://huggingface.co e um Space em
   https://huggingface.co/new-space (SDK **Gradio**, hardware **CPU basic — gratuito**).
2. Suba os arquivos deste repositório para o Space. Dá para enviar os
   arquivos pela página do Space (Files → Add file) ou conectar o
   repositório GitHub nas configurações do Space.
3. **Passo obrigatório:** o Space só sabe o que rodar pelo `README.md`
   dele — e a configuração (SDK Gradio, `app_file: huggingface_app.py`)
   está no arquivo `spaces/README.md` deste repositório. Abra o README
   do Space para editar e **substitua o conteúdo inteiro pelo conteúdo
   de `spaces/README.md`**. Só conectar o repositório GitHub **não**
   configura o Space, porque o `README.md` da raiz do repositório não
   tem essa configuração.
4. Em **Settings → Secrets** do Space, adicione `GROQ_API_KEY` com a chave
   gratuita da Groq. **Nunca** coloque a chave no código nem no repositório.
5. O Space sobe sozinho e dá um link (`https://huggingface.co/spaces/<você>/<space>`)
   que abre no celular e no PC.

Limites do plano gratuito: o Space dorme após um tempo sem uso (acorda em
alguns segundos no próximo acesso) e a CPU gratuita é modesta — o chat
responde, mas sem a velocidade de um servidor pago. As dependências do
Space estão em `requirements.txt` (espelho do `pyproject.toml`, sem os
extras `google`/`ollama` — no Space a agenda fica em modo degradado).

### GitHub Pages (grátis, site de demonstração)

O site em `docs/` (vitrine + demo interativa de cálculos, 100% estático,
sem backend e sem chaves) é publicado pelo GitHub Pages:

1. No repositório, vá em **Settings → Pages**.
2. Em **Build and deployment → Source**, escolha **Deploy from a branch**.
3. Em **Branch**, escolha **main** e a pasta **/docs**. Salve.
4. O site fica em `https://isaacof.github.io/agno-assistente-financeiro/`.

Lembrete importante: o Pages **não executa Python** — ele só serve o site
estático. O agente ao vivo mora no Hugging Face Space (ou na UI local).
O link do Space no site está marcado como "em breve": depois de criar o
Space, troque o texto em `docs/index.html` pela URL dele.

## Arquitetura

```mermaid
flowchart TD
    U[Usuário] --> T["Team 'Equipe Financeira'\napp/team.py — coordena e consolida"]
    T --> R["analista_relatorios\nRAG: Knowledge + ChromaDB"]
    T --> C["analista_cotacoes\nYFinanceTools + carteira SQLite"]
    T --> N["analista_noticias\nDuckDuckGoTools (+ Tavily)"]
    T --> A["agendador\nGoogleCalendarTools"]
    T --> M["mensageiro\nSlackTools + offline local"]
    R --> K["Knowledge\nChromaDB persistente\nembeddings locais ONNX\nall-MiniLM-L6-v2"]
    K --> D["data/docs/*.md\nrelatórios de EXEMPLO"]
    C --> P["PortfolioStore\nSQLite: holdings"]
    M --> O["OfflineMessenger\nSQLite: outbox"]
    T --> S["SqliteDb (Agno)\ndata/agents.db — sessões e histórico"]
```

### Roteamento do Team (`app/team.py`)

| Pedido | Especialista | Ferramentas |
| --- | --- | --- |
| Balanço, DRE, lucro, CAPEX, relatórios | `analista_relatorios` | RAG (`search_knowledge=True`) |
| Cotação, preço, variação, carteira (listar/valor) | `analista_cotacoes` | `cotacao_completa`, `YFinanceB3Tools`, `calcular_variacao_percentual`, `listar_carteira`, `valor_da_carteira` |
| Notícias de empresas | `analista_noticias` | `TavilyTools` se houver `TAVILY_API_KEY`; senão `DuckDuckGoTools` (news) |
| Agendar / remarcar / ver agenda | `agendador` | `GoogleCalendarTools` |
| Enviar resumo / aviso | `mensageiro` | `SlackTools` ou mensageiro offline |

`cotacao_completa` e `YFinanceB3Tools` normalizam o ticker da B3 para o
formato do Yahoo Finance (`PETR4` → `PETR4.SA`) e devolvem preço,
fechamento anterior e variação em uma única chamada. Sem essa
normalização, o Yahoo respondia 404 e o agente dizia que não tinha a
cotação — mesmo com a internet funcionando.

## Estrutura do projeto

```
agno-assistente-financeiro/
├── app/
│   ├── config.py          # Settings (pydantic-settings, só env vars, sem segredos)
│   ├── db.py              # SqliteDb do Agno + carteira SQLAlchemy (holdings)
│   ├── knowledge.py       # RAG: Knowledge + ChromaDb + embeddings locais (ou OpenAI)
│   ├── agents.py          # os 5 agentes especialistas (Groq/OpenAI/Ollama)
│   ├── team.py            # Team coordenador
│   ├── main.py            # CLI: --check / --ingest / --demo / --pergunta / --interativo
│   ├── ui.py              # interface web Gradio (chat + carteira + mercado + status)
│   └── tools/
│       ├── custom.py      # celsius_para_fahrenheit, calcular_variacao_percentual, juros compostos
│       ├── portfolio.py   # tools da carteira (adicionar/listar/buscar/remover/valor)
│       ├── messaging.py   # OfflineMessenger (SQLite outbox) + funções p/ o Agno
│       └── calendar_tools.py  # GoogleCalendarTools com degradação graciosa
├── scripts/
│   ├── demo.py            # demo offline (sem LLM, sem chaves)
│   └── ingest.py          # ingestão dos docs de exemplo no RAG
├── docs/                  # site estático (GitHub Pages): vitrine + demo offline em JS
├── spaces/
│   └── README.md          # README do Hugging Face Space (frontmatter Gradio)
├── huggingface_app.py     # entrada do Hugging Face Space (app_file)
├── requirements.txt       # dependências do Space (espelho do pyproject.toml)
├── data/docs/             # relatórios de EXEMPLO (dados fictícios, marcados como tal)
├── tests/                 # pytest, sem LLM e sem rede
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

# 4. Configurar chaves e rodar de verdade (só a Groq gratuita, ou Ollama local)
cp .env.example .env   # preencha a GROQ_API_KEY gratuita (ver tabela abaixo)
.venv/bin/python -m app.main --ingest   # RAG local — não precisa de chave da OpenAI
.venv/bin/python -m app.main --pergunta "Qual foi o lucro líquido da Petrobras no relatório de exemplo?"
.venv/bin/python -m app.main --interativo

# 5. Interface web (opcional, grátis)
.venv/bin/pip install -e ".[web]"
.venv/bin/python -m app.ui   # ou: make ui — http://localhost:7860
```

## O que precisa de chave/credencial

| Recurso | Variável / arquivo | Sem ele, o que acontece |
| --- | --- | --- |
| Modelo Groq (padrão, **grátis**) | `GROQ_API_KEY` | `--pergunta`/`--interativo` e o chat da UI recusam e explicam; `--check`, testes e demo funcionam |
| Modelo Ollama (local, **grátis**) | `MODEL_PROVIDER=ollama` + Ollama instalado + `ollama pull llama3.1:8b` | sem o servidor Ollama rodando, o chat falha com erro explicando o que falta |
| Modelo OpenAI (alternativa, **pago**) | `OPENAI_API_KEY` + `MODEL_PROVIDER=openai` | idem |
| RAG (embeddings) | **nada — local por padrão** (`EMBEDDINGS_PROVIDER=local`) | `--ingest` funciona sem chave; só o modo `openai` exige `OPENAI_API_KEY` |
| Notícias Tavily (opcional) | `TAVILY_API_KEY` | com chave, o agente de notícias usa só Tavily; sem chave, DuckDuckGo |
| Slack (opcional) | `SLACK_TOKEN` | mensageiro usa só o offline local |
| Google Calendar (opcional) | `credentials.json` (+ `token.json` gerado no 1º uso) | agente de agenda avisa que não está conectado e **não quebra** |

Nenhum segredo vai para o git: `.env`, `credentials.json`, `token.json`,
`*.db` e `data/chromadb/` estão no `.gitignore`.

## RAG

- `Knowledge` + `ChromaDb` persistente em `data/chromadb/`, coleção
  `empresas_relatorios`, **embeddings locais por padrão** (ONNX
  `all-MiniLM-L6-v2`, 384 dimensões, grátis, sem chave), busca híbrida
  (`SearchType.hybrid`) quando suportada.
- Para usar embeddings da OpenAI em vez dos locais (pago):
  `EMBEDDINGS_PROVIDER=openai` + `OPENAI_API_KEY`.
- **Ao trocar o provedor de embeddings, apague `data/chromadb/` e ingira
  de novo**: uma coleção criada com 1536 dimensões (OpenAI) não aceita
  vetores de 384 (local) e vice-versa.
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
   `holdings` (ticker, quantidade, preço médio). As tools de leitura
   (`listar_carteira`, `buscar_posicao`, `valor_da_carteira`) estão no
   agente de cotações; as de escrita (`adicionar_posicao`,
   `remover_posicao`) ficam na aba **Ferramentas offline** da UI e nos
   testes, para o chat não alterar posições por engano.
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

## Interface web (Gradio)

`app/ui.py` — barra lateral + 4 abas, em pt-BR:

1. **Conversar** — chat com o Team, com streaming token a token e memória
   da conversa (o Gradio mostra o histórico; o Agno guarda o contexto no
   SQLite). A sessão é por aba do navegador; **Nova conversa** zera o
   contexto. Precisa de LLM (Groq gratuito ou Ollama local); sem ele, a
   aba explica o que falta.
2. **Carteira** — totais (investido, posições, ticket médio), tabela de
   posições e formulários para adicionar/remover. 100% local, sem chave
   e sem rede.
3. **Mercado** — cotações da B3 em lote via Yahoo Finance (yfinance), com
   variação do dia. Aceita B3 (`PETR4`) e EUA (`AAPL`); depende de rede.
4. **Status e RAG** — o que está configurado e o botão de ingestão dos
   documentos de exemplo (embeddings locais, grátis).

Os cálculos offline (Celsius→Fahrenheit, variação % e juros compostos)
continuam disponíveis em `app/tools/custom.py` e nos testes.

```bash
.venv/bin/pip install -e ".[web]"
.venv/bin/python -m app.ui   # http://localhost:7860
```

Para publicar a mesma UI de graça, veja "Hugging Face Spaces" na seção
"Usar de graça (R$ 0)".

## Site estático (GitHub Pages)

`docs/` — vitrine do projeto + demo interativa em JavaScript puro
(as mesmas contas de `scripts/demo.py`), sem build, sem backend e sem
chaves. Ative em **Settings → Pages** (branch `main`, pasta `/docs`) —
ver o passo a passo na seção "Usar de graça (R$ 0)".

## Testes

```bash
.venv/bin/python -m pytest -q   # sem LLM e sem rede (o embedder local usa o modelo em cache)
```

Cobrem: tools customizadas, carteira SQLite (CRUD + valor total),
mensageiro offline (envio, limite, validação), configuração
(padrões, ausência de chaves, segredos fora do relatório de status),
modo grátis (embedder local 384 dimensões, RAG local de verdade,
Ollama sem pacote, funções offline da UI).

## Limitações conhecidas

- Sem `GROQ_API_KEY`/`OPENAI_API_KEY` e sem Ollama local não há chamada
  ao LLM: `--check`, testes e demo foram executados; perguntas ao vivo
  não foram testadas aqui e precisam da chave gratuita da Groq (ou do
  Ollama). O plano gratuito da Groq tem limites de uso (ver console).
- O RAG local baixa o modelo de embeddings (~80 MB) uma única vez na
  primeira ingestão — precisa de internet nessa hora; depois, é offline.
- O Google Calendar precisa do OAuth do Google Cloud (`credentials.json`);
  sem ele, o agente só explica a limitação.
- `YFinanceTools` e `DuckDuckGoTools` dependem de serviços externos
  (Yahoo Finance / DuckDuckGo) e podem falhar sem rede.
- O GitHub Pages serve só o site estático (`docs/`): ele **não executa**
  o agente Python. O agente ao vivo mora no Hugging Face Space (CPU
  gratuito, que dorme quando fica sem uso) ou na UI local.
- O Ollama local não foi testado aqui (não há servidor Ollama neste
  ambiente): o código usa o `Ollama` do Agno 3.3.0, verificado no pacote
  instalado, e falha com mensagem clara se o pacote `ollama` ou o
  servidor estiverem ausentes.
