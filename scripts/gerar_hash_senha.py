"""Gera o PROFESSOR_SENHA_HASH usado no modo local (sem Supabase).

Uso:  python -m scripts.gerar_hash_senha
"""

import getpass

from yara.services.auth import gerar_hash_senha


def main() -> None:
    senha = getpass.getpass("Nova senha do professor: ")
    if len(senha) < 8:
        raise SystemExit("Use pelo menos 8 caracteres.")
    if senha != getpass.getpass("Repita a senha: "):
        raise SystemExit("As senhas não conferem.")
    print("\nCopie a linha abaixo para o .env ou para os Secrets da hospedagem:\n")
    print(f'PROFESSOR_SENHA_HASH="{gerar_hash_senha(senha)}"')


if __name__ == "__main__":
    main()
