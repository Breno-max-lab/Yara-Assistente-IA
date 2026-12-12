"""Teste de fumaça: o app abre sem erros, mesmo sem nenhuma chave configurada."""

from streamlit.testing.v1 import AppTest


def test_app_abre_sem_chaves():
    app = AppTest.from_file("../app.py", default_timeout=60).run()
    assert not app.exception
    assert any("Olá! Eu sou a Yara" in m.value for m in app.markdown)
    assert any("GROQ_API_KEY" in i.value for i in app.info)
