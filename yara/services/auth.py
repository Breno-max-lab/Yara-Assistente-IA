"""Login da Área do Professor.

* Com Supabase: e-mail e senha do Supabase Auth; o usuário também precisa
  estar na tabela ``professores`` (lista de autorizados).
* Sem Supabase (modo local): uma senha única, guardada apenas como hash em
  ``PROFESSOR_SENHA_HASH`` (gere com ``python -m scripts.gerar_hash_senha``).
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
from dataclasses import dataclass

from yara.config import Settings

_N, _R, _P = 2**14, 8, 1


class AuthError(RuntimeError):
    """Problema de configuração do login (não é senha errada)."""


@dataclass(frozen=True)
class Professor:
    id: str
    nome: str
    email: str = ""


def gerar_hash_senha(senha: str) -> str:
    sal = secrets.token_bytes(16)
    chave = hashlib.scrypt(senha.encode(), salt=sal, n=_N, r=_R, p=_P, dklen=32)
    b64 = lambda b: base64.b64encode(b).decode()  # noqa: E731
    return f"scrypt${_N}${_R}${_P}${b64(sal)}${b64(chave)}"


def verificar_senha(senha: str, hash_armazenado: str) -> bool:
    try:
        algoritmo, n, r, p, sal_b64, chave_b64 = hash_armazenado.split("$")
        if algoritmo != "scrypt":
            return False
        sal = base64.b64decode(sal_b64)
        esperado = base64.b64decode(chave_b64)
        calculado = hashlib.scrypt(senha.encode(), salt=sal, n=int(n), r=int(r), p=int(p), dklen=len(esperado))
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(calculado, esperado)


def login_configurado(settings: Settings) -> bool:
    return settings.usa_supabase or bool(settings.professor_senha_hash)


def autenticar(settings: Settings, email: str, senha: str, repositorio=None) -> Professor | None:
    """Devolve o professor autenticado ou None se e-mail/senha estiverem errados."""
    if not senha:
        return None
    if settings.usa_supabase:
        return _autenticar_supabase(settings, email, senha, repositorio)
    if not settings.professor_senha_hash:
        raise AuthError(
            "O login do professor ainda não foi configurado. Defina PROFESSOR_SENHA_HASH "
            "(ou conecte o Supabase) — veja o README."
        )
    if verificar_senha(senha, settings.professor_senha_hash):
        return Professor(id="local", nome="Professor(a)", email=email.strip())
    return None


def _autenticar_supabase(settings: Settings, email: str, senha: str, repositorio) -> Professor | None:
    from supabase import create_client

    # Um cliente novo a cada login, para que a sessão de um usuário nunca
    # fique compartilhada com outro visitante do app.
    cliente = create_client(settings.supabase_url, settings.supabase_anon_key or settings.supabase_key)
    try:
        resposta = cliente.auth.sign_in_with_password({"email": email.strip(), "password": senha})
    except Exception:
        return None
    usuario = getattr(resposta, "user", None)
    if usuario is None:
        return None
    try:
        autorizado = repositorio is not None and repositorio.eh_professor(usuario.id)
    finally:
        try:
            cliente.auth.sign_out()
        except Exception:
            pass
    if not autorizado:
        return None
    metadados = getattr(usuario, "user_metadata", None) or {}
    return Professor(id=usuario.id, nome=metadados.get("nome") or usuario.email or "Professor(a)", email=usuario.email or "")
