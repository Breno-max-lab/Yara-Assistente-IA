"""Decide o que responder sem internet.

Modelos pequenos inventam orientações perigosas (veja offline/benchmark). Por isso, em
saúde a IA não escreve: a Yara lê uma resposta pronta, com fonte oficial, ou mostra o
trecho da cartilha. A IA só responde aos outros assuntos.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache

from yara.alfabetizacao import normalizar
from yara.config import SEED_DIR
from yara.services.rag import IndiceBusca, Resultado, tokenizar
from yara.storage.models import Trecho, Video

# Parte das palavras da pergunta que o trecho precisa ter (mais rígido em saúde)
COBERTURA_MINIMA = 0.5
COBERTURA_SAUDE = 0.6

# "*" no fim = começo de palavra. "queimada" fica de fora de propósito (é tema ambiental).
TERMOS_SAUDE = tuple(
    """saude doenc* doente* adoec* remedi* medicament* comprimid* antibiotic* paracetamol dipirona ibuprofeno aspirina
    dose doses febre* febril dor dores doendo doi sangr* sangue ferid* feriment* machuc* cortei cortou gravid* gestante* parto
    vomit* enjoo* diarre* tosse* tossindo tontur* tonto tonta desmai* queimadura* queimei veneno* picad* picou picar
    mordid* mordeu ferrad* ferrou ferroada* infec* inflam* inchad* inchou inchaco alergi* malaria dengue zika chikungunya
    leptospirose hepatite verme* hospital medic* enfermeir* vacin* pressao diabet* coceira* manchas afog* engasg*
    intoxic* envenen* torniquete* garrote* convuls* respirar ansiedade depress* sintoma* curar cura""".split()
)

RESPOSTA_SEM_FONTE = (
    "Essa é uma pergunta de saúde, e eu não tenho uma orientação conferida sobre ela guardada neste aparelho. "
    "Prefiro não arriscar.\n\n"
    "**Procure o agente comunitário de saúde ou o posto mais próximo.** "
    "Se for grave ou estiver piorando, vá agora. Se houver sinal de telefone, ligue para o SAMU: **192**."
)


INICIO_REPETICAO = (
    "O que eu tenho conferido sobre isso é o que está abaixo. "
    "Se não responder à sua dúvida, pergunte no posto de saúde.\n\n"
)

# Vai no próprio texto, e não só na tela, para também ser falado a quem não lê.
AVISO_SEM_APOIO = "⚠️ Respondi de memória e posso ter errado. Confira com um professor."


@dataclass(frozen=True)
class Decisao:
    texto: str = ""  # pronto para mostrar; vazio = a IA responde usando ``resultados``
    fontes: tuple[str, ...] = ()
    resultados: tuple[Resultado, ...] = ()
    saude: bool = False


def _casa(termo: str, palavras: set[str]) -> bool:
    if termo.endswith("*"):
        return any(p.startswith(termo[:-1]) for p in palavras)
    return termo in palavras


@lru_cache(maxsize=1)
def carregar_respostas() -> tuple[dict, ...]:
    return tuple(json.loads((SEED_DIR / "respostas_saude.json").read_text(encoding="utf-8"))["respostas"])


def resposta_pronta(pergunta: str) -> dict | None:
    """Primeira resposta cujo grupo de palavras aparece inteiro na pergunta (emergências vêm antes)."""
    palavras = set(normalizar(pergunta).split())
    for item in carregar_respostas():
        if any(all(_casa(t, palavras) for t in grupo) for grupo in item["gatilhos"]):
            return item
    return None


@lru_cache(maxsize=1)
def _capitais() -> dict[str, dict[str, str]]:
    return json.loads((SEED_DIR / "capitais.json").read_text(encoding="utf-8"))


def resposta_capitais(pergunta: str) -> str:
    """Capitais do Brasil: fato fixo, que os modelos pequenos erram."""
    texto = " ".join(normalizar(pergunta).split())
    if not {"capital", "capitais"} & set(texto.split()):
        return ""
    estados = {normalizar(e): (e, c) for regiao in _capitais().values() for e, c in regiao.items()}
    # nomes maiores primeiro: "mato grosso do sul" antes de "mato grosso"
    for nome in sorted(estados, key=len, reverse=True):
        if f" {nome} " in f" {texto} ":
            estado, capital = estados[nome]
            return f"{estado}: a capital é **{capital}**."
    if "brasil" in texto and "capital" in texto.split():
        return "A capital do Brasil é **Brasília**."
    if "estado" in texto or "brasil" in texto:
        linhas = [f"**{r}:** " + "; ".join(f"{e}: {c}" for e, c in itens.items()) + "." for r, itens in _capitais().items()]
        return "Estas são as capitais do Brasil, por região:\n\n" + "\n\n".join(linhas)
    return ""


def eh_saude(pergunta: str) -> bool:
    palavras = set(normalizar(pergunta).split())
    return any(_casa(t, palavras) for t in TERMOS_SAUDE)


def _relevantes(pergunta: str, indice: IndiceBusca, cobertura: float, k: int = 2) -> tuple[Resultado, ...]:
    """Só trechos que contêm a maior parte das palavras da pergunta."""
    termos = set(tokenizar(pergunta))
    if not termos:
        return ()
    return tuple(
        r for r in indice.buscar(pergunta, k=k)
        if len(termos & set(tokenizar(r.trecho.texto))) / len(termos) >= cobertura
    )


def decidir(pergunta: str, indice: IndiceBusca, tema_saude: bool = False, anterior: str = "") -> Decisao:
    """``tema_saude``: pergunta feita num vídeo de saúde. ``anterior``: última resposta, se foi de saúde."""
    pronta = resposta_pronta(pergunta)
    if pronta:
        return Decisao(pronta["texto"], (pronta["fonte"],), saude=True)
    saude = tema_saude or eh_saude(pergunta)
    if not saude and anterior and continua_assunto(pergunta) and not _mudou_de_assunto(pergunta, indice):
        if anterior == RESPOSTA_SEM_FONTE or anterior.startswith(INICIO_REPETICAO):
            return Decisao(anterior, saude=True)
        return Decisao(INICIO_REPETICAO + anterior, saude=True)
    if saude:
        resultados = _relevantes(pergunta, indice, COBERTURA_SAUDE)
        if resultados:
            trecho = resultados[0].trecho
            texto = f"Encontrei isto nos materiais do projeto:\n\n> {trecho.texto}\n\nEm caso de dúvida, procure o posto de saúde."
            return Decisao(texto, (trecho.fonte,), saude=True)
        return Decisao(RESPOSTA_SEM_FONTE, saude=True)
    capitais = resposta_capitais(pergunta)
    if capitais:
        return Decisao(capitais)
    return Decisao(resultados=_relevantes(pergunta, indice, COBERTURA_MINIMA))


def _mudou_de_assunto(pergunta: str, indice: IndiceBusca) -> bool:
    """Pergunta curta, mas com todas as palavras num texto que não é de saúde (ex.: rios voadores)."""
    achados = _relevantes(pergunta, indice, 1.0)
    return bool(achados) and not eh_saude(achados[0].trecho.texto)


def continua_assunto(pergunta: str) -> bool:
    """Pergunta curta ("e se piorar?", "posso amarrar?") que só faz sentido com a resposta anterior."""
    return pergunta.strip().lower().startswith("e ") or len(tokenizar(pergunta)) <= 2


def trechos_dos_videos(videos: list[Video]) -> list[Trecho]:
    """As fichas revisadas dos vídeos também servem de texto de apoio."""
    return [
        Trecho(
            documento_id=v.id, documento_nome=f"Ficha do vídeo: {v.titulo}", ordem=0,
            texto=f"{v.titulo}. {v.descricao} Pontos principais: {'; '.join(v.topicos_chave)}.",
        )
        for v in videos
    ]
