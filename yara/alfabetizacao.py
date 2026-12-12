"""Regras da trilha de alfabetização (independentes da interface, para poder testar)."""

from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass
from functools import lru_cache

from yara.config import SEED_DIR

ELOGIOS = ("Ebaaa! Muito bem!", "Isso mesmo! Parabéns!", "Que lindo! Palmas para você!")
FALA_FINAL = "Você completou todas as estrelinhas da escolinha hoje! Parabéns, você brilhou!"


@dataclass(frozen=True)
class Etapa:
    emoji: str
    foco: str
    palavra_alvo: str
    aceitas: tuple[str, ...]
    fala_inicial: str

    @property
    def palavra_falada(self) -> str:
        return self.palavra_alvo.capitalize()

    def elogio(self, indice: int) -> str:
        return f"{ELOGIOS[indice % len(ELOGIOS)]} Você falou {self.palavra_falada} direitinho e ganhou uma estrelinha!"

    @property
    def dica(self) -> str:
        return (
            "Quase lá! Vamos tentar juntinhos? Olha a figura na tela e fala bem pertinho "
            f"do microfone: {self.palavra_falada}!"
        )


@lru_cache(maxsize=1)
def carregar_trilha() -> tuple[Etapa, ...]:
    dados = json.loads((SEED_DIR / "trilha_alfabetizacao.json").read_text(encoding="utf-8"))
    return tuple(
        Etapa(
            emoji=item["emoji"],
            foco=item["foco"],
            palavra_alvo=item["palavra_alvo"],
            aceitas=tuple(item.get("aceitas", [])) or (item["palavra_alvo"].lower(),),
            fala_inicial=item["fala_inicial"],
        )
        for item in dados
    )


def normalizar(texto: str) -> str:
    sem_acento = "".join(
        c for c in unicodedata.normalize("NFD", texto.lower()) if unicodedata.category(c) != "Mn"
    )
    return re.sub(r"[^a-z ]", " ", sem_acento)


def acertou(transcricao: str, etapa: Etapa) -> bool:
    """Generosa: vale qualquer palavra aceita dita dentro da frase (palavra inteira)."""
    palavras = set(normalizar(transcricao).split())
    return any(normalizar(aceita).strip() in palavras for aceita in etapa.aceitas)


def textos_para_audio(trilha: tuple[Etapa, ...]) -> list[str]:
    """Todos os textos falados pela professora, na ordem: [fala, elogio, dica] por etapa + final."""
    textos: list[str] = []
    for i, etapa in enumerate(trilha):
        textos.extend([etapa.fala_inicial, etapa.elogio(i), etapa.dica])
    textos.append(FALA_FINAL)
    return textos
