"""Acesso ao modelo de linguagem (Groq)."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any, Iterator

from yara.prompts import PROMPT_CHAT_GERAL, PROMPT_FICHA_VIDEO, PROMPT_OFFLINE, PROMPT_PROFESSOR

MODELO_PADRAO = "llama-3.3-70b-versatile"

MODELOS_PREFERIDOS = (
    "llama-3.3-70b-versatile",
    "openai/gpt-oss-120b",
    "qwen/qwen3-32b",
    "openai/gpt-oss-20b",
    "llama-3.1-8b-instant",
)
_TERMOS_NAO_TEXTO = ("whisper", "tts", "guard", "safeguard", "embed", "vision", "orpheus", "playai")

# Quantas mensagens do histórico são enviadas ao modelo.
LIMITE_HISTORICO = 12


class LLMError(RuntimeError):
    """Falha ao falar com o modelo. A mensagem já vem pronta para o usuário."""


@dataclass(frozen=True)
class ModoResposta:
    prompt_sistema: str
    max_tokens: int
    temperatura: float


MODOS: dict[str, ModoResposta] = {
    "geral": ModoResposta(PROMPT_CHAT_GERAL, 700, 0.6),
    "offline": ModoResposta(PROMPT_OFFLINE, 250, 0.2),
    "professor": ModoResposta(PROMPT_PROFESSOR, 3000, 0.6),
    "ficha": ModoResposta(PROMPT_FICHA_VIDEO, 500, 0.3),
}


def _limpar_raciocinio(texto: str) -> str:
    """Remove blocos <think>...</think> que alguns modelos devolvem."""
    return re.sub(r"<think>.*?</think>", "", texto, flags=re.DOTALL).strip()


class LLMService:
    def __init__(self, api_key: str, modelo_preferido: str = "", client: Any = None):
        if client is None and api_key:
            from groq import Groq

            client = Groq(api_key=api_key, timeout=60.0, max_retries=2)
        self._client = client
        self._modelo_preferido = modelo_preferido
        self._modelo: str | None = None

    @property
    def disponivel(self) -> bool:
        return self._client is not None

    @property
    def modelo(self) -> str:
        if self._modelo is None:
            self._modelo = self._escolher_modelo()
        return self._modelo

    def _escolher_modelo(self) -> str:
        if self._modelo_preferido:
            return self._modelo_preferido
        if not self._client:
            return MODELO_PADRAO
        try:
            ids = {m.id for m in self._client.models.list().data}
        except Exception:
            return MODELO_PADRAO
        for preferido in MODELOS_PREFERIDOS:
            if preferido in ids:
                return preferido
        for mid in sorted(ids):
            if not any(t in mid.lower() for t in _TERMOS_NAO_TEXTO):
                return mid
        return MODELO_PADRAO

    def _montar_mensagens(self, historico: list[dict], modo: str, contexto_extra: str) -> list[dict]:
        config = MODOS.get(modo, MODOS["geral"])
        sistema = config.prompt_sistema
        if contexto_extra:
            sistema += f"\n\n{contexto_extra}"
        mensagens = [{"role": "system", "content": sistema}]
        for msg in historico[-LIMITE_HISTORICO:]:
            if msg.get("role") in ("user", "assistant") and msg.get("content"):
                mensagens.append({"role": msg["role"], "content": msg["content"]})
        return mensagens

    def _criar(self, historico: list[dict], modo: str, contexto_extra: str, stream: bool):
        if not self._client:
            raise LLMError(
                "A chave da Groq não está configurada. Adicione GROQ_API_KEY no arquivo .env "
                "ou nos Secrets da hospedagem."
            )
        config = MODOS.get(modo, MODOS["geral"])
        try:
            return self._client.chat.completions.create(
                model=self.modelo,
                messages=self._montar_mensagens(historico, modo, contexto_extra),
                temperature=config.temperatura,
                max_tokens=config.max_tokens,
                stream=stream,
            )
        except LLMError:
            raise  # já vem com a mensagem pronta
        except Exception as exc:  # noqa: BLE001 — qualquer falha da API vira LLMError
            raise LLMError(_mensagem_amigavel(exc)) from exc

    def gerar(self, historico: list[dict], modo: str = "geral", contexto_extra: str = "") -> str:
        resposta = self._criar(historico, modo, contexto_extra, stream=False)
        texto = resposta.choices[0].message.content or ""
        return _limpar_raciocinio(texto)

    def gerar_stream(
        self, historico: list[dict], modo: str = "geral", contexto_extra: str = ""
    ) -> Iterator[str]:
        """Devolve a resposta em pedaços, para aparecer na tela enquanto é escrita."""
        fluxo = self._criar(historico, modo, contexto_extra, stream=True)
        dentro_de_think = False
        try:
            for pedaco in fluxo:
                if not pedaco.choices:
                    continue
                texto = pedaco.choices[0].delta.content or ""
                if "<think>" in texto:
                    dentro_de_think = True
                if dentro_de_think:
                    if "</think>" in texto:
                        dentro_de_think = False
                        texto = texto.split("</think>", 1)[1]
                    else:
                        continue
                if texto:
                    yield texto
        except LLMError:
            raise
        except Exception as exc:  # noqa: BLE001
            raise LLMError(_mensagem_amigavel(exc)) from exc

    def gerar_json(self, instrucao: str) -> dict:
        texto = self.gerar([{"role": "user", "content": instrucao}], modo="ficha")
        return extrair_json(texto)


def extrair_json(texto: str) -> dict:
    """Extrai o primeiro objeto JSON de um texto (o modelo às vezes adiciona comentários)."""
    inicio = texto.find("{")
    fim = texto.rfind("}")
    if inicio == -1 or fim <= inicio:
        raise ValueError("Nenhum JSON encontrado na resposta do modelo.")
    dados = json.loads(texto[inicio : fim + 1])
    if not isinstance(dados, dict):
        raise ValueError("A resposta do modelo não é um objeto JSON.")
    return dados


def _mensagem_amigavel(exc: Exception) -> str:
    nome = type(exc).__name__
    texto = str(exc).lower()
    if "rate" in nome.lower() or "429" in texto:
        return "Muita gente está usando a Yara agora. Espere alguns segundos e tente de novo."
    if "authentication" in nome.lower() or "401" in texto or "invalid api key" in texto:
        return "A chave da Groq é inválida. Confira GROQ_API_KEY nas configurações."
    if "timeout" in nome.lower() or "connection" in nome.lower():
        return "Não consegui me conectar ao serviço de IA. Verifique a internet e tente de novo."
    return f"O serviço de IA respondeu com erro ({nome}). Tente novamente em instantes."
