"""Página principal: conversa com a Yara por texto ou voz."""

from __future__ import annotations

import uuid

import streamlit as st

from yara.offline.respostas import AVISO_SEM_APOIO, decidir
from yara.prompts import INSTRUCAO_CONTEXTO_OFFLINE
from yara.services.llm import LLMError
from yara.services.rag import fontes_unicas, montar_contexto
from yara.services.speech import TranscricaoError
from yara.services.tts import formato_audio
from yara.storage.models import Feedback
from yara.ui import contexto as ctx
from yara.ui.componentes import botao_audio, botao_copiar

LIMITE_PERGUNTAS_SESSAO = 120

TEXTO_APRESENTACAO = (
    "Olá! Eu sou a Yara, sua assistente virtual da Amazônia. "
    "No menu ao lado você pode conversar comigo, treinar leitura na escolinha de voz "
    "e assistir vídeos sobre saúde, meio ambiente e cultura. "
    "Para perguntar, escreva ou toque no microfone na barra abaixo."
)


def nova_conversa() -> None:
    st.session_state.mensagens = []
    st.session_state.conversa_id = uuid.uuid4().hex[:8]


def _garantir_estado() -> None:
    if "mensagens" not in st.session_state:
        nova_conversa()
    st.session_state.setdefault("perguntas_feitas", 0)


def _registrar_feedback(indice: int) -> None:
    chave = f"fb_{st.session_state.conversa_id}_{indice}"
    nota = st.session_state.get(chave)
    mensagens = st.session_state.mensagens
    if nota is None or indice >= len(mensagens) or indice == 0:
        return
    try:
        ctx.repositorio().registrar_feedback(
            Feedback(pergunta=mensagens[indice - 1]["content"], resposta=mensagens[indice]["content"], nota=int(nota))
        )
        st.toast("Obrigada pela avaliação! 💚")
    except Exception:
        st.toast("Não consegui salvar a avaliação agora.")


def _barra_acoes(indice: int, msg: dict) -> None:
    col_ouvir, col_fb, col_copiar = st.columns([1.3, 1.1, 3], vertical_alignment="center")
    with col_ouvir:
        if msg.get("audio"):
            st.audio(msg["audio"], format=formato_audio(msg["audio"]), autoplay=msg.pop("tocar", False))
        elif st.button("🔊 Ouvir", key=f"ouvir_{st.session_state.conversa_id}_{indice}"):
            with st.spinner("Preparando a voz..."):
                msg["audio"] = ctx.audio_fala(msg["content"])
            if msg["audio"]:
                msg["tocar"] = True
                st.rerun()
            st.warning("A voz está indisponível no momento.")
    with col_fb:
        st.feedback(
            "thumbs",
            key=f"fb_{st.session_state.conversa_id}_{indice}",
            on_change=_registrar_feedback,
            args=(indice,),
        )
    with col_copiar:
        botao_copiar(msg["content"])


def _obter_pergunta(entrada) -> str | None:
    if entrada is None:
        return None
    if isinstance(entrada, str):
        return entrada.strip() or None
    audio = getattr(entrada, "audio", None)
    if audio is not None:
        try:
            with st.spinner("Ouvindo sua pergunta..."):
                return ctx.stt().transcrever(audio.getvalue())
        except TranscricaoError as erro:
            st.error(str(erro))
            return None
    texto = getattr(entrada, "text", None)
    return texto.strip() if texto and texto.strip() else None


def _responder(pergunta: str) -> None:
    mensagens = st.session_state.mensagens
    mensagens.append({"role": "user", "content": pergunta})
    with st.chat_message("user"):
        st.markdown(pergunta)

    with st.chat_message("assistant"):
        resultados = []
        extras = {}
        pronta = ""
        offline = ctx.settings().offline
        if offline:
            anterior = mensagens[-2] if len(mensagens) > 1 else {}
            texto_saude = anterior["content"] if anterior.get("saude") else ""
            decisao = decidir(pergunta, ctx.indice_documentos(), anterior=texto_saude)
            pronta, resultados = decisao.texto, list(decisao.resultados)
            extras = {"saude": decisao.saude}
            if resultados:
                extras["originais"] = [r.trecho.texto for r in resultados]
            if decisao.fontes:
                extras["fontes"] = list(decisao.fontes)
        else:
            try:
                resultados = ctx.indice_documentos().buscar(pergunta)
            except Exception:
                pass  # sem documentos ou erro no índice: responde sem contexto extra
        try:
            if pronta:
                st.markdown(pronta)
                resposta = pronta
            else:
                if offline:
                    modo, apoio = "offline", montar_contexto(resultados, INSTRUCAO_CONTEXTO_OFFLINE)
                else:
                    modo, apoio = "geral", montar_contexto(resultados)
                resposta = st.write_stream(ctx.llm().gerar_stream(mensagens, modo=modo, contexto_extra=apoio))
        except LLMError as erro:
            mensagens.pop()  # a pergunta pode ser enviada de novo
            st.error(str(erro))
            return

    if not isinstance(resposta, str) or not resposta.strip():
        mensagens.pop()
        st.warning("A Yara não conseguiu responder agora. Tente perguntar de outro jeito.")
        return

    if offline and not pronta and not resultados:
        resposta = f"{resposta.strip()}\n\n{AVISO_SEM_APOIO}"
    nova = {"role": "assistant", "content": resposta.strip(), "fontes": fontes_unicas(resultados), **extras}
    if st.session_state.get("falar_auto"):
        nova["audio"] = ctx.audio_fala(nova["content"])
        nova["tocar"] = bool(nova["audio"])
    mensagens.append(nova)
    st.session_state.perguntas_feitas += 1
    st.rerun()


def render() -> None:
    _garantir_estado()
    st.markdown('<div class="yara-pagina-chat"></div>', unsafe_allow_html=True)
    mensagens = st.session_state.mensagens

    if not mensagens:
        logo = ctx.logo_base64()
        imagem = f'<img src="data:image/png;base64,{logo}" alt="Yara">' if logo else '<div style="font-size:3.5rem">🌿</div>'
        st.markdown(
            f"""<div class="yara-hero">{imagem}<h1>Olá! Eu sou a Yara</h1>
            <p>Sua assistente virtual da Amazônia. Pergunte digitando ou toque no microfone na barra abaixo.</p></div>""",
            unsafe_allow_html=True,
        )
        botao_audio(ctx.audio_fala(TEXTO_APRESENTACAO), "🔊 Ouvir apresentação da Yara")
        if not ctx.llm().disponivel:
            st.info("Modo de demonstração: configure GROQ_API_KEY para a Yara responder.", icon="ℹ️")

    for indice, msg in enumerate(mensagens):
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg["role"] == "assistant":
                if msg.get("fontes"):
                    st.caption("📚 Fontes: " + " · ".join(msg["fontes"]))
                if msg.get("originais"):
                    with st.expander("📖 Ver o texto original (a IA do aparelho pode errar ao resumir)"):
                        for texto in msg["originais"]:
                            st.markdown(texto)
                _barra_acoes(indice, msg)

    bloqueado = st.session_state.perguntas_feitas >= LIMITE_PERGUNTAS_SESSAO
    entrada = st.chat_input(
        "Limite de perguntas desta sessão atingido. Recarregue a página." if bloqueado else "Pergunte à Yara...",
        accept_audio=ctx.stt().disponivel,
        audio_sample_rate=16000,
        disabled=bloqueado,
    )
    pergunta = _obter_pergunta(entrada)
    if pergunta:
        _responder(pergunta[:2000])
