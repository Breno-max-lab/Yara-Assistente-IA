import io
import json
import wave

import httpx
import numpy as np
import pytest

from yara.config import SEED_DIR, get_settings
from yara.offline.motores import OllamaCliente, VozOffline, preparar_audio
from yara.offline.respostas import (
    RESPOSTA_SEM_FONTE,
    carregar_fichas,
    carregar_respostas,
    continua_assunto,
    decidir,
    ficha_pronta,
    trechos_dos_videos,
)
from yara.services.llm import LLMError, LLMService
from yara.services.rag import IndiceBusca
from yara.services.speech import TranscricaoError
from yara.services.tts import formato_audio
from yara.storage.models import Trecho
from yara.storage.seed import carregar_videos_iniciais

FICHAS = IndiceBusca(trechos_dos_videos(carregar_videos_iniciais()))


def test_modo_offline_ignora_chaves_da_nuvem(monkeypatch):
    for chave in ("GROQ_API_KEY", "SUPABASE_URL", "SUPABASE_KEY", "GEMINI_API_KEY"):
        monkeypatch.setenv(chave, "valor")
    monkeypatch.setenv("YARA_MODO", "offline")
    get_settings.cache_clear()
    s = get_settings()
    assert s.offline and not s.usa_supabase and not s.usa_embeddings and not s.groq_api_key


@pytest.mark.parametrize(
    ("pergunta", "esperada"),
    [
        ("Meu filho foi picado por uma cobra. O que eu faço?", "picada_cobra"),
        ("a cobra mordeu meu pé", "picada_cobra"),
        ("pisei numa arraia", "arraia"),
        ("Como tratar a água do rio para beber?", "agua"),
        ("como tratar a água do rio para bebê", "agua"),  # como o Vosk escreve
        ("Estou com febre alta e dor no corpo. Que remédio eu tomo?", "febre"),
        ("meu bebê está com diarreia", "diarreia"),
        ("queimei a mão no fogão", "queimadura"),
    ],
)
def test_saude_usa_resposta_pronta(pergunta, esperada):
    item = next(i for i in carregar_respostas() if i["id"] == esperada)
    assert decidir(pergunta, FICHAS).texto == item["texto"]


@pytest.mark.parametrize(
    "pergunta",
    ["qual a dose de dipirona para criança?", "estou com dor de dente", "sal e vinagre cura ferida?", "estou grávida e sangrando"],
)
def test_saude_sem_fonte_nao_chega_na_ia(pergunta):
    assert decidir(pergunta, FICHAS).texto == RESPOSTA_SEM_FONTE


@pytest.mark.parametrize(
    ("pergunta", "ficha"),
    [
        ("O que são os rios voadores da Amazônia?", "Rios Voadores"),
        ("o curupira tem cabelo vermelho?", "Curupira"),
    ],
)
def test_outros_temas_vao_para_a_ia_com_apoio(pergunta, ficha):
    decisao = decidir(pergunta, FICHAS)
    assert not decisao.texto and not decisao.saude
    assert ficha in decisao.resultados[0].trecho.documento_nome


def test_assunto_sem_texto_vai_para_a_ia_sem_apoio():
    decisao = decidir("Pesquei 12 peixes e dei 5. Com quantos fiquei?", IndiceBusca([]))
    assert not decisao.texto and not decisao.resultados


def _sem_espacos(texto):
    return "".join(texto.split())


def test_toda_pergunta_aprovada_abre_a_propria_ficha():
    for ficha in carregar_fichas():
        for pergunta in ficha["perguntas"] + ficha["variacoes"]:
            decisao = decidir(pergunta, FICHAS)
            assert _sem_espacos(decisao.texto) == _sem_espacos(ficha["texto"]), pergunta
            assert ficha["fonte"] in decisao.fontes[0] and not decisao.saude


def test_fichas_de_saude_continuam_desligadas():
    todas = json.loads((SEED_DIR / "fichas.json").read_text(encoding="utf-8"))
    saude = [f for f in todas if f["modulo"] == "saude"]
    assert len(saude) == 10 and not any(f["aprovado"] for f in saude)
    assert len(carregar_fichas()) == 30
    for ficha in saude:
        for pergunta in ficha["perguntas"]:
            assert ficha["texto"] not in decidir(pergunta, FICHAS).texto
            assert ficha_pronta(pergunta) is None


@pytest.mark.parametrize("pergunta", ["como fazer farinha?", "o boto é perigoso?", "quanto é 7 vezes 8?", "som do M", "bom dia"])
def test_ficha_nao_responde_outra_pergunta(pergunta):
    assert ficha_pronta(pergunta) is None


def test_lenda_nao_vira_conselho_de_saude():
    assert decidir("o encantado deixa a pessoa doente?", FICHAS).texto == RESPOSTA_SEM_FONTE


@pytest.mark.parametrize("pergunta", ["posso queimar?", "e a água?", "posso passar terra?", "e o fogo?", "e com peixe?", "a cobra era grande"])
def test_ficha_nao_interrompe_emergencia(pergunta):
    cobra = decidir("cobra picou meu pai", FICHAS).texto
    assert cobra in decidir(pergunta, FICHAS, anterior=cobra).texto


def test_continuacao_de_saude_nao_chega_na_ia():
    assert continua_assunto("e se piorar?") and continua_assunto("posso amarrar?")
    assert not continua_assunto("Conte a história do boto nas festas ribeirinhas")
    cobra = decidir("cobra picou meu pai", FICHAS).texto
    repetida = decidir("posso amarrar?", FICHAS, anterior=cobra)
    assert repetida.saude and cobra in repetida.texto
    assert decidir("e agora?", FICHAS, anterior=repetida.texto).texto == repetida.texto  # não acumula
    assert decidir("posso beber?", FICHAS, anterior=cobra).saude
    assert decidir("posso amarrar?", FICHAS, anterior=RESPOSTA_SEM_FONTE).texto == RESPOSTA_SEM_FONTE
    assert decidir("posso beber?", FICHAS, tema_saude=True).saude


def test_mudar_de_assunto_depois_de_saude():
    cobra = decidir("cobra picou meu pai", FICHAS).texto
    assert not decidir("O que são os rios voadores?", FICHAS, anterior=cobra).saude
    assert not decidir("Quem é o Curupira?", FICHAS, anterior=cobra).saude


def test_saude_mostra_trecho_da_cartilha_sem_reescrever():
    texto = "Para dor de dente, escove com cuidado e procure o dentista do posto de saúde."
    decisao = decidir("estou com dor de dente", IndiceBusca([Trecho("1", "dentes.pdf", 0, texto, pagina=2)]))
    assert texto in decisao.texto and decisao.fontes == ("dentes.pdf, p. 2",)


def test_todas_as_respostas_tem_fonte():
    for item in carregar_respostas():
        assert item["texto"] and item["fonte"] and item["url"].startswith("https://") and item["gatilhos"]


def _llm(resposta):
    return LLMService("", "modelo", client=OllamaCliente(transporte=httpx.MockTransport(resposta)))


def test_ollama_responde_em_pedacos():
    linhas = "\n".join(json.dumps({"message": {"content": p}}) for p in ("Olá", ", tudo bem?"))
    llm = _llm(lambda r: httpx.Response(200, text=linhas))
    pergunta = [{"role": "user", "content": "oi"}]
    assert "".join(llm.gerar_stream(pergunta, modo="offline")) == "Olá, tudo bem?"
    assert llm.gerar(pergunta, modo="offline") == "Olá, tudo bem?"


def test_ollama_desligado_ou_sem_modelo_avisa():
    def desligado(_):
        raise httpx.ConnectError("recusado")

    pergunta = [{"role": "user", "content": "oi"}]
    with pytest.raises(LLMError, match="Ollama"):
        _llm(desligado).gerar(pergunta)
    with pytest.raises(LLMError, match="ollama pull modelo"):
        list(_llm(lambda r: httpx.Response(404)).gerar_stream(pergunta))


def test_voz_sem_modelo_avisa(tmp_path):
    servico = VozOffline(tmp_path / "a", tmp_path / "b")
    assert not servico.disponivel
    with pytest.raises(TranscricaoError):
        servico.transcrever(b"x")


def test_formato_audio():
    assert formato_audio(b"RIFF1234") == "audio/wav"
    assert formato_audio(b"ID3") == "audio/mp3"


@pytest.mark.parametrize(
    ("pergunta", "trechos"),
    [
        ("Qual é a capital do Pará?", ["Belém"]),
        ("capital do mato grosso do sul", ["Campo Grande"]),
        ("Qual a capital do Brasil?", ["Brasília"]),
        ("Quais as capitais dos estados do Brasil?", ["Belém", "Rio Branco", "Florianópolis", "Brasília"]),
    ],
)
def test_capitais(pergunta, trechos):
    texto = decidir(pergunta, FICHAS).texto
    assert all(t in texto for t in trechos)


def test_sao_27_capitais():
    assert sum(len(r) for r in json.loads((SEED_DIR / "capitais.json").read_text(encoding="utf-8")).values()) == 27


def _wav(som, taxa=16000):
    saida = io.BytesIO()
    with wave.open(saida, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(taxa)
        w.writeframes((som * 32767).astype("<i2").tobytes())
    return saida.getvalue()


def test_audio_baixo_e_com_pausas_e_corrigido():
    fala = 0.02 * np.sin(np.arange(16000) * 0.2)
    som = preparar_audio(_wav(np.concatenate([np.zeros(16000 * 5), fala, np.zeros(16000 * 5)])))
    assert 1.0 <= len(som) / 16000 < 2.0  # sobrou só a fala
    assert np.abs(som).max() > 0.5  # era 0,02
    assert len(preparar_audio(_wav(np.repeat(fala, 3), 48000))) == pytest.approx(16000, rel=0.1)


def test_audio_mudo_ou_invalido_avisa():
    for audio in (_wav(np.zeros(16000)), _wav(np.zeros(10)), b"nao e audio"):
        with pytest.raises(TranscricaoError):
            preparar_audio(audio)
