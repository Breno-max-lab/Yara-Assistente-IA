"""Camada de dados: escolhe Supabase (produção) ou arquivos locais (desenvolvimento)."""

from __future__ import annotations

from yara.config import Settings
from yara.storage.base import Repositorio


def criar_repositorio(settings: Settings) -> Repositorio:
    if settings.usa_supabase:
        from yara.storage.supabase_repo import RepositorioSupabase

        return RepositorioSupabase(settings)
    from yara.storage.local_repo import RepositorioLocal

    return RepositorioLocal(settings.local_data_dir)
