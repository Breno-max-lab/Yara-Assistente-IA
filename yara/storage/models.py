"""Estruturas de dados usadas pela Yara."""

from __future__ import annotations

import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any

STATUS_PUBLICADO = "publicado"
STATUS_PENDENTE = "pendente"
STATUS_VALIDOS = (STATUS_PUBLICADO, STATUS_PENDENTE)


def agora_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def novo_id() -> str:
    return str(uuid.uuid4())


@dataclass
class Video:
    modulo: str
    titulo: str
    categoria: str = "Geral"
    duracao: str = ""
    descricao: str = ""
    video_url: str | None = None
    topicos_chave: list[str] = field(default_factory=list)
    perguntas_rapidas: list[str] = field(default_factory=list)
    status: str = STATUS_PENDENTE
    origem: str = "manual"
    criado_por: str = ""
    id: str = field(default_factory=novo_id)
    criado_em: str = field(default_factory=agora_iso)

    @classmethod
    def de_dict(cls, dados: dict[str, Any]) -> "Video":
        campos = {k: dados[k] for k in cls.__dataclass_fields__ if k in dados and dados[k] is not None}
        campos["topicos_chave"] = list(campos.get("topicos_chave") or [])
        campos["perguntas_rapidas"] = list(campos.get("perguntas_rapidas") or [])
        campos["video_url"] = dados.get("video_url") or None
        return cls(**campos)

    def para_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Documento:
    nome: str
    tamanho_bytes: int = 0
    total_trechos: int = 0
    caminho: str = ""
    criado_por: str = ""
    id: str = field(default_factory=novo_id)
    criado_em: str = field(default_factory=agora_iso)

    @classmethod
    def de_dict(cls, dados: dict[str, Any]) -> "Documento":
        return cls(**{k: dados[k] for k in cls.__dataclass_fields__ if k in dados and dados[k] is not None})

    def para_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Trecho:
    """Pedaço de um documento usado na busca (RAG)."""

    documento_id: str
    documento_nome: str
    ordem: int
    texto: str
    pagina: int | None = None
    embedding: list[float] | None = None

    @property
    def fonte(self) -> str:
        return f"{self.documento_nome}, p. {self.pagina}" if self.pagina else self.documento_nome

    @classmethod
    def de_dict(cls, dados: dict[str, Any]) -> "Trecho":
        return cls(
            documento_id=str(dados["documento_id"]),
            documento_nome=dados.get("documento_nome", ""),
            ordem=int(dados.get("ordem", 0)),
            texto=dados.get("texto", ""),
            pagina=dados.get("pagina"),
            embedding=list(dados["embedding"]) if dados.get("embedding") else None,
        )

    def para_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Feedback:
    pergunta: str
    resposta: str
    nota: int  # 1 = gostei, 0 = não gostei
    modo: str = "chat"
    id: str = field(default_factory=novo_id)
    criado_em: str = field(default_factory=agora_iso)

    @classmethod
    def de_dict(cls, dados: dict[str, Any]) -> "Feedback":
        return cls(**{k: dados[k] for k in cls.__dataclass_fields__ if k in dados and dados[k] is not None})

    def para_dict(self) -> dict[str, Any]:
        return asdict(self)
