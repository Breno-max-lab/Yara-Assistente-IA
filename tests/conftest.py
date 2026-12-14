import pytest

from yara.config import get_settings

CHAVES = (
    "GROQ_API_KEY", "SUPABASE_URL", "SUPABASE_KEY", "SUPABASE_ANON_KEY",
    "GEMINI_API_KEY", "PROFESSOR_SENHA_HASH", "LLM_MODEL",
    "YARA_MODO", "YARA_MODELOS_DIR", "LLM_MODEL_OFFLINE", "OLLAMA_URL",
)


@pytest.fixture(autouse=True)
def ambiente_limpo(monkeypatch, tmp_path):
    """Cada teste roda sem chaves reais e com uma pasta de dados temporária."""
    for chave in CHAVES:
        monkeypatch.setenv(chave, "")
    monkeypatch.setenv("YARA_DATA_DIR", str(tmp_path / "dados"))
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()
