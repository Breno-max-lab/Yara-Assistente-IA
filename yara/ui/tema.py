"""Identidade visual: favicon e CSS global (tema escuro inspirado no Gemini)."""

from __future__ import annotations

import streamlit as st

from yara.config import ASSETS_DIR


@st.cache_resource(show_spinner=False)
def favicon():
    """Recorta o símbolo da logo (removendo o fundo preto) para usar como ícone da aba."""
    caminho = ASSETS_DIR / "yara_icone.png"
    if not caminho.exists():
        return "🌿"
    try:
        from PIL import Image, ImageChops

        img = Image.open(caminho).convert("RGBA")
        # Torna transparentes os pixels quase pretos do fundo
        visivel = img.convert("RGB").point(lambda v: 255 if v >= 18 else 0).convert("L")
        visivel = visivel.point(lambda v: 255 if v > 0 else 0)
        limpa = img.copy()
        limpa.putalpha(ImageChops.multiply(img.getchannel("A"), visivel))
        caixa = limpa.getbbox()
        if not caixa:
            return img
        simbolo = limpa.crop(caixa)
        lado = max(simbolo.size)
        margem = int(lado * 0.06)
        tela = Image.new("RGBA", (lado + 2 * margem,) * 2, (0, 0, 0, 0))
        tela.paste(simbolo, ((tela.width - simbolo.width) // 2, (tela.height - simbolo.height) // 2), simbolo)
        return tela.resize((256, 256), Image.Resampling.LANCZOS)
    except Exception:
        return "🌿"


CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

.stApp { background-color: #0D0F11; color: #E3E5E8; }
html, body, p, h1, h2, h3, h4, label, input, textarea, button {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
}

/* Sem esmaecer a tela enquanto a Yara processa */
[data-stale="true"], .element-container, div[data-testid="stVerticalBlock"], div[data-testid="stChatMessage"] {
    opacity: 1 !important; transition: none !important;
}

header[data-testid="stHeader"] { background: transparent !important; }
[data-testid="stToolbarActions"], [data-testid="stDecoration"], [data-testid="stStatusWidget"],
div[class*="viewerBadge"], #MainMenu, footer { display: none !important; }

/* ------------------------------------------------------------ barra lateral */
section[data-testid="stSidebar"] {
    background-color: #131517 !important;
    border-right: 1px solid #1E2023;
}
section[data-testid="stSidebar"] > div:first-child { padding-top: 0.75rem !important; }

.yara-marca { display: flex; align-items: center; justify-content: space-between; padding: 0.2rem 0.4rem 0.9rem 0.4rem; }
.yara-marca-esq { display: flex; align-items: center; gap: 10px; }
.yara-marca-esq img { width: 26px; height: 26px; border-radius: 6px; }
.yara-marca-titulo { font-size: 1.18rem; font-weight: 600; color: #E3E5E8; }
.yara-selo { font-size: 0.7rem; color: #8E9297; background: #1C1F22; padding: 2px 7px; border-radius: 6px; font-weight: 500; }

section[data-testid="stSidebar"] a[data-testid="stPageLink-NavLink"] {
    border-radius: 18px; padding: 0.35rem 0.6rem; margin-bottom: 1px;
}
/* Nomes longos quebram a linha em vez de serem cortados */
section[data-testid="stSidebar"] a[data-testid="stPageLink-NavLink"] :is(span, div, p) {
    white-space: normal !important; overflow: visible !important; text-overflow: clip !important;
}
section[data-testid="stSidebar"] a[data-testid="stPageLink-NavLink"] p { font-size: 0.92rem; line-height: 1.3; }
section[data-testid="stSidebar"] a[data-testid="stPageLink-NavLink"]:hover { background-color: #1E2023; }

.yara-rotulo-secao { font-size: 0.76rem; font-weight: 600; color: #8E9297; padding: 1.1rem 0.9rem 0.3rem 0.9rem; }

.yara-perfil { display: flex; align-items: center; gap: 10px; padding: 0.55rem 0.75rem; border-radius: 12px; background-color: #191B1E; margin-top: 0.6rem; }
.yara-avatar {
    width: 30px; height: 30px; border-radius: 50%;
    background: linear-gradient(135deg, #10B981 0%, #047857 100%);
    color: #FFF; font-weight: 700; font-size: 0.85rem; display: flex; align-items: center; justify-content: center;
}
.yara-perfil-nome { font-size: 0.85rem; font-weight: 600; color: #E3E5E8; line-height: 1.2; }
.yara-perfil-info { font-size: 0.72rem; color: #8E9297; }

/* --------------------------------------------------------- área principal */
.block-container { max-width: 980px !important; padding-top: 2.6rem !important; padding-bottom: 6.5rem !important; }
.block-container:has(.yara-pagina-chat) { max-width: 760px !important; }
[data-testid="stHeaderActionElements"] { display: none !important; }

.yara-hero { text-align: center; padding: 2.2rem 1rem 1.2rem 1rem; animation: aparecer 0.4s ease-out; }
.yara-hero img { width: 78px; height: 78px; border-radius: 22px; margin-bottom: 1rem; box-shadow: 0 8px 28px rgba(16,185,129,.22); }
.yara-hero h1 {
    font-size: 2.2rem; font-weight: 600; margin-bottom: 0.4rem;
    background: linear-gradient(90deg, #FFFFFF 0%, #6EE7B7 100%);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
}
.yara-hero p { color: #8E9297; font-size: 1.02rem; max-width: 500px; margin: 0 auto; }

/* Mensagens: sem avatares; pergunta em balão à direita */
div[data-testid="stChatMessageAvatarUser"], div[data-testid="stChatMessageAvatarAssistant"] { display: none !important; }
div[data-testid="stChatMessage"] { background-color: transparent !important; padding: 0.45rem 0 !important; gap: 0 !important; }
div[data-testid="stChatMessage"]:has(div[data-testid="stChatMessageAvatarUser"]) {
    background-color: #1E2125 !important; border: 1px solid #2A2E33 !important;
    border-radius: 22px 22px 6px 22px !important; padding: 0.65rem 1.15rem !important;
    margin-left: auto !important; width: fit-content !important; max-width: 78% !important;
}
div[data-testid="stChatMessage"]:has(div[data-testid="stChatMessageAvatarUser"]) p { margin: 0 !important; color: #F8FAFC !important; }
/* O Streamlit usa margem negativa aqui, o que cortava o balão */
div[data-testid="stChatMessage"]:has(div[data-testid="stChatMessageAvatarUser"]) div[data-testid="stMarkdownContainer"] { margin-bottom: 0 !important; }

/* Barra de entrada */
div[data-testid="stBottom"], div[data-testid="stBottom"] > div { background-color: #0D0F11 !important; }
div[data-testid="stChatInput"] {
    background-color: #16181B !important; border: 1px solid #2A2E33 !important;
    border-radius: 26px !important; box-shadow: 0 6px 24px rgba(0,0,0,.35) !important;
}
div[data-testid="stChatInput"]:focus-within { border-color: #10B981 !important; }

/* Cartões de vídeo */
.yara-card { background: #111827; border: 1px solid #1F2937; border-radius: 14px; overflow: hidden; margin-bottom: 8px; }
.yara-card.ativo { border-color: #10B981; }
.yara-card img, .yara-card .sem-capa { width: 100%; height: 135px; object-fit: cover; display: block; }
.yara-card .sem-capa { display: flex; align-items: center; justify-content: center; font-size: 42px; background: #0F1A17; }
.yara-card-corpo { padding: 12px; }
.yara-card-meta { font-size: 11.5px; color: #34D399; font-weight: 600; margin-bottom: 4px; }
.yara-card-titulo { font-size: 14.5px; font-weight: 700; color: #F8FAFC; line-height: 1.3; min-height: 38px; }
.yara-pilula { display: inline-block; background: #1E293B; color: #CBD5E1; padding: 4px 10px; border-radius: 8px; font-size: 12px; margin: 0 6px 6px 0; }
.yara-selo-video {
    display: inline-block; background: rgba(16,185,129,.16); color: #6EE7B7; border: 1px solid rgba(16,185,129,.35);
    padding: 3px 12px; border-radius: 999px; font-size: 12px; font-weight: 600; margin-bottom: 8px;
}
.yara-sem-video {
    height: 100%; min-height: 220px; border-radius: 14px; background: #0F1A17; border: 1px dashed #1E3A34;
    display: flex; flex-direction: column; align-items: center; justify-content: center; text-align: center; color: #94A3B8; padding: 1rem;
}
.yara-banner { background: linear-gradient(135deg, #0F2922 0%, #111827 100%); border: 1px solid #1E3A34; border-radius: 18px; padding: 20px 24px; margin-bottom: 20px; }
.yara-banner h2 { margin: 0 0 6px 0; color: #FFF; font-size: 24px; }
.yara-banner p { margin: 0; color: #94A3B8; font-size: 14.5px; }

@media (max-width: 768px) {
    .block-container { padding-top: 1.5rem !important; padding-left: .85rem !important; padding-right: .85rem !important; }
    .yara-hero h1 { font-size: 1.7rem; }
    div[data-testid="stChatMessage"]:has(div[data-testid="stChatMessageAvatarUser"]) { max-width: 88% !important; }
}
@keyframes aparecer { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: none; } }
</style>
"""


def aplicar_css() -> None:
    st.markdown(CSS, unsafe_allow_html=True)
