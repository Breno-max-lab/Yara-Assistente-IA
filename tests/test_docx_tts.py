import io

from docx import Document

from yara.services.docx_export import gerar_docx, nome_arquivo_seguro
from yara.services.tts import limpar_texto_para_fala

MATERIAL = """# Plano de Aula
## Objetivos
- Entender o **ciclo da água**
1. Acolhimento
2. Prática

| Etapa | Tempo |
|-------|-------|
| Roda  | 10 min |

---
Texto final com *ênfase*.
"""


def test_docx_tem_titulos_listas_e_tabela():
    doc = Document(io.BytesIO(gerar_docx("Plano: Água", MATERIAL)))
    textos = [p.text for p in doc.paragraphs]
    assert "Plano: Água" in textos and "Objetivos" in textos
    assert "Entender o ciclo da água" in textos
    assert "Acolhimento" in textos
    assert not any("**" in t or "|" in t for t in textos)
    assert len(doc.tables) == 1 and doc.tables[0].cell(1, 1).text == "10 min"


def test_nome_arquivo_seguro():
    assert nome_arquivo_seguro("Avaliação - Ciências (Água/Rios)", "docx") == "avaliacao_ciencias_agua_rios.docx"
    assert nome_arquivo_seguro("???", "txt") == "material.txt"


def test_texto_para_fala_sem_markdown_e_citacoes():
    falado = limpar_texto_para_fala("**Atenção:** use 2 gotas [cartilha.pdf, p. 3].\n- Item `x`")
    assert falado == "Atenção: use 2 gotas . Item x"
