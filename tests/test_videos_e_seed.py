import json

from yara.config import SEED_DIR
from yara.seguranca import youtube_id
from yara.services.llm import LLMError
from yara.services.videos import criar_ficha
from yara.storage.models import STATUS_PENDENTE
from yara.storage.seed import carregar_videos_iniciais

ENCONTRADO = {"video_id": "abcdefghijk", "titulo": "Original", "url": "https://www.youtube.com/watch?v=abcdefghijk", "duracao": "4 min", "canal": "Canal"}


class LLMFalso:
    def __init__(self, dados=None, erro=None):
        self.dados, self.erro = dados, erro

    def gerar_json(self, instrucao):
        if self.erro:
            raise self.erro
        return self.dados


def test_ficha_gerada_pela_ia_fica_pendente():
    dados = {"titulo": "Lenda do Boto", "descricao": "Resumo.", "topicos_chave": ["a", "b", "c", "d"], "perguntas_rapidas": ["p1?"]}
    video = criar_ficha(LLMFalso(dados), ENCONTRADO, "Lendas", "cultura")
    assert video.status == STATUS_PENDENTE
    assert video.titulo == "Lenda do Boto" and video.topicos_chave == ["a", "b", "c"]
    assert video.origem == "busca_automatica"


def test_ficha_sem_ia_usa_dados_basicos():
    video = criar_ficha(LLMFalso(erro=LLMError("fora do ar")), ENCONTRADO, "Lendas", "cultura")
    assert video.titulo == "Original" and video.descricao and video.perguntas_rapidas
    assert video.status == STATUS_PENDENTE


def test_catalogo_inicial_nao_tem_links_falsos():
    """Os links antigos eram de clipes musicais sem relação com os temas; o catálogo inicial não deve tê-los."""
    proibidos = {"9bZkp7q19f0", "dQw4w9WgXcQ", "LXb3EKWsInQ"}
    for video in carregar_videos_iniciais():
        assert youtube_id(video.video_url) not in proibidos
        assert video.video_url is None or youtube_id(video.video_url)
        assert video.titulo and video.descricao and video.perguntas_rapidas


def test_catalogo_inicial_tem_videos_em_todos_os_modulos():
    videos = carregar_videos_iniciais()
    ids = [youtube_id(v.video_url) for v in videos]
    assert all(ids) and len(set(ids)) == len(ids)
    assert {v.modulo for v in videos} == {"saude", "ambiental", "cultura"}


def test_arquivos_seed_sao_json_valido():
    for nome in ("catalogo.json", "trilha_alfabetizacao.json"):
        assert json.loads((SEED_DIR / nome).read_text(encoding="utf-8"))
