"""Configuração central da Yara.

Os valores são lidos primeiro das variáveis de ambiente (ou de um arquivo
``.env``) e, se não existirem, dos *Secrets* do Streamlit
(``.streamlit/secrets.toml`` ou o painel do Streamlit Cloud / Render).
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
SEED_DIR = DATA_DIR / "seed"
ASSETS_DIR = ROOT_DIR / "assets"

MODULOS_VIDEO = ("saude", "ambiental", "cultura")


def _ler_segredo(nome: str, padrao: str = "") -> str:
    valor = os.getenv(nome)
    if valor:
        return valor.strip()
    try:
        import streamlit as st

        if nome in st.secrets:
            return str(st.secrets[nome]).strip()
    except Exception:
        # Sem secrets.toml (execução local ou testes): segue com o padrão.
        pass
    return padrao


@dataclass(frozen=True)
class Settings:
    groq_api_key: str = ""
    llm_model: str = ""
    stt_model: str = "whisper-large-v3-turbo"
    tts_voice: str = "pt-BR-FranciscaNeural"

    supabase_url: str = ""
    supabase_key: str = ""  # chave secreta (service_role) — fica só no servidor
    supabase_anon_key: str = ""  # chave pública, usada apenas no login
    supabase_bucket: str = "documentos"

    gemini_api_key: str = ""  # opcional: ativa a busca semântica (embeddings)
    embedding_model: str = "gemini-embedding-001"
    embedding_dim: int = 768

    professor_senha_hash: str = ""  # login no modo local (sem Supabase)
    local_data_dir: Path = field(default=DATA_DIR / "local")

    @property
    def usa_supabase(self) -> bool:
        return bool(self.supabase_url and self.supabase_key)

    @property
    def usa_embeddings(self) -> bool:
        return bool(self.gemini_api_key)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    pasta_local = _ler_segredo("YARA_DATA_DIR")
    return Settings(
        groq_api_key=_ler_segredo("GROQ_API_KEY"),
        llm_model=_ler_segredo("LLM_MODEL"),
        stt_model=_ler_segredo("STT_MODEL", "whisper-large-v3-turbo"),
        tts_voice=_ler_segredo("TTS_VOICE", "pt-BR-FranciscaNeural"),
        supabase_url=_ler_segredo("SUPABASE_URL"),
        supabase_key=_ler_segredo("SUPABASE_KEY"),
        supabase_anon_key=_ler_segredo("SUPABASE_ANON_KEY"),
        supabase_bucket=_ler_segredo("SUPABASE_BUCKET", "documentos"),
        gemini_api_key=_ler_segredo("GEMINI_API_KEY"),
        professor_senha_hash=_ler_segredo("PROFESSOR_SENHA_HASH"),
        local_data_dir=Path(pasta_local) if pasta_local else DATA_DIR / "local",
    )
