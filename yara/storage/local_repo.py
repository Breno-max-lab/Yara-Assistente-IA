"""Repositório em arquivos locais (JSON + pasta).

Serve para desenvolvimento e testes. ATENÇÃO: em hospedagens gratuitas
(Render, Streamlit Cloud) o disco é apagado a cada reinício, por isso em
produção use o Supabase.
"""

from __future__ import annotations

import json
import re
import threading
from pathlib import Path

from yara.storage.models import Documento, Feedback, Trecho, Video
from yara.storage.seed import carregar_videos_iniciais

_TRAVA = threading.Lock()


def nome_arquivo_limpo(nome: str) -> str:
    """Remove pastas e caracteres perigosos do nome enviado pelo usuário."""
    base = Path(nome.replace("\\", "/")).name
    base = re.sub(r"[^\w.\- ]", "_", base).strip(" .")
    return base[:120] or "documento"


class RepositorioLocal:
    nome_backend = "local"
    persistente = False

    def __init__(self, pasta: Path, popular: bool = True):
        self.pasta = Path(pasta)
        self.pasta_docs = self.pasta / "documentos"
        self.arquivo = self.pasta / "banco.json"
        self.pasta_docs.mkdir(parents=True, exist_ok=True)
        if not self.arquivo.exists():
            videos = [v.para_dict() for v in carregar_videos_iniciais()] if popular else []
            self._gravar({"videos": videos, "documentos": [], "trechos": [], "feedback": []})

    # ---------------------------------------------------------------- internos
    def _ler(self) -> dict:
        return json.loads(self.arquivo.read_text(encoding="utf-8"))

    def _gravar(self, dados: dict) -> None:
        temporario = self.arquivo.with_suffix(".tmp")
        temporario.write_text(json.dumps(dados, ensure_ascii=False, indent=1), encoding="utf-8")
        temporario.replace(self.arquivo)

    # ------------------------------------------------------------------ vídeos
    def listar_videos(self, modulo: str | None = None, status: str | None = None) -> list[Video]:
        videos = [Video.de_dict(v) for v in self._ler()["videos"]]
        if modulo:
            videos = [v for v in videos if v.modulo == modulo]
        if status:
            videos = [v for v in videos if v.status == status]
        return sorted(videos, key=lambda v: v.criado_em, reverse=True)

    def obter_video(self, video_id: str) -> Video | None:
        return next((v for v in self.listar_videos() if v.id == video_id), None)

    def salvar_video(self, video: Video) -> Video:
        with _TRAVA:
            dados = self._ler()
            dados["videos"] = [v for v in dados["videos"] if v["id"] != video.id]
            dados["videos"].append(video.para_dict())
            self._gravar(dados)
        return video

    def remover_video(self, video_id: str) -> None:
        with _TRAVA:
            dados = self._ler()
            dados["videos"] = [v for v in dados["videos"] if v["id"] != video_id]
            self._gravar(dados)

    # -------------------------------------------------------------- documentos
    def listar_documentos(self) -> list[Documento]:
        docs = [Documento.de_dict(d) for d in self._ler()["documentos"]]
        return sorted(docs, key=lambda d: d.nome.lower())

    def salvar_documento(self, documento: Documento, conteudo: bytes, trechos: list[Trecho]) -> Documento:
        documento.nome = nome_arquivo_limpo(documento.nome)
        with _TRAVA:
            dados = self._ler()
            antigos = {d["id"] for d in dados["documentos"] if d["nome"] == documento.nome}
            dados["documentos"] = [d for d in dados["documentos"] if d["id"] not in antigos]
            dados["trechos"] = [t for t in dados["trechos"] if t["documento_id"] not in antigos]

            caminho = self.pasta_docs / f"{documento.id}_{documento.nome}"
            caminho.write_bytes(conteudo)
            documento.caminho = caminho.name
            documento.tamanho_bytes = len(conteudo)
            documento.total_trechos = len(trechos)

            dados["documentos"].append(documento.para_dict())
            for trecho in trechos:
                trecho.documento_id = documento.id
                trecho.documento_nome = documento.nome
                dados["trechos"].append(trecho.para_dict())
            self._gravar(dados)
        return documento

    def remover_documento(self, documento_id: str) -> None:
        with _TRAVA:
            dados = self._ler()
            for doc in dados["documentos"]:
                if doc["id"] == documento_id and doc.get("caminho"):
                    (self.pasta_docs / Path(doc["caminho"]).name).unlink(missing_ok=True)
            dados["documentos"] = [d for d in dados["documentos"] if d["id"] != documento_id]
            dados["trechos"] = [t for t in dados["trechos"] if t["documento_id"] != documento_id]
            self._gravar(dados)

    def baixar_documento(self, documento: Documento) -> bytes:
        caminho = self.pasta_docs / Path(documento.caminho).name
        return caminho.read_bytes() if caminho.exists() else b""

    def listar_trechos(self) -> list[Trecho]:
        return [Trecho.de_dict(t) for t in self._ler()["trechos"]]

    # -------------------------------------------------------------- feedback
    def registrar_feedback(self, feedback: Feedback) -> None:
        with _TRAVA:
            dados = self._ler()
            dados["feedback"].append(feedback.para_dict())
            self._gravar(dados)

    def listar_feedback(self, limite: int = 200) -> list[Feedback]:
        itens = [Feedback.de_dict(f) for f in self._ler()["feedback"]]
        return sorted(itens, key=lambda f: f.criado_em, reverse=True)[:limite]
