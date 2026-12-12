"""Testa o repositório do Supabase com um cliente falso (sem rede)."""

from yara.config import Settings
from yara.storage.models import Documento, Trecho, Video
from yara.storage.supabase_repo import RepositorioSupabase


class Consulta:
    def __init__(self, banco, tabela):
        self.banco, self.tabela = banco, tabela
        self.filtros, self.acao, self.dados, self.intervalo = [], "select", None, None

    def select(self, *_):
        return self

    def eq(self, coluna, valor):
        self.filtros.append((coluna, valor))
        return self

    def order(self, *_, **__):
        return self

    def limit(self, *_):
        return self

    def range(self, inicio, fim):
        self.intervalo = (inicio, fim)
        return self

    def insert(self, dados):
        self.acao, self.dados = "insert", dados
        return self

    def upsert(self, dados):
        self.acao, self.dados = "upsert", dados
        return self

    def delete(self):
        self.acao = "delete"
        return self

    def _casa(self, linha):
        return all(linha.get(c) == v for c, v in self.filtros)

    def execute(self):
        linhas = self.banco.setdefault(self.tabela, [])
        if self.acao in ("insert", "upsert"):
            novos = self.dados if isinstance(self.dados, list) else [self.dados]
            if self.acao == "upsert":
                ids = {n.get("id") for n in novos}
                linhas[:] = [linha for linha in linhas if linha.get("id") not in ids]
            linhas.extend(dict(n) for n in novos)
            return type("R", (), {"data": novos})
        if self.acao == "delete":
            removidos = [linha for linha in linhas if self._casa(linha)]
            linhas[:] = [linha for linha in linhas if not self._casa(linha)]
            if self.tabela == "documentos":  # ON DELETE CASCADE
                ids = {r["id"] for r in removidos}
                trechos = self.banco.setdefault("documento_trechos", [])
                trechos[:] = [t for t in trechos if t["documento_id"] not in ids]
            return type("R", (), {"data": removidos})
        resultado = [dict(linha) for linha in linhas if self._casa(linha)]
        if self.tabela == "documento_trechos":
            nomes = {d["id"]: d["nome"] for d in self.banco.get("documentos", [])}
            for linha in resultado:
                linha["documentos"] = {"nome": nomes.get(linha["documento_id"], "")}
        if self.intervalo:
            resultado = resultado[self.intervalo[0] : self.intervalo[1] + 1]
        return type("R", (), {"data": resultado})


class Bucket:
    def __init__(self, arquivos):
        self.arquivos = arquivos

    def upload(self, caminho, conteudo, opcoes=None):
        self.arquivos[caminho] = conteudo

    def download(self, caminho):
        return self.arquivos[caminho]

    def remove(self, caminhos):
        for caminho in caminhos:
            self.arquivos.pop(caminho, None)


class ClienteFalso:
    def __init__(self):
        self.banco, self.arquivos = {}, {}
        self.storage = type("S", (), {"from_": lambda _s, _b: Bucket(self.arquivos)})()

    def table(self, nome):
        return Consulta(self.banco, nome)


def _repo():
    cliente = ClienteFalso()
    return RepositorioSupabase(Settings(supabase_url="x", supabase_key="y"), client=cliente), cliente


def test_videos_upsert_e_filtro():
    repo, _ = _repo()
    video = repo.salvar_video(Video(modulo="saude", titulo="A", status="pendente"))
    video.status = "publicado"
    repo.salvar_video(video)
    assert [v.titulo for v in repo.listar_videos("saude", "publicado")] == ["A"]
    repo.remover_video(video.id)
    assert repo.listar_videos() == []


def test_documento_salva_arquivo_trechos_e_substitui_por_nome():
    repo, cliente = _repo()
    trechos = [Trecho(documento_id="", documento_nome="", ordem=i, texto=f"t{i}", pagina=1) for i in range(450)]
    doc = repo.salvar_documento(Documento(nome="../Cartilha Saúde.pdf"), b"%PDF", trechos)
    assert doc.nome == "Cartilha Saúde.pdf"
    assert doc.caminho == f"{doc.id}.pdf"  # chave ASCII no Storage
    assert cliente.arquivos == {doc.caminho: b"%PDF"}
    lidos = repo.listar_trechos()
    assert len(lidos) == 450 and lidos[0].documento_nome == "Cartilha Saúde.pdf"
    assert repo.baixar_documento(doc) == b"%PDF"

    repo.salvar_documento(Documento(nome="Cartilha Saúde.pdf"), b"%PDF2", trechos[:5])
    assert len(repo.listar_documentos()) == 1
    assert len(repo.listar_trechos()) == 5
    assert list(cliente.arquivos.values()) == [b"%PDF2"]


def test_listar_trechos_pagina(monkeypatch):
    import yara.storage.supabase_repo as modulo

    monkeypatch.setattr(modulo, "TAMANHO_PAGINA", 7)
    repo, _ = _repo()
    trechos = [Trecho(documento_id="", documento_nome="", ordem=i, texto=f"t{i}") for i in range(20)]
    repo.salvar_documento(Documento(nome="a.txt"), b"x", trechos)
    assert [t.ordem for t in repo.listar_trechos()] == list(range(20))


def test_remover_documento():
    repo, cliente = _repo()
    doc = repo.salvar_documento(Documento(nome="a.txt"), b"x", [Trecho("", "", 0, "texto")])
    repo.remover_documento(doc.id)
    assert repo.listar_documentos() == [] and repo.listar_trechos() == [] and cliente.arquivos == {}
