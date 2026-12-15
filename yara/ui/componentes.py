"""Pequenos componentes visuais reutilizados pelas páginas."""

from __future__ import annotations

import base64

import streamlit as st
import streamlit.components.v1 as components

from yara.seguranca import esc, js_string, youtube_id
from yara.services.tts import formato_audio
from yara.storage.models import Video

_ICONE_MODULO = {"saude": "🩺", "ambiental": "🌱", "cultura": "🛶"}


def botao_copiar(texto: str) -> None:
    """Botão 'Copiar' (roda dentro de um iframe, pois precisa da área de transferência)."""
    components.html(
        f"""
        <button id="b" style="background:transparent;border:none;color:#8E9297;cursor:pointer;
            font:12.5px Inter,sans-serif;padding:6px 8px;border-radius:8px;">📋 Copiar</button>
        <script>
          const texto = {js_string(texto)};
          const b = document.getElementById('b');
          b.onclick = async () => {{
            try {{ await navigator.clipboard.writeText(texto); b.innerText = '✅ Copiado!'; }}
            catch (e) {{ b.innerText = 'Não foi possível copiar'; }}
            setTimeout(() => b.innerText = '📋 Copiar', 1800);
          }};
        </script>
        """,
        height=34,
    )


def botao_audio(audio: bytes, rotulo_ouvir: str, rotulo_pausar: str = "⏸️ Pausar") -> None:
    """Botão redondo que toca/pausa um áudio já gerado."""
    if not audio:
        return
    dados = base64.b64encode(audio).decode()
    components.html(
        f"""
        <div style="display:flex;justify-content:center;">
        <audio id="a" src="data:{formato_audio(audio)};base64,{dados}" preload="auto"></audio>
        <button id="b" style="background:#16181B;color:#6EE7B7;border:1px solid #23262A;border-radius:999px;
            padding:8px 18px;font:500 13.5px Inter,sans-serif;cursor:pointer;">{esc(rotulo_ouvir)}</button>
        </div>
        <script>
          const a = document.getElementById('a'), b = document.getElementById('b');
          const ouvir = {js_string(rotulo_ouvir)}, pausar = {js_string(rotulo_pausar)};
          b.onclick = () => a.paused ? a.play() : a.pause();
          a.onplay = () => b.innerText = pausar;
          a.onpause = a.onended = () => b.innerText = ouvir;
        </script>
        """,
        height=44,
    )


def cartao_video(video: Video, ativo: bool) -> None:
    vid = youtube_id(video.video_url)
    capa = (
        f'<img src="https://img.youtube.com/vi/{vid}/hqdefault.jpg" alt="">'
        if vid
        else f'<div class="sem-capa">{_ICONE_MODULO.get(video.modulo, "🎬")}</div>'
    )
    meta = esc(video.categoria) + (f" • {esc(video.duracao)}" if video.duracao else "")
    st.markdown(
        f"""
        <div class="yara-card{' ativo' if ativo else ''}">
            {capa}
            <div class="yara-card-corpo">
                <div class="yara-card-meta">{meta}</div>
                <div class="yara-card-titulo">{esc(video.titulo)}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def pilulas(topicos: list[str]) -> None:
    if topicos:
        st.markdown("".join(f'<span class="yara-pilula">✓ {esc(t)}</span>' for t in topicos), unsafe_allow_html=True)


def banner(titulo: str, texto: str) -> None:
    st.markdown(f'<div class="yara-banner"><h2>{esc(titulo)}</h2><p>{esc(texto)}</p></div>', unsafe_allow_html=True)
