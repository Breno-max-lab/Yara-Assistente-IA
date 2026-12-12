from yara.storage.local_repo import RepositorioLocal, nome_arquivo_limpo
from yara.storage.models import (
    STATUS_PENDENTE,
    STATUS_PUBLICADO,
    Documento,
    Feedback,
    Trecho,
    Video,
)


def test_popula_catalogo_inicial(tmp_path):
    repo = RepositorioLocal(tmp_path)
    videos = repo.listar_videos()
    assert {v.modulo for v in videos} == {"saude", "ambiental", "cultura"}
    assert all(v.status == STATUS_PUBLICADO for v in videos)


def test_crud_de_video_e_filtro_por_status(tmp_path):
    repo = RepositorioLocal(tmp_path, popular=False)
    video = repo.salvar_video(Video(modulo="saude", titulo="Lavar as mãos", status=STATUS_PENDENTE))
    assert repo.listar_videos("saude", STATUS_PUBLICADO) == []
    video.status = STATUS_PUBLICADO
    repo.salvar_video(video)
    assert [v.titulo for v in repo.listar_videos("saude", STATUS_PUBLICADO)] == ["Lavar as mãos"]
    assert len(repo.listar_videos()) == 1  # atualizou, não duplicou
    repo.remover_video(video.id)
    assert repo.obter_video(video.id) is None


def test_ids_de_video_sao_unicos(tmp_path):
    repo = RepositorioLocal(tmp_path, popular=False)
    ids = {repo.salvar_video(Video(modulo="cultura", titulo=f"v{i}")).id for i in range(20)}
    assert len(ids) == 20


def _trechos(n):
    return [Trecho(documento_id="", documento_nome="", ordem=i, texto=f"trecho {i}") for i in range(n)]


def test_documento_com_mesmo_nome_substitui_o_anterior(tmp_path):
    repo = RepositorioLocal(tmp_path, popular=False)
    repo.salvar_documento(Documento(nome="cartilha.pdf"), b"v1", _trechos(3))
    novo = repo.salvar_documento(Documento(nome="cartilha.pdf"), b"versao2", _trechos(2))
    assert [d.nome for d in repo.listar_documentos()] == ["cartilha.pdf"]
    assert len(repo.listar_trechos()) == 2
    assert repo.baixar_documento(novo) == b"versao2"
    assert all(t.documento_nome == "cartilha.pdf" for t in repo.listar_trechos())


def test_remover_documento_apaga_arquivo_e_trechos(tmp_path):
    repo = RepositorioLocal(tmp_path, popular=False)
    doc = repo.salvar_documento(Documento(nome="a.txt"), b"x", _trechos(2))
    repo.remover_documento(doc.id)
    assert repo.listar_documentos() == [] and repo.listar_trechos() == []
    assert list((tmp_path / "documentos").iterdir()) == []


def test_nome_de_arquivo_nao_escapa_da_pasta(tmp_path):
    assert nome_arquivo_limpo("../../etc/passwd") == "passwd"
    assert nome_arquivo_limpo("..\\..\\win.ini") == "win.ini"
    assert nome_arquivo_limpo("cartilha <saúde>.pdf") == "cartilha _saúde_.pdf"
    repo = RepositorioLocal(tmp_path, popular=False)
    doc = repo.salvar_documento(Documento(nome="../../fora.txt"), b"x", [])
    assert doc.nome == "fora.txt"
    assert not (tmp_path.parent / "fora.txt").exists()


def test_feedback(tmp_path):
    repo = RepositorioLocal(tmp_path, popular=False)
    repo.registrar_feedback(Feedback(pergunta="p", resposta="r", nota=0))
    itens = repo.listar_feedback()
    assert len(itens) == 1 and itens[0].nota == 0
