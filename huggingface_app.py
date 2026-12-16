"""Ponto de entrada do Hugging Face Space (plano gratuito, CPU).

O Space é um repositório separado no Hugging Face: crie o Space
(sdk: Gradio), suba os arquivos deste projeto e use `spaces/README.md`
como o README do Space — ele aponta para este arquivo via `app_file`.

A chave da Groq vai em **Settings → Secrets** do Space, como `GROQ_API_KEY`
(nunca no código nem no repositório). Sem ela, o chat explica o que falta
e as ferramentas offline continuam funcionando.
"""

from app.ui import CSS, THEME, build_ui

demo = build_ui()

if __name__ == "__main__":
    demo.launch(theme=THEME, css=CSS)
