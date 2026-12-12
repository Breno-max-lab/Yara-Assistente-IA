"""Busca de vídeos no YouTube e geração de fichas pedagógicas com a IA.

Todo vídeo encontrado automaticamente entra como PENDENTE: só aparece para
os alunos depois que um professor revisar e publicar.
"""

from __future__ import annotations

from yara.services.llm import LLMError, LLMService
from yara.storage.models import STATUS_PENDENTE, Video

CONSULTAS_SUGERIDAS = {
    "saude": [
        ("Água e Higiene", "animação educativa tratamento da água hipoclorito"),
        ("Prevenção de Doenças", "animação educativa prevenção dengue malária"),
        ("Primeiros Socorros", "animação educativa primeiros socorros animais peçonhentos"),
    ],
    "ambiental": [
        ("Clima e Floresta", "animação educativa rios voadores amazônia"),
        ("Prevenção de Queimadas", "animação educativa prevenção queimadas amazônia"),
        ("Saneamento e Rios", "animação educativa lixo nos rios preservação"),
    ],
    "cultura": [
        ("Lendas Amazônicas", "animação lenda da cobra grande boiúna"),
        ("Folclore Regional", "animação lenda do boto cor de rosa"),
        ("Folclore e Natureza", "animação lenda do curupira"),
    ],
}


def buscar_youtube(termo: str, limite: int = 3) -> list[dict]:
    """Pesquisa no YouTube sem chave de API (yt-dlp). Devolve lista vazia em caso de falha."""
    import yt_dlp

    opcoes = {"quiet": True, "no_warnings": True, "extract_flat": True, "skip_download": True}
    resultados = []
    try:
        with yt_dlp.YoutubeDL(opcoes) as ydl:
            info = ydl.extract_info(f"ytsearch{limite}:{termo}", download=False)
    except Exception:
        return []
    for entrada in (info or {}).get("entries") or []:
        if not entrada or not entrada.get("id"):
            continue
        segundos = entrada.get("duration")
        resultados.append(
            {
                "video_id": entrada["id"],
                "titulo": entrada.get("title") or "Vídeo",
                "url": f"https://www.youtube.com/watch?v={entrada['id']}",
                "duracao": f"{max(1, round(int(segundos) / 60))} min" if segundos else "",
                "canal": entrada.get("channel") or entrada.get("uploader") or "",
            }
        )
    return resultados


def _como_lista(valor, limite: int = 3) -> list[str]:
    if not isinstance(valor, list):
        return []
    return [str(v).strip() for v in valor if str(v).strip()][:limite]


def criar_ficha(llm: LLMService, encontrado: dict, categoria: str, modulo: str, criado_por: str = "") -> Video:
    """Monta um Video pendente, com descrição e perguntas geradas pela IA quando possível."""
    instrucao = (
        f"Crie uma ficha educativa para um vídeo do módulo '{modulo}' (categoria '{categoria}').\n"
        f"Título original: {encontrado['titulo']}\nCanal: {encontrado['canal']}\n\n"
        "Formato exato:\n"
        '{"titulo": "título limpo em português", '
        '"descricao": "2 frases simples sobre o que o vídeo provavelmente ensina", '
        '"topicos_chave": ["ponto 1", "ponto 2", "ponto 3"], '
        '"perguntas_rapidas": ["pergunta 1?", "pergunta 2?", "pergunta 3?"]}'
    )
    try:
        dados = llm.gerar_json(instrucao)
    except (LLMError, ValueError):
        dados = {}

    return Video(
        modulo=modulo,
        titulo=str(dados.get("titulo") or encontrado["titulo"]).strip()[:200],
        categoria=categoria,
        duracao=encontrado.get("duracao", ""),
        descricao=str(dados.get("descricao") or "").strip()[:600]
        or f"Vídeo sobre {categoria.lower()} encontrado automaticamente. Revise antes de publicar.",
        video_url=encontrado["url"],
        topicos_chave=_como_lista(dados.get("topicos_chave")) or [categoria],
        perguntas_rapidas=_como_lista(dados.get("perguntas_rapidas"))
        or ["Qual a principal lição deste vídeo?", "Como posso aplicar isso no dia a dia?"],
        status=STATUS_PENDENTE,
        origem="busca_automatica",
        criado_por=criado_por,
    )


def sugerir_para_modulo(llm: LLMService, modulo: str, ids_existentes: set[str], criado_por: str = "") -> list[Video]:
    """Busca um vídeo novo por categoria sugerida do módulo (todos ficam pendentes)."""
    from yara.seguranca import youtube_id

    novos: list[Video] = []
    vistos = set(ids_existentes)
    for categoria, consulta in CONSULTAS_SUGERIDAS.get(modulo, []):
        for encontrado in buscar_youtube(consulta, limite=3):
            if encontrado["video_id"] in vistos:
                continue
            vistos.add(encontrado["video_id"])
            video = criar_ficha(llm, encontrado, categoria, modulo, criado_por)
            if youtube_id(video.video_url):
                novos.append(video)
            break
    return novos
