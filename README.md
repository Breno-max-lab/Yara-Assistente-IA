# 🌿 Yara: Assistente de IA para Educação Ribeirinha

> Assistente educacional com voz, pensada para comunidades ribeirinhas da Amazônia.
> Projeto de pesquisa do **PET-IEG / Laboratório de Modelagem Computacional, UFOPA**.

## Contexto

Em muitas comunidades ribeirinhas o acesso a professores, materiais e internet é limitado. A Yara foi criada para apoiar alfabetização e aprendizagem com uma linguagem simples, acolhedora e ligada à realidade amazônica, usando voz para quem ainda não lê.

## Funcionalidades

- **Chat por voz e texto:** fala com o usuário (Whisper para transcrição, voz neural pt-BR para resposta).
- **Módulo de alfabetização:** atividades guiadas por som e imagem, com correção automática.
- **Módulo audiovisual:** curadoria de vídeos do YouTube com fichas pedagógicas geradas por IA.
- **Painel do professor:** gera planos de aula e materiais e exporta em `.docx`.
- **RAG sobre documentos:** responde com base em PDFs enviados (divisão em trechos com sobreposição e busca dos mais relevantes).

## Arquitetura

```
app.py (Streamlit)
└── src/
    ├── llm_engine.py      # cliente Groq, escolhe automaticamente um modelo disponível
    ├── speech_engine.py   # voz para texto (Whisper)
    ├── tts_engine.py      # texto para voz (edge-tts)
    ├── rag_engine.py      # extração de PDF, chunking e busca de contexto
    ├── video_curadoria.py # busca de vídeos e fichas pedagógicas
    ├── modules_ui.py      # módulos de alfabetização e audiovisual
    ├── professor_ui.py    # painel do professor e exportação .docx
    └── config.py          # modelos, voz e prompts
```

## Tecnologias

Python · Streamlit · Groq API (Llama 3) · Whisper · edge-tts · pypdf · python-docx · yt-dlp

## Como rodar localmente

```bash
git clone https://github.com/Breno-max-lab/Yara-Assistente-IA.git
cd Yara-Assistente-IA
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
echo "GROQ_API_KEY=sua_chave_aqui" > .env
streamlit run app.py
```

## Roadmap

- [ ] Modo 100% offline com modelo local (Ollama) para comunidades sem internet

## Publicações e apresentações

- Jornada Acadêmica da UFOPA
- InterPET 2026

## Autor

**Erik Breno** · [LinkedIn](https://www.linkedin.com/in/erik-breno) · PET-IEG / UFOPA
