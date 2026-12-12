"""Conteúdo inicial (catálogo de vídeos) carregado na primeira execução."""

from __future__ import annotations

import json

from yara.config import SEED_DIR
from yara.storage.models import Video


def carregar_videos_iniciais() -> list[Video]:
    caminho = SEED_DIR / "catalogo.json"
    if not caminho.exists():
        return []
    dados = json.loads(caminho.read_text(encoding="utf-8"))
    videos = []
    for modulo, itens in dados.items():
        for item in itens:
            videos.append(Video.de_dict({**item, "modulo": modulo, "origem": "seed"}))
    return videos
