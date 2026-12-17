# 🌿 Yara • Learning Assistant for the Amazon

[![Tests](https://github.com/erik-breno/Yara-Assistente-IA/actions/workflows/testes.yml/badge.svg)](https://github.com/erik-breno/Yara-Assistente-IA/actions/workflows/testes.yml)
[![MIT License](https://img.shields.io/badge/license-MIT-blue)](LICENSE)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?logo=streamlit&logoColor=white)

🇧🇷 [Leia em português](README.md)

Yara is a **voice and text** learning assistant built at **PET/UFOPA** (Federal University of Western Pará, Brazil) to support riverside communities, schools and outreach projects in the Amazon. It also runs **fully offline**, for places with no internet connection.

A research project of **PET-IEG and the Computational Modeling Lab (LabMC) at UFOPA**, presented at the UFOPA Academic Conference and at InterPET 2026.

**[▶️ Talk to Yara (online version)](https://yara-assistente.onrender.com)** (the interface is in Brazilian Portuguese)

> Hosted on Render's free plan: after a period without visitors, the first load can take up to a minute.

![A conversation with Yara in offline mode, with answers that cite their sources](docs/img/yara-conversa.jpg)

## Technical highlights

- **Hybrid RAG:** keyword search (BM25, accent- and plural-aware) combined with semantic search (Gemini embeddings). Answers cite the file and page they came from.
- **Offline mode (`YARA_MODO=offline`):** the same app runs with no internet, with Ollama (`qwen2.5:1.5b`), Whisper and Vosk on the device and Piper for speech. For health topics, Yara only shows reviewed answers or excerpts from official booklets, because small models invented dangerous advice in our tests.
- **Decisions backed by benchmarks:** model and speech-recognition comparisons with real recordings, in [`offline/benchmark`](offline/benchmark).
- **End-to-end voice:** Whisper for speech-to-text and a Brazilian Portuguese neural voice for answers.
- **Two storage backends behind one interface:** Supabase (PostgreSQL with row-level security, secret key kept on the server) or local files.
- **Teacher area with login** via Supabase Auth, with open sign-up disabled.
- **Quality:** pytest and ruff run on GitHub Actions on every push.

## Context

In many riverside communities, access to teachers, learning materials and the internet is limited. Yara supports literacy and learning with simple, welcoming language rooted in Amazonian life, and uses voice for people who cannot read yet.

## Features

| Area | For | What it does |
|---|---|---|
| 💬 **Talk to Yara** | Community | Text or voice chat with spoken answers, grounded in the project's booklets and citing the source. |
| 🗣️ **Voice literacy** | Children and beginners | A playful path with pictures, letters and sounds; the child says the word and earns stars. Includes a compatibility mode for Firefox and iPhone. |
| 🩺🌱🛶 **Videos** | Community | Health, environmental education and culture: videos with an audio summary and a tutor to answer questions. |
| 🎓 **Teacher area** | Educators (login) | Generates lesson plans, quizzes with answer keys, handouts and activities (exports to Word). Curates videos, manages documents and reviews answer ratings. |

![Voice literacy path](docs/img/yara-alfabetizacao.jpg)

## Offline mode

| Task | Online | Offline |
|---|---|---|
| Answering | Groq | Ollama (`qwen2.5:1.5b`) |
| Understanding sentences | Whisper | Whisper base, on the device |
| Understanding single words (literacy) | Whisper | Vosk, limited to the lesson's word list |
| Speaking | Edge-TTS | Piper (`pt_BR-faber`) |
| Storage | Supabase | `data/local` folder |

Setup, answer-safety rules and current limits: [`offline/README.md`](offline/README.md) (in Portuguese).

## Running locally

Requires **Python 3.11+**.

```bash
git clone https://github.com/erik-breno/Yara-Assistente-IA.git
cd Yara-Assistente-IA
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env    # set at least GROQ_API_KEY (free at https://console.groq.com/keys)
streamlit run app.py
```

Without Supabase, the app runs in **local mode** and stores data in `data/local/`. Supabase setup, deployment on Render and the full project structure are described in the [Portuguese README](README.md).

## Tests

```bash
pip install -r requirements-dev.txt
pytest -q
ruff check .
```

The tests need no API keys and also run on GitHub Actions on every push.

## Roadmap

- [x] Offline version for communities without internet (`YARA_MODO=offline`)
- [ ] Health content reviewed by a health professional before use in communities
- [ ] Tests on the target device (so far, only on laptops)

## License

Code released under the [MIT License](LICENSE).

## Author

**Erik Breno** · [LinkedIn](https://www.linkedin.com/in/erik-breno) · PET-IEG / UFOPA
