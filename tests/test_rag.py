from yara.services.rag import (
    IndiceBusca,
    dividir_em_trechos,
    fontes_unicas,
    montar_contexto,
    processar_documento,
    tokenizar,
)
from yara.storage.models import Trecho

CARTILHA = (
    "Tratamento da água. Para tratar a água de beber, coloque 2 gotas de hipoclorito de sódio em cada litro "
    "e espere 30 minutos. Guarde a água em recipiente limpo e tampado.\n\n"
)
DENGUE = "O mosquito da dengue coloca ovos em água parada, como baldes, pneus e cascas de coco. Elimine os criadouros."
LENDA = "A lenda do boto conta que nas noites de festa ele vira um rapaz elegante de chapéu branco."


def _trecho(texto, nome, pagina=None, ordem=0, embedding=None):
    return Trecho(documento_id=nome, documento_nome=nome, ordem=ordem, texto=texto, pagina=pagina, embedding=embedding)


def test_tokenizar_remove_acentos_stopwords_e_plural():
    tokens = tokenizar("Os mosquitos da Dengue e a água")
    assert "mosquit" in tokens
    assert "dengu" in tokens or "dengue" in tokens
    assert "agua" in tokens
    assert "os" not in tokens and "da" not in tokens


def test_divisao_respeita_tamanho_e_nao_perde_conteudo():
    texto = " ".join(f"Frase número {i} sobre o rio Tapajós." for i in range(200))
    trechos = dividir_em_trechos([(1, texto)], tamanho=300, sobreposicao=60)
    assert len(trechos) > 5
    assert all(len(t) <= 300 for _, t in trechos)
    assert all(p == 1 for p, _ in trechos)
    assert "Frase número 199" in trechos[-1][1]


def test_frase_gigante_e_quebrada():
    trechos = dividir_em_trechos([(None, "a" * 2500)], tamanho=900, sobreposicao=100)
    assert all(len(t) <= 900 for _, t in trechos)
    assert len(trechos) >= 3


def test_processar_txt():
    trechos = processar_documento("cartilha.txt", (CARTILHA + DENGUE).encode("utf-8"))
    assert trechos and trechos[0].documento_nome == "cartilha.txt"
    assert trechos[0].pagina is None and trechos[0].embedding is None


def test_busca_encontra_o_trecho_certo():
    indice = IndiceBusca([_trecho(CARTILHA, "saude.pdf", 2), _trecho(DENGUE, "dengue.txt"), _trecho(LENDA, "lendas.md")])
    resultados = indice.buscar("Quantas gotas de hipoclorito por litro de água?")
    assert resultados[0].trecho.documento_nome == "saude.pdf"
    assert indice.buscar("onde o mosquito põe ovos")[0].trecho.documento_nome == "dengue.txt"


def test_busca_sem_relacao_nao_devolve_nada():
    indice = IndiceBusca([_trecho(CARTILHA, "saude.pdf")])
    assert indice.buscar("campeonato de futebol europeu") == []
    assert IndiceBusca([]).buscar("água") == []


def test_contexto_cita_fonte_com_pagina():
    indice = IndiceBusca([_trecho(CARTILHA, "saude.pdf", 3)])
    resultados = indice.buscar("hipoclorito")
    contexto = montar_contexto(resultados)
    assert "[saude.pdf, p. 3]" in contexto
    assert fontes_unicas(resultados) == ["saude.pdf, p. 3"]
    assert montar_contexto([]) == ""


class EmbedderFalso:
    """Vetores 2D: eixo 0 = saúde, eixo 1 = cultura."""

    def embed_documentos(self, textos):
        return [self.embed_consulta(t) for t in textos]

    def embed_consulta(self, texto):
        t = texto.lower()
        return [1.0, 0.0] if any(p in t for p in ("água", "agua", "doença", "beber", "hipoclorito")) else [0.0, 1.0]


def test_busca_semantica_acha_sem_palavras_em_comum():
    embedder = EmbedderFalso()
    trechos = [
        _trecho(CARTILHA, "saude.pdf", embedding=embedder.embed_consulta(CARTILHA)),
        _trecho(LENDA, "lendas.md", embedding=embedder.embed_consulta(LENDA)),
    ]
    indice = IndiceBusca(trechos, embedder)
    assert indice.tem_embeddings
    # "doença" e "beber" não aparecem como termos BM25 úteis; só a busca semântica liga ao trecho de saúde
    resultados = indice.buscar("como evitar doença ao beber")
    assert resultados[0].trecho.documento_nome == "saude.pdf"


def test_falha_no_embedder_cai_para_bm25():
    class Quebrado(EmbedderFalso):
        def embed_consulta(self, texto):
            raise RuntimeError("API fora do ar")

    trechos = [_trecho(CARTILHA, "saude.pdf", embedding=[1.0, 0.0])]
    assert IndiceBusca(trechos, Quebrado()).buscar("hipoclorito")[0].trecho.documento_nome == "saude.pdf"
