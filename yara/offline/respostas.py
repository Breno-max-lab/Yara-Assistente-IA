"""Decide o que responder sem internet.

Modelos pequenos inventam orientações perigosas (veja offline/benchmark). Por isso, em
saúde a IA não escreve: a Yara lê uma resposta pronta, com fonte oficial, ou mostra o
trecho da cartilha. Nos outros assuntos, lê a ficha aprovada quando a pergunta bate com
ela; a IA só responde ao resto.
"""

from __future__ import annotations

import json
import re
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
    leptospirose hepatite verme vermes verminose* hospital medic* enfermeir* vacin* pressao diabet* coceira* manchas afog* engasg*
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


# Palavras de conversa, que não dizem qual é o assunto
_CONVERSA = frozenset(
    tokenizar(
        """conta conte contar explica explique explicar ensina ensine ensinar fala fale falar diga diz dizer mostra
        quero queria gostaria saber sabe lenda historia significa favor quanto quantas quantos passo chama coisa oque tanto"""
    )
)
_PEDE_MODO = {"como", "ensina", "ensine", "ensinar", "passo", "jeito"}
SEMELHANCA_FICHA = 0.5  # precisa passar disso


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


@lru_cache(maxsize=1)
def carregar_fichas() -> tuple[dict, ...]:
    """Só as fichas aprovadas. As de saúde ficam no arquivo, desligadas, até a revisão de um profissional."""
    fichas = json.loads((SEED_DIR / "fichas.json").read_text(encoding="utf-8"))
    return tuple(f for f in fichas if f["aprovado"])


def _assunto(texto: str) -> set[str]:
    """Palavras que dizem o assunto. Guarda também letras e números ("som do G", "7 vezes 8")."""
    curtas = re.findall(r"\b[b-df-hj-np-tv-z0-9]{1,2}\b", normalizar(texto))
    return (set(tokenizar(texto)) - _CONVERSA) | set(curtas)


def _pede_modo(texto: str) -> bool:
    return bool(_PEDE_MODO & set(normalizar(texto).split()))


@lru_cache(maxsize=1)
def _indice_fichas() -> tuple[IndiceBusca, dict[str, tuple[dict, list[tuple[set[str], bool]]]]]:
    trechos, dados = [], {}
    for f in carregar_fichas():
        id_ = f"ficha-{f['numero']}"
        trechos.append(Trecho(id_, f"{f['fonte']}, p. {f['paginas_pdf']}", 0, f"{f['titulo']}. {f['texto']}"))
        dados[id_] = (f, [(_assunto(p), _pede_modo(p)) for p in (f["titulo"], *f["perguntas"], *f["variacoes"])])
    return IndiceBusca(trechos), dados


def ficha_pronta(pergunta: str, citar_titulo: bool = False) -> tuple[str, str] | None:
    """(texto, fonte) da ficha que responde à pergunta, ou None se nenhuma bate bem.

    ``citar_titulo``: só vale se a pergunta tiver todas as palavras do título.
    """
    termos = _assunto(pergunta)
    if not termos:
        return None
    modo = _pede_modo(pergunta)
    indice, dados = _indice_fichas()
    melhor, nota_melhor = None, (0.0, False)
    for trecho in indice.trechos:
        _, perguntas = dados[trecho.documento_id]
        # uma palavra que a ficha não tem muda a pergunta ("o boto é perigoso?"): aí a IA responde com apoio
        if not termos <= _assunto(trecho.texto).union(*(p for p, _ in perguntas)):
            continue
        if citar_titulo and not perguntas[0][0] <= termos:
            continue
        # no empate, "como fazer" prefere a ficha de passo a passo
        nota = max((len(termos & p) / len(termos | p), m == modo) for p, m in perguntas)
        if nota > nota_melhor:
            melhor, nota_melhor = trecho, nota
    if melhor is None or nota_melhor[0] <= SEMELHANCA_FICHA:
        return None
    texto = dados[melhor.documento_id][0]["texto"]
    return re.sub(r" (?=\d\. [A-Z])", "\n", texto), melhor.fonte  # um passo por linha


def _apoio_das_fichas(pergunta: str) -> tuple[Resultado, ...]:
    """Ficha do mesmo assunto, para a IA não responder de memória."""
    termos = _assunto(pergunta)
    indice, dados = _indice_fichas()
    for r in indice.buscar(pergunta, k=5):
        comuns = termos & _assunto(r.trecho.texto)
        if termos and len(comuns) / len(termos) >= COBERTURA_MINIMA and any(termos & p for p, _ in dados[r.trecho.documento_id][1]):
            return (r,)
    return ()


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
    ficha = ficha_pronta(pergunta)
    if ficha:
        return Decisao(ficha[0], (ficha[1],))
    apoio = _apoio_das_fichas(pergunta) + _relevantes(pergunta, indice, COBERTURA_MINIMA)
    return Decisao(resultados=apoio[:2])


def _mudou_de_assunto(pergunta: str, indice: IndiceBusca) -> bool:
    """Pergunta curta, mas com todas as palavras num texto que não é de saúde (ex.: rios voadores)."""
    if "cobra" in normalizar(pergunta).split():  # "a cobra era grande" não é pedido de lenda
        return False
    if ficha_pronta(pergunta, citar_titulo=True):
        return True
    if len(set(tokenizar(pergunta))) < 2:  # "posso queimar?" ainda é sobre a picada
        return False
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
