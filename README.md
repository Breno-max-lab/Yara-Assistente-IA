# 🌿 Yara • Assistente Educacional da Amazônia

[![Testes](https://github.com/erik-breno/Yara-Assistente-IA/actions/workflows/testes.yml/badge.svg)](https://github.com/erik-breno/Yara-Assistente-IA/actions/workflows/testes.yml)
[![Licença MIT](https://img.shields.io/badge/licen%C3%A7a-MIT-blue)](LICENSE)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?logo=streamlit&logoColor=white)

🇺🇸 [Read in English](README.en.md)

A Yara é uma assistente virtual por **voz e texto**, criada pelo **PET/UFOPA**
para apoiar comunidades ribeirinhas, escolas e projetos de extensão da Amazônia.

Projeto de pesquisa do **PET-IEG / Laboratório de Modelagem Computacional, UFOPA**, apresentado na Jornada Acadêmica da UFOPA e no InterPET 2026.

**[▶️ Conversar com a Yara (versão online)](https://yara-assistente.onrender.com)**

> Hospedada no plano gratuito do Render: depois de um tempo sem visitas, a primeira abertura pode levar até 1 minuto.

![Conversa com a Yara no modo offline, com respostas que citam as fontes](docs/img/yara-conversa.jpg)

## Destaques técnicos

- **RAG híbrido:** busca por palavras (BM25, com tratamento de acentos e plurais) combinada com busca por significado (embeddings do Gemini); a resposta cita arquivo e página.
- **Versão offline (`YARA_MODO=offline`):** o mesmo app roda sem internet, com Ollama (`qwen2.5:1.5b`), Whisper e Vosk no aparelho e voz Piper. Em saúde, a Yara só mostra respostas prontas ou trechos das cartilhas, porque nos testes os modelos pequenos inventaram orientações perigosas.
- **Decisões baseadas em testes:** comparações de modelos e de reconhecimento de voz com gravações reais, em [`offline/benchmark`](offline/benchmark).
- **Voz de ponta a ponta:** transcrição com Whisper e resposta em voz neural pt-BR.
- **Duas formas de guardar dados com a mesma interface:** Supabase (PostgreSQL com RLS, chave secreta só no servidor) ou arquivos locais.
- **Área do professor com login** pelo Supabase Auth, sem cadastro aberto.
- **Qualidade:** testes com pytest e lint com ruff rodando no GitHub Actions a cada push.

## Contexto

Em muitas comunidades ribeirinhas o acesso a professores, materiais e internet é limitado. A Yara foi criada para apoiar alfabetização e aprendizagem com uma linguagem simples, acolhedora e ligada à realidade amazônica, usando voz para quem ainda não lê.

## Funcionalidades

| Área | Para quem | O que faz |
|---|---|---|
| 💬 **Conversar com a Yara** | Comunidade | Chat por texto ou voz, com respostas em áudio (voz neural Francisca) e baseadas nas cartilhas do projeto, citando a fonte. |
| 🗣️ **Alfabetização por voz** | Crianças e iniciantes | Trilha lúdica com figuras, letras e sons; a criança fala a palavra e ganha estrelas. Tem um *modo compatível* para Firefox e iPhone. |
| 🩺🌱🛶 **Vídeos** | Comunidade | Saúde, Educação Ambiental e Cultura: vídeos com resumo em áudio e uma tutora para tirar dúvidas. |
| 🎓 **Área do Professor** | Educadores (com login) | Gera planos de aula, provas com gabarito, apostilas e dinâmicas (exporta para Word). Faz a curadoria dos vídeos, cuida dos documentos e acompanha as avaliações das respostas. |


![Trilha de alfabetização por voz](docs/img/yara-alfabetizacao.jpg)

---

## 🚀 Rodando no seu computador

Requisitos: **Python 3.11+**.

```bash
git clone https://github.com/erik-breno/Yara-Assistente-IA.git
```

```bash
cd Yara-Assistente-IA
```

```bash
python -m venv .venv && source .venv/bin/activate
```

No Windows, use `.venv\Scripts\activate`.

```bash
pip install -r requirements.txt
```

```bash
cp .env.example .env
```

Edite o `.env` e preencha pelo menos a `GROQ_API_KEY`. Ela é gratuita e você cria em <https://console.groq.com/keys>.

```bash
streamlit run app.py
```

Sem Supabase, o app roda no **modo local**: os dados ficam na pasta `data/local/`.
Para entrar na Área do Professor nesse modo, gere uma senha:

```bash
python -m scripts.gerar_hash_senha
```

Copie a linha que aparece para o `.env`.

---

## 🗄️ Configurando o Supabase (dados permanentes)

Em hospedagens gratuitas como Render e Streamlit Cloud, **o disco é apagado a cada reinício**.
O Supabase guarda vídeos, documentos e avaliações de forma permanente e de graça.

1. Crie um projeto em <https://supabase.com>.
2. Abra **SQL Editor**, cole o conteúdo de [`supabase/schema.sql`](supabase/schema.sql) e clique em **Run**.
   Isso cria as tabelas e o bucket privado `documentos`.
3. Em **Project Settings → API Keys**, copie para o `.env`:
   - `SUPABASE_URL`: a URL do projeto;
   - `SUPABASE_KEY`: a chave **secreta** (*secret key*, começa com `sb_secret_`);
   - `SUPABASE_ANON_KEY`: a chave **pública** (*publishable key*, começa com `sb_publishable_`).
4. Carregue o catálogo inicial de vídeos:

   ```bash
   python -m scripts.popular_supabase
   ```

5. Crie o acesso de cada professor:
   - Em **Authentication → Users → Add user**, informe e-mail e senha.
   - Em **Authentication → Sign In / Providers**, desative *Allow new users to sign up*, para que ninguém crie conta sozinho.
   - Autorize o professor:

     ```bash
     python -m scripts.adicionar_professor professor@escola.br "Nome do Professor"
     ```

> 🔐 A chave secreta fica **só no servidor** e nunca vai para o navegador. Todas as tabelas
> têm RLS ligado e não têm políticas públicas, então a chave pública não lê nem altera nada sozinha.

---

## 📴 Versão offline

Com `YARA_MODO=offline`, a Yara funciona sem internet, com os motores rodando no próprio aparelho:

| Função | Online | Offline |
|---|---|---|
| Responder | Groq | Ollama (`qwen2.5:1.5b`) |
| Ouvir frases | Whisper | Whisper base, no aparelho |
| Ouvir palavras soltas (alfabetização) | Whisper | Vosk, com a lista de palavras da lição |
| Falar | Edge-TTS | Piper (`pt_BR-faber`) |
| Guardar dados | Supabase | pasta `data/local` |

Instalação, regras de segurança das respostas e limites atuais: [`offline/README.md`](offline/README.md).

---

## 🧠 Busca nos documentos (RAG)

Os documentos enviados pelo professor (PDF, TXT ou MD) são lidos **uma única vez**, no envio. O texto é
dividido em trechos e salvo no banco. A cada pergunta, a Yara combina duas buscas:

- **por palavras** (BM25, com acentos e plurais tratados): sempre ativa;
- **por significado** (embeddings do Gemini): ativa se você definir `GEMINI_API_KEY`.
  A chave é gratuita em <https://aistudio.google.com/apikey>.

Os melhores trechos vão para a IA, e a resposta mostra as **fontes** (arquivo e página).

> Configurou a `GEMINI_API_KEY` depois de já ter enviado documentos? Envie os documentos de novo,
> com o mesmo nome, para calcular os embeddings deles.

---

## 🎬 Curadoria de vídeos

- Os alunos só veem vídeos **publicados**.
- Vídeos encontrados pela busca automática no YouTube entram como **pendentes**. O professor
  assiste, ajusta o resumo e as perguntas e só então publica.
- O catálogo inicial (`data/seed/catalogo.json`) traz 10 vídeos do YouTube. Para trocar, editar ou retirar um vídeo,
  use a aba **🎬 Vídeos** da Área do Professor. Sem link, o item aparece como "vídeo em curadoria".

---

## ☁️ Deploy no Render

1. Crie um **Web Service** ligado a este repositório. Ou use o [`render.yaml`](render.yaml) como Blueprint.
2. Use estes comandos:
   - **Build:** `pip install -r requirements.txt`
   - **Start:** `streamlit run app.py --server.port $PORT --server.address 0.0.0.0`
3. Em **Environment**, adicione as mesmas variáveis do `.env`.

No Streamlit Community Cloud, coloque as variáveis em **Settings → Secrets**, no formato TOML.

---

## 🧪 Testes

```bash
pip install -r requirements-dev.txt
```

```bash
pytest -q
```

```bash
ruff check .
```

Os testes rodam sem nenhuma chave e também rodam automaticamente no GitHub Actions a cada push.

---

## 📁 Estrutura

```
app.py                     # ponto de entrada (navegação entre páginas)
yara/
  config.py                # leitura de chaves e configurações
  prompts.py               # instruções de comportamento da Yara
  alfabetizacao.py         # regras da trilha de alfabetização
  seguranca.py             # proteção contra HTML/JS malicioso, links do YouTube
  services/                # IA (Groq), voz, RAG, embeddings, login, vídeos, Word
  storage/                 # banco: Supabase ou arquivos locais (mesma interface)
  ui/                      # tema, componentes e páginas do Streamlit
data/seed/                 # catálogo inicial e trilha de alfabetização (editáveis)
supabase/schema.sql        # tabelas do banco
scripts/                   # utilitários de configuração
tests/                     # testes automatizados
```

Para mudar a trilha de alfabetização, edite `data/seed/trilha_alfabetizacao.json`.

---

## 🗺️ Roadmap

- [x] Versão offline para comunidades sem internet (`YARA_MODO=offline`)
- [ ] Revisão das fichas de saúde por um profissional antes do uso nas comunidades
- [ ] Testes no aparelho final (até agora, só em notebook)

## 📣 Publicações e apresentações

- Jornada Acadêmica da UFOPA
- InterPET 2026

## 📄 Licença

Código sob a [licença MIT](LICENSE).

## 👤 Autor

**Erik Breno** · [LinkedIn](https://www.linkedin.com/in/erik-breno) · PET-IEG / UFOPA
