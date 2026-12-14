"""Síntese de voz (texto → fala): Edge-TTS ou, se a voz for um arquivo .onnx, Piper no aparelho."""

from __future__ import annotations

import asyncio
import re
from concurrent.futures import ThreadPoolExecutor

LIMITE_CARACTERES = 3000


def limpar_texto_para_fala(texto: str) -> str:
    """Remove marcações de Markdown e citações que soariam estranhas em voz alta."""
    texto = re.sub(r"\[[^\]]*\.(?:pdf|txt|md)[^\]]*\]", "", texto, flags=re.IGNORECASE)
    texto = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", texto)  # links markdown
    texto = re.sub(r"[*#`_>|~]", "", texto)
    texto = re.sub(r"^\s*[-•]\s+", "", texto, flags=re.MULTILINE)
    texto = re.sub(r"\s+", " ", texto).strip()
    return texto[:LIMITE_CARACTERES]


async def _sintetizar_async(texto: str, voz: str, velocidade: str) -> bytes:
    import edge_tts

    comunicador = edge_tts.Communicate(texto, voz, rate=velocidade)
    partes: list[bytes] = []
    async for chunk in comunicador.stream():
        if chunk["type"] == "audio":
            partes.append(chunk["data"])
    return b"".join(partes)


def formato_audio(audio: bytes) -> str:
    return "audio/wav" if audio[:4] == b"RIFF" else "audio/mp3"


def _falar_offline(texto: str, voz: str) -> bytes:
    from yara.offline.motores import falar_piper

    try:
        return falar_piper(texto, voz) if texto else b""
    except Exception:
        return b""


def _rodar(coro):
    """Executa uma corrotina mesmo se já houver um loop de eventos ativo."""
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)
    with ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(asyncio.run, coro).result()


def sintetizar(texto: str, voz: str, velocidade: str = "+0%") -> bytes:
    """Converte texto em áudio. Devolve bytes vazios se o serviço falhar."""
    texto_limpo = limpar_texto_para_fala(texto)
    if not texto_limpo:
        return b""
    if voz.endswith(".onnx"):
        return _falar_offline(texto_limpo, voz)
    try:
        return _rodar(_sintetizar_async(texto_limpo, voz, velocidade))
    except Exception:
        return b""


def sintetizar_varios(textos: list[str], voz: str, velocidade: str = "+0%") -> list[bytes]:
    """Gera vários áudios em paralelo (usado na trilha de alfabetização)."""
    if voz.endswith(".onnx"):
        return [_falar_offline(limpar_texto_para_fala(t), voz) for t in textos]

    async def _todos():
        tarefas = [_sintetizar_async(limpar_texto_para_fala(t), voz, velocidade) for t in textos]
        return await asyncio.gather(*tarefas, return_exceptions=True)

    try:
        resultados = _rodar(_todos())
    except Exception:
        return [b""] * len(textos)
    return [r if isinstance(r, bytes) else b"" for r in resultados]
