"""Autoriza um usuário do Supabase Auth a entrar na Área do Professor.

Antes, crie o usuário em Supabase → Authentication → Users → "Add user"
(e-mail + senha). Depois rode:

    python -m scripts.adicionar_professor email@exemplo.com "Nome do Professor"
"""

import sys

from supabase import create_client
from yara.config import get_settings


def main() -> None:
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    email = sys.argv[1].strip().lower()
    nome = sys.argv[2] if len(sys.argv) > 2 else ""

    settings = get_settings()
    if not settings.usa_supabase:
        raise SystemExit("Defina SUPABASE_URL e SUPABASE_KEY no .env antes de rodar este script.")
    client = create_client(settings.supabase_url, settings.supabase_key)

    pagina = 1
    usuario = None
    while usuario is None:
        lista = client.auth.admin.list_users(page=pagina, per_page=200)
        if not lista:
            break
        usuario = next((u for u in lista if (u.email or "").lower() == email), None)
        pagina += 1
    if usuario is None:
        raise SystemExit(f"Usuário {email} não encontrado. Crie-o primeiro em Authentication → Users.")

    client.table("professores").upsert({"user_id": usuario.id, "nome": nome}).execute()
    print(f"{email} agora tem acesso à Área do Professor.")


if __name__ == "__main__":
    main()
