"""Módulos audiovisuais (Saúde, Ambiental, Cultura): vídeos + tutora Yara."""

from __future__ import annotations

from dataclasses import dataclass

import streamlit as st

from yara.offline.respostas import decidir
from yara.seguranca import esc, youtube_id
from yara.services.llm import LLMError
from yara.services.speech import TranscricaoError
from yara.services.tts import formato_audio
from yara.storage.models import STATUS_PUBLICADO, Video
from yara.ui import contexto as ctx
from yara.ui.componentes import cartao_video, pilulas


@dataclass(frozen=True)
class InfoModulo:
    chave: str
    titulo: str
    icone: str
    subtitulo: str


MODULOS = {
    "saude": InfoModulo("saude", "Saúde e Bem-Estar", "🩺", "Prevenção de doenças, higiene da água e saúde comunitária."),
    "ambiental": InfoModulo("ambiental", "Educação Ambiental", "🌱", "Preservação da Amazônia, rios voadores e práticas sustentáveis."),
    "cultura": InfoModulo("cultura", "Cultura e História", "🛶", "Lendas amazônicas, folclore regional e memórias ribeirinhas."),
}


@st.cache_data(ttl=60, show_spinner=False)
def _videos_publicados(modulo: str) -> list[Video]:
    return ctx.repositorio().listar_videos(modulo=modulo, status=STATUS_PUBLICADO)


def limpar_cache_videos() -> None:
    _videos_publicados.clear()


def _responder_duvida(video: Video, pergunta: str) -> None:
    modo = "geral"
    if ctx.settings().offline:
        modo = "offline"
        decisao = decidir(pergunta, ctx.indice_documentos(), tema_saude=video.modulo == "saude")
        if decisao.texto:
            fontes = f"\n\n📚 Fonte: {decisao.fontes[0]}" if decisao.fontes else ""
            st.session_state[f"duvida_{video.id}"] = {"pergunta": pergunta, "resposta": decisao.texto + fontes, "audio": None}
            return
    contexto = (
        f"O usuário está estudando o vídeo educativo '{video.titulo}' (categoria: {video.categoria}). "
        f"Resumo: {video.descricao} Pontos principais: {', '.join(video.topicos_chave)}. "
        "Responda à dúvida de forma curta (até 2 parágrafos), ligada a esse tema."
    )
    try:
        with st.spinner("Yara está respondendo..."):
            resposta = ctx.llm().gerar([{"role": "user", "content": pergunta}], modo=modo, contexto_extra=contexto)
    except LLMError as erro:
        st.error(str(erro))
        return
    st.session_state[f"duvida_{video.id}"] = {"pergunta": pergunta, "resposta": resposta, "audio": None}


def _player(video: Video) -> None:
    identificador = youtube_id(video.video_url)
    if ctx.settings().offline and identificador:
        arquivo = ctx.settings().videos_dir / f"{identificador}.mp4"
        if arquivo.exists():
            st.video(str(arquivo))
        else:
            st.info("Este vídeo precisa de internet. Aqui você pode ouvir o resumo e conversar com a Yara.", icon="📴")
    elif identificador:
        st.video(video.video_url)
    else:
        st.markdown(
            '<div class="yara-sem-video"><div style="font-size:40px">🎬</div>'
            "<b>Vídeo em curadoria</b><span style='font-size:13px'>A equipe do PET está escolhendo "
            "uma animação para este tema. Enquanto isso, ouça o resumo e converse com a Yara!</span></div>",
            unsafe_allow_html=True,
        )


def _tutora(video: Video) -> None:
    st.markdown("#### 🌿 Converse com a Yara sobre este tema")
    sugestoes = video.perguntas_rapidas[:3]
    if sugestoes:
        colunas = st.columns(len(sugestoes))
        for i, (coluna, pergunta) in enumerate(zip(colunas, sugestoes, strict=True)):
            if coluna.button(f"💬 {pergunta}", key=f"sug_{video.id}_{i}", width="stretch"):
                _responder_duvida(video, pergunta)

    with st.form(key=f"form_duvida_{video.id}", clear_on_submit=True, border=False):
        col_txt, col_btn = st.columns([4, 1], vertical_alignment="bottom")
        texto = col_txt.text_input("Sua dúvida", placeholder="Escreva sua dúvida sobre este assunto...", label_visibility="collapsed")
        enviar = col_btn.form_submit_button("Perguntar", width="stretch")
    if enviar and texto.strip():
        _responder_duvida(video, texto.strip()[:1000])

    if ctx.stt().disponivel:
        gravacao = st.audio_input("🎙️ Ou pergunte por voz", key=f"mic_{video.id}")
        if gravacao is not None:
            assinatura = (len(gravacao.getvalue()), gravacao.file_id if hasattr(gravacao, "file_id") else "")
            if st.session_state.get(f"ultimo_audio_{video.id}") != assinatura:
                st.session_state[f"ultimo_audio_{video.id}"] = assinatura
                try:
                    with st.spinner("Ouvindo sua pergunta..."):
                        pergunta = ctx.stt().transcrever(gravacao.getvalue())
                    _responder_duvida(video, pergunta)
                except TranscricaoError as erro:
                    st.warning(str(erro))

    interacao = st.session_state.get(f"duvida_{video.id}")
    if interacao:
        with st.container(border=True):
            st.markdown(f"**Você perguntou:** {esc(interacao['pergunta'])}")
            st.markdown(interacao["resposta"])
            if interacao["audio"]:
                st.audio(interacao["audio"], format=formato_audio(interacao["audio"]), autoplay=True)
            elif st.button("🔊 Ouvir resposta", key=f"ouvir_duvida_{video.id}"):
                interacao["audio"] = ctx.audio_fala(interacao["resposta"])
                st.rerun()


def render(chave_modulo: str) -> None:
    info = MODULOS[chave_modulo]
    st.markdown(f"## {info.icone} {info.titulo}")
    st.caption(info.subtitulo)

    if ctx.professor_logado():
        st.page_link(ctx.pagina("professor"), label="Gerenciar vídeos deste módulo no Estúdio do Professor", icon="🛠️")

    videos = _videos_publicados(chave_modulo)
    if not videos:
        st.info("Ainda não há vídeos publicados neste módulo. A equipe do PET está preparando o conteúdo!")
        return

    categorias = ["Todos"] + sorted({v.categoria for v in videos})
    col_filtro, col_qtd = st.columns([2, 3], vertical_alignment="center")
    categoria = col_filtro.selectbox("Tema", categorias, key=f"filtro_{chave_modulo}", label_visibility="collapsed")
    col_qtd.caption(f"🎬 {len(videos)} conteúdos disponíveis")
    lista = videos if categoria == "Todos" else [v for v in videos if v.categoria == categoria]

    chave_ativo = f"video_ativo_{chave_modulo}"
    ids = [v.id for v in lista]
    if st.session_state.get(chave_ativo) not in ids:
        st.session_state[chave_ativo] = ids[0]
    atual = next(v for v in lista if v.id == st.session_state[chave_ativo])

    with st.container(border=True):
        col_player, col_info = st.columns([1.45, 1])
        with col_player:
            _player(atual)
        with col_info:
            selo = esc(atual.categoria) + (f" • ⏱️ {esc(atual.duracao)}" if atual.duracao else "")
            st.markdown(f'<span class="yara-selo-video">▶ {selo}</span>', unsafe_allow_html=True)
            st.markdown(f"### {esc(atual.titulo)}")
            st.write(atual.descricao)
            pilulas(atual.topicos_chave)
            if st.button("🔊 Ouvir resumo da Yara", key=f"resumo_{atual.id}", width="stretch"):
                with st.spinner("Preparando a voz..."):
                    audio = ctx.audio_fala(f"{atual.titulo}. {atual.descricao}")
                if audio:
                    st.audio(audio, format=formato_audio(audio), autoplay=True)
                else:
                    st.warning("A voz está indisponível no momento.")
        st.divider()
        _tutora(atual)

    if len(lista) > 1:
        st.markdown("### 🎬 Mais conteúdos deste módulo")
        colunas = st.columns(3)
        for i, video in enumerate(lista):
            with colunas[i % 3]:
                ativo = video.id == atual.id
                cartao_video(video, ativo)
                if st.button("✅ Assistindo agora" if ativo else "▶ Assistir", key=f"sel_{video.id}", width="stretch", disabled=ativo):
                    st.session_state[chave_ativo] = video.id
                    st.rerun()
