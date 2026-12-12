"""Funções para inserir texto com segurança em HTML e JavaScript."""

from __future__ import annotations

import html
import json
import re
from urllib.parse import parse_qs, urlparse


def esc(texto: object) -> str:
    """Escapa texto para uso dentro de HTML (impede injeção de tags/scripts)."""
    return html.escape("" if texto is None else str(texto), quote=True)


def js_string(texto: str) -> str:
    """Serializa texto como literal JavaScript seguro para ir dentro de <script>."""
    return json.dumps(texto, ensure_ascii=False).replace("</", "<\\/").replace("<!--", "<\\!--")


_ID_YOUTUBE = re.compile(r"^[0-9A-Za-z_-]{11}$")


def youtube_id(url: str | None) -> str | None:
    """Extrai o ID de um link do YouTube; devolve None para links de outros sites."""
    if not url:
        return None
    try:
        partes = urlparse(url.strip())
    except ValueError:
        return None
    host = (partes.hostname or "").lower().removeprefix("www.").removeprefix("m.")
    candidato = None
    if host == "youtu.be":
        candidato = partes.path.lstrip("/").split("/")[0]
    elif host in ("youtube.com", "youtube-nocookie.com", "music.youtube.com"):
        if partes.path == "/watch":
            candidato = parse_qs(partes.query).get("v", [None])[0]
        else:
            segmentos = [s for s in partes.path.split("/") if s]
            if len(segmentos) >= 2 and segmentos[0] in ("embed", "shorts", "live", "v"):
                candidato = segmentos[1]
    if candidato and _ID_YOUTUBE.match(candidato):
        return candidato
    return None


def url_http_valida(url: str | None) -> bool:
    if not url:
        return False
    try:
        partes = urlparse(url.strip())
    except ValueError:
        return False
    return partes.scheme in ("http", "https") and bool(partes.netloc)
