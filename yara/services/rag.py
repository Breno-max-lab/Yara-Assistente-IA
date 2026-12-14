"""Busca nos documentos do projeto (RAG).

Fluxo:
1. No envio do documento: extrai o texto (por página), divide em trechos
   e, se houver chave do Gemini, calcula os embeddings. Tudo é salvo no banco.
2. A cada pergunta: ranqueia os trechos por palavras (BM25) e por significado
   (embeddings), combina os dois rankings e entrega os melhores ao modelo,
   com a indicação da fonte (arquivo e página).
"""

from __future__ import annotations

import io
import math
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from yara.prompts import INSTRUCAO_CONTEXTO_DOCUMENTOS
from yara.services.embeddings import Embedder
from yara.storage.models import Trecho

EXTENSOES_ACEITAS = (".pdf", ".txt", ".md")
TAMANHO_TRECHO = 900
SOBREPOSICAO = 150
SIMILARIDADE_MINIMA = 0.55
K_RRF = 60

STOPWORDS = frozenset(
    """
    a o as os um uma uns umas de da do das dos em na no nas nos por pela pelo pelas pelos para pra
    com sem sob sobre entre ate apos e ou mas que se como quando onde qual quais quem cujo
    isso isto esse essa esses essas este esta estes estas aquele aquela aqueles aquelas aquilo
    ele ela eles elas eu tu voce voces nos vos me te lhe lhes meu minha seu sua nosso nossa
    ser sao era foi estar esta estao tem ter ha havia vai vou pode posso deve devo fazer faz
    mais menos muito muita pouco ja nao sim tambem so apenas ainda yara ao aos the
    """.split()
)


# ------------------------------------------------------------------ extração
def extrair_paginas(nome_arquivo: str, conteudo: bytes) -> list[tuple[int | None, str]]:
    """Devolve [(número da página, texto)]. Arquivos de texto têm página None."""
    extensao = Path(nome_arquivo).suffix.lower()
    if extensao == ".pdf":
        from pypdf import PdfReader

        leitor = PdfReader(io.BytesIO(conteudo))
        return [(i + 1, pagina.extract_text() or "") for i, pagina in enumerate(leitor.pages)]
    if extensao in (".txt", ".md"):
        return [(None, conteudo.decode("utf-8", errors="ignore"))]
    raise ValueError(f"Tipo de arquivo não suportado: {extensao}")


def _frases(texto: str) -> list[str]:
    texto = re.sub(r"[ \t]+", " ", texto)
    texto = re.sub(r"-\n(\w)", r"\1", texto)  # palavras hifenizadas na quebra de linha
    texto = re.sub(r"\s*\n\s*", " ", texto).strip()
    return [f for f in re.split(r"(?<=[.!?;:])\s+", texto) if f]


def dividir_em_trechos(
    paginas: list[tuple[int | None, str]],
    tamanho: int = TAMANHO_TRECHO,
    sobreposicao: int = SOBREPOSICAO,
) -> list[tuple[int | None, str]]:
    """Agrupa frases em trechos de ~``tamanho`` caracteres, sem cortar frases ao meio."""
    trechos: list[tuple[int | None, str]] = []
    for pagina, texto in paginas:
        atual = ""
        for frase in _frases(texto):
            while len(frase) > tamanho:  # frase gigante (tabela, lista sem pontuação)
                if atual:
                    trechos.append((pagina, atual))
                    atual = ""
                trechos.append((pagina, frase[:tamanho]))
                frase = frase[tamanho - sobreposicao :]
            if atual and len(atual) + len(frase) + 1 > tamanho:
                trechos.append((pagina, atual))
                cauda = atual[-sobreposicao:]
                atual = cauda[cauda.find(" ") + 1 :] if " " in cauda else ""
            atual = f"{atual} {frase}".strip()
        if atual:
            trechos.append((pagina, atual))
    return [(p, t) for p, t in trechos if len(t) >= 40]


def processar_documento(nome_arquivo: str, conteudo: bytes, embedder: Embedder | None = None) -> list[Trecho]:
    paginas = extrair_paginas(nome_arquivo, conteudo)
    pedacos = dividir_em_trechos(paginas)
    vetores: list[list[float] | None] = [None] * len(pedacos)
    if embedder and pedacos:
        vetores = list(embedder.embed_documentos([t for _, t in pedacos]))
    return [
        Trecho(documento_id="", documento_nome=nome_arquivo, ordem=i, texto=texto, pagina=pagina, embedding=vetor)
        for i, ((pagina, texto), vetor) in enumerate(zip(pedacos, vetores, strict=True))
    ]


# --------------------------------------------------------------- tokenização
def _sem_acentos(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn")


def _radical(palavra: str) -> str:
    """Redução simples de plural/gênero (ex.: 'mosquitos' → 'mosquit')."""
    for sufixo in ("coes", "soes", "ais", "eis", "oes", "aes", "es", "as", "os", "s", "a", "o", "e"):
        if palavra.endswith(sufixo) and len(palavra) - len(sufixo) >= 4:
            return palavra[: -len(sufixo)]
    return palavra


def tokenizar(texto: str) -> list[str]:
    palavras = re.findall(r"[a-z0-9]+", _sem_acentos(texto.lower()))
    return [_radical(p) for p in palavras if len(p) > 2 and p not in STOPWORDS]


# --------------------------------------------------------------------- busca
@dataclass(frozen=True)
class Resultado:
    trecho: Trecho
    pontuacao: float


class IndiceBusca:
    def __init__(self, trechos: list[Trecho], embedder: Embedder | None = None, k1: float = 1.5, b: float = 0.75):
        self.trechos = trechos
        self.embedder = embedder
        self.k1, self.b = k1, b
        self._tf = [Counter(tokenizar(t.texto)) for t in trechos]
        self._tamanhos = [sum(c.values()) for c in self._tf]
        self._media = (sum(self._tamanhos) / len(self._tamanhos)) if self._tamanhos else 0.0
        df: Counter = Counter()
        for contagem in self._tf:
            df.update(contagem.keys())
        n = len(trechos)
        self._idf = {termo: math.log(1 + (n - f + 0.5) / (f + 0.5)) for termo, f in df.items()}

    def __len__(self) -> int:
        return len(self.trechos)

    @property
    def tem_embeddings(self) -> bool:
        return self.embedder is not None and any(t.embedding for t in self.trechos)

    def _bm25(self, termos: list[str]) -> list[float]:
        notas = []
        for contagem, tamanho in zip(self._tf, self._tamanhos, strict=True):
            nota = 0.0
            for termo in termos:
                freq = contagem.get(termo, 0)
                if freq:
                    denominador = freq + self.k1 * (1 - self.b + self.b * tamanho / (self._media or 1))
                    nota += self._idf.get(termo, 0.0) * freq * (self.k1 + 1) / denominador
            notas.append(nota)
        return notas

    def _semantica(self, pergunta: str) -> list[float] | None:
        if not self.tem_embeddings:
            return None
        try:
            consulta = self.embedder.embed_consulta(pergunta)
        except Exception:
            return None  # API fora do ar: segue só com BM25
        return [
            sum(a * b for a, b in zip(consulta, t.embedding, strict=False)) if t.embedding else 0.0
            for t in self.trechos
        ]

    def buscar(self, pergunta: str, k: int = 4) -> list[Resultado]:
        if not self.trechos:
            return []
        termos = list(dict.fromkeys(tokenizar(pergunta)))
        notas_bm25 = self._bm25(termos) if termos else [0.0] * len(self.trechos)
        notas_sem = self._semantica(pergunta)

        candidatos: dict[int, float] = {}
        ranking_bm25 = sorted((i for i, n in enumerate(notas_bm25) if n > 0), key=lambda i: -notas_bm25[i])
        for posicao, i in enumerate(ranking_bm25):
            candidatos[i] = candidatos.get(i, 0.0) + 1 / (K_RRF + posicao + 1)
        if notas_sem is not None:
            ranking_sem = sorted(
                (i for i, n in enumerate(notas_sem) if n >= SIMILARIDADE_MINIMA), key=lambda i: -notas_sem[i]
            )
            for posicao, i in enumerate(ranking_sem):
                candidatos[i] = candidatos.get(i, 0.0) + 1 / (K_RRF + posicao + 1)

        melhores = sorted(candidatos.items(), key=lambda par: -par[1])[:k]
        return [Resultado(self.trechos[i], nota) for i, nota in melhores]


def montar_contexto(resultados: list[Resultado], instrucao: str = INSTRUCAO_CONTEXTO_DOCUMENTOS) -> str:
    if not resultados:
        return ""
    blocos = [f"[{r.trecho.fonte}]\n{r.trecho.texto}" for r in resultados]
    return instrucao + "\n\n" + "\n---\n".join(blocos)


def fontes_unicas(resultados: list[Resultado]) -> list[str]:
    return list(dict.fromkeys(r.trecho.fonte for r in resultados))
