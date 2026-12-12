"""Yara • Assistente educacional da Amazônia (PET/UFOPA).

Execute com:  streamlit run app.py
"""

import streamlit as st

from yara.ui.tema import aplicar_css, favicon

st.set_page_config(
    page_title="Yara • Assistente IA",
    page_icon=favicon(),
    layout="wide",
    initial_sidebar_state="auto",  # recolhida no celular, aberta no computador,
)

from yara.ui.contexto import registrar_paginas  # noqa: E402  (depois do set_page_config)
from yara.ui.navegacao import menu_lateral, paginas  # noqa: E402

aplicar_css()
pags = paginas()
registrar_paginas(pags)
pagina_atual = st.navigation(list(pags.values()), position="hidden")
menu_lateral(pags)
pagina_atual.run()
