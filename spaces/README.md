---
title: Assistente Financeiro Multiagente
emoji: 💰
colorFrom: green
colorTo: teal
sdk: gradio
sdk_version: 6.33.0
app_file: huggingface_app.py
pinned: false
license: mit
short_description: Equipe de 5 agentes Agno (RAG, cotações, notícias, agenda, mensagens) — grátis por padrão
---

# 💰 Assistente Financeiro Multiagente

Equipe de 5 agentes [Agno](https://docs.agno.com) (relatórios com RAG,
cotações, notícias, agenda e mensagens) — **grátis por padrão**: Groq no
plano gratuito ou Ollama local, embeddings locais e ferramentas offline.

Código-fonte: https://github.com/isaacof/agno-assistente-financeiro

## Como este Space foi criado

1. Crie um Space em https://huggingface.co/new-space (SDK **Gradio**,
   hardware **CPU basic — gratuito**).
2. Suba os arquivos do repositório para o Space (pela página do Space,
   Files → Add file, ou conectando o repositório GitHub).
3. **Passo obrigatório:** o Space só sabe o que rodar pelo `README.md`
   dele — e a configuração está no bloco no topo **deste arquivo**
   (SDK Gradio, `app_file: huggingface_app.py`). Se você conectou o
   repositório GitHub, o `README.md` da raiz do repositório não tem
   essa configuração: abra o README do Space para editar e cole o
   conteúdo deste arquivo (`spaces/README.md`).
4. Em **Settings → Secrets**, adicione `GROQ_API_KEY` com a chave
   gratuita da Groq (console.groq.com). **Nunca** coloque a chave no código.
5. Sem a chave, o chat explica o que falta e as ferramentas offline
   continuam funcionando.

> O plano gratuito do Space (CPU) **dorme quando fica sem uso** e pode
> demorar alguns segundos para acordar. É uma limitação do plano gratuito,
> não um erro do projeto.
