"""Objetos compartilhados entre as páginas (criados uma vez por processo)."""

from __future__ import annotations

import base64

import streamlit as st

from yara.config import ASSETS_DIR, Settings, get_settings
from yara.services import tts
from yara.services.auth import Professor
from yara.services.embeddings import GeminiEmbedder
from yara.services.llm import LLMService
from yara.services.rag import IndiceBusca
from yara.services.speech import SpeechService
from yara.storage import Repositorio, criar_repositorio


def settings() -> Settings:
    return get_settings()


@st.cache_resource(show_spinner=False)
def repositorio() -> Repositorio:
    return criar_repositorio(get_settings())


@st.cache_resource(show_spinner=False)
def llm() -> LLMService:
    s = get_settings()
    return LLMService(s.groq_api_key, s.llm_model)


@st.cache_resource(show_spinner=False)
def stt() -> SpeechService:
    s = get_settings()
    return SpeechService(s.groq_api_key, s.stt_model)


@st.cache_resource(show_spinner=False)
def embedder() -> GeminiEmbedder | None:
    s = get_settings()
    return GeminiEmbedder(s.gemini_api_key, s.embedding_model, s.embedding_dim) if s.usa_embeddings else None


@st.cache_resource(show_spinner=False, ttl=900)
def indice_documentos() -> IndiceBusca:
    """Índice de busca em memória. É refeito após mudanças nos documentos ou a cada 15 min."""
    return IndiceBusca(repositorio().listar_trechos(), embedder())


def invalidar_indice() -> None:
    indice_documentos.clear()


@st.cache_data(show_spinner=False, max_entries=300)
def audio_fala(texto: str) -> bytes:
    """Voz neural da Yara para um texto (com cache para não gerar de novo)."""
    return tts.sintetizar(texto, get_settings().tts_voice)


@st.cache_data(show_spinner=False)
def logo_base64() -> str:
    caminho = ASSETS_DIR / "yara_icone.png"
    return base64.b64encode(caminho.read_bytes()).decode() if caminho.exists() else ""


# ------------------------------------------------------------------ sessão
def professor_logado() -> Professor | None:
    return st.session_state.get("professor")


def entrar(professor: Professor) -> None:
    st.session_state.professor = professor


def sair() -> None:
    st.session_state.pop("professor", None)


# ---------------------------------------------------------------- navegação
def registrar_paginas(paginas: dict) -> None:
    st.session_state["_paginas"] = paginas


def pagina(nome: str):
    return st.session_state["_paginas"][nome]
