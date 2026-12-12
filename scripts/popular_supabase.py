"""Carrega o catálogo inicial de vídeos no Supabase (só se a tabela estiver vazia).

Uso:  python -m scripts.popular_supabase
"""

from yara.config import get_settings
from yara.storage.seed import carregar_videos_iniciais
from yara.storage.supabase_repo import RepositorioSupabase


def main() -> None:
    settings = get_settings()
    if not settings.usa_supabase:
        raise SystemExit("Defina SUPABASE_URL e SUPABASE_KEY no .env antes de rodar este script.")
    repo = RepositorioSupabase(settings)
    if repo.listar_videos():
        print("A tabela 'videos' já tem conteúdo. Nada foi alterado.")
        return
    videos = carregar_videos_iniciais()
    for video in videos:
        repo.salvar_video(video)
    print(f"{len(videos)} vídeos iniciais cadastrados.")


if __name__ == "__main__":
    main()
