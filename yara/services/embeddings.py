"""Embeddings (vetores de significado) com a API do Google Gemini.

É opcional: sem GEMINI_API_KEY, a Yara usa apenas a busca por palavras (BM25).
"""

from __future__ import annotations

import math
from typing import Protocol

import httpx

URL_API = "https://generativelanguage.googleapis.com/v1beta/models/{modelo}:batchEmbedContents"
LOTE_MAXIMO = 100


class Embedder(Protocol):
    def embed_documentos(self, textos: list[str]) -> list[list[float]]: ...
    def embed_consulta(self, texto: str) -> list[float]: ...


def normalizar(vetor: list[float]) -> list[float]:
    norma = math.sqrt(sum(v * v for v in vetor)) or 1.0
    return [v / norma for v in vetor]


class GeminiEmbedder:
    def __init__(self, api_key: str, modelo: str = "gemini-embedding-001", dimensao: int = 768, timeout: float = 30.0):
        self.api_key = api_key
        self.modelo = modelo
        self.dimensao = dimensao
        self.timeout = timeout

    def _embed(self, textos: list[str], tarefa: str) -> list[list[float]]:
        vetores: list[list[float]] = []
        for inicio in range(0, len(textos), LOTE_MAXIMO):
            lote = textos[inicio : inicio + LOTE_MAXIMO]
            corpo = {
                "requests": [
                    {
                        "model": f"models/{self.modelo}",
                        "content": {"parts": [{"text": texto}]},
                        "taskType": tarefa,
                        "outputDimensionality": self.dimensao,
                    }
                    for texto in lote
                ]
            }
            resposta = httpx.post(
                URL_API.format(modelo=self.modelo),
                json=corpo,
                headers={"x-goog-api-key": self.api_key},
                timeout=self.timeout,
            )
            resposta.raise_for_status()
            vetores.extend(normalizar(e["values"]) for e in resposta.json()["embeddings"])
        return vetores

    def embed_documentos(self, textos: list[str]) -> list[list[float]]:
        return self._embed(textos, "RETRIEVAL_DOCUMENT")

    def embed_consulta(self, texto: str) -> list[float]:
        return self._embed([texto], "RETRIEVAL_QUERY")[0]
