"""Transcrição de voz (fala → texto) com Whisper na Groq."""

from __future__ import annotations

from typing import Any


class TranscricaoError(RuntimeError):
    """Falha ao transcrever o áudio. A mensagem já vem pronta para o usuário."""


class SpeechService:
    def __init__(self, api_key: str, modelo: str, client: Any = None):
        if client is None and api_key:
            from groq import Groq

            client = Groq(api_key=api_key, timeout=60.0, max_retries=1)
        self._client = client
        self._modelo = modelo

    @property
    def disponivel(self) -> bool:
        return self._client is not None

    def transcrever(
        self, audio: bytes, nome_arquivo: str = "audio.wav", dica: str = "", palavras: tuple[str, ...] = ()
    ) -> str:
        """``palavras`` (vocabulário esperado) só é usado no modo offline; o Whisper não precisa."""
        if not self._client:
            raise TranscricaoError("A transcrição de voz precisa da chave GROQ_API_KEY.")
        if not audio:
            raise TranscricaoError("Não recebi nenhum áudio. Tente gravar de novo.")
        parametros: dict[str, Any] = {
            "file": (nome_arquivo, audio),
            "model": self._modelo,
            "language": "pt",
            "response_format": "text",
            "temperature": 0.0,
        }
        if dica:
            parametros["prompt"] = dica
        try:
            resultado = self._client.audio.transcriptions.create(**parametros)
        except Exception as exc:  # noqa: BLE001
            raise TranscricaoError("Não consegui entender o áudio. Tente falar de novo, mais perto do microfone.") from exc
        texto = (resultado if isinstance(resultado, str) else getattr(resultado, "text", str(resultado))).strip()
        if not texto:
            raise TranscricaoError("Não ouvi nenhuma palavra. Tente falar de novo, mais perto do microfone.")
        return texto
