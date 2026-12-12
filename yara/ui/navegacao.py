"""Páginas do app e menu lateral."""

from __future__ import annotations

import streamlit as st

from yara.seguranca import esc
from yara.ui import contexto as ctx
from yara.ui.pages import alfabetizacao, chat, modulo_videos, professor


def _saude():
    modulo_videos.render("saude")


def _ambiental():
    modulo_videos.render("ambiental")


def _cultura():
    modulo_videos.render("cultura")


def paginas() -> dict[str, st.Page]:
    return {
        "chat": st.Page(chat.render, title="Conversar com a Yara", icon="💬", url_path="chat", default=True),
        "alfabetizacao": st.Page(alfabetizacao.render, title="Alfabetização por voz", icon="🗣️", url_path="alfabetizacao"),
        "saude": st.Page(_saude, title="Saúde e Bem-Estar", icon="🩺", url_path="saude"),
        "ambiental": st.Page(_ambiental, title="Educação Ambiental", icon="🌱", url_path="ambiental"),
        "cultura": st.Page(_cultura, title="Cultura e História", icon="🛶", url_path="cultura"),
        "professor": st.Page(professor.render, title="Área do Professor", icon="🎓", url_path="professor"),
    }


def menu_lateral(pags: dict[str, st.Page]) -> None:
    with st.sidebar:
        logo = ctx.logo_base64()
        imagem = f'<img src="data:image/png;base64,{logo}" alt="">' if logo else "🌿"
        st.markdown(
            f"""<div class="yara-marca"><div class="yara-marca-esq">{imagem}
            <span class="yara-marca-titulo">Yara</span></div><span class="yara-selo">PET • UFOPA</span></div>""",
            unsafe_allow_html=True,
        )
        if st.button("📝  Nova conversa", width="stretch"):
            chat.nova_conversa()
            st.switch_page(pags["chat"])

        st.page_link(pags["chat"])
        st.page_link(pags["alfabetizacao"])
        st.markdown('<div class="yara-rotulo-secao">Aprender com vídeos</div>', unsafe_allow_html=True)
        for chave in ("saude", "ambiental", "cultura"):
            st.page_link(pags[chave])

        st.markdown('<div class="yara-rotulo-secao">Educadores</div>', unsafe_allow_html=True)
        prof = ctx.professor_logado()
        st.page_link(pags["professor"], label="Estúdio do Professor" if prof else "Área do Professor")

        st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)
        st.toggle("🔊 Falar respostas automaticamente", key="falar_auto")

        nome = prof.nome if prof else "Comunidade"
        detalhe = "Professor(a) conectado(a)" if prof else "Acesso livre"
        st.markdown(
            f"""<div class="yara-perfil"><div class="yara-avatar">{esc(nome[:1].upper())}</div>
            <div><div class="yara-perfil-nome">{esc(nome)}</div><div class="yara-perfil-info">{esc(detalhe)}</div></div></div>""",
            unsafe_allow_html=True,
        )
        if prof and st.button("Sair da conta", width="stretch"):
            ctx.sair()
            st.switch_page(pags["chat"])
