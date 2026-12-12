"""Exporta materiais em Markdown para Word (.docx) prontos para imprimir."""

from __future__ import annotations

import io
import re
import unicodedata

from docx import Document
from docx.shared import Pt

_NEGRITO = re.compile(r"(\*\*[^*]+\*\*)")
_NUMERADO = re.compile(r"^\d+[.)]\s+")
_SEPARADOR_TABELA = re.compile(r"^\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?$")


def _adicionar_texto_formatado(paragrafo, texto: str) -> None:
    """Escreve o texto respeitando **negrito** e removendo outras marcações."""
    for parte in _NEGRITO.split(texto):
        if not parte:
            continue
        if parte.startswith("**") and parte.endswith("**"):
            paragrafo.add_run(parte[2:-2]).bold = True
        else:
            paragrafo.add_run(parte.replace("*", "").replace("`", ""))


def _celulas(linha: str) -> list[str]:
    return [c.strip() for c in linha.strip().strip("|").split("|")]


def _adicionar_tabela(doc, linhas: list[str]) -> None:
    linhas = [ln for ln in linhas if not _SEPARADOR_TABELA.match(ln.strip())]
    if not linhas:
        return
    cabecalho = _celulas(linhas[0])
    tabela = doc.add_table(rows=0, cols=len(cabecalho))
    tabela.style = "Table Grid"
    for indice, linha in enumerate(linhas):
        valores = _celulas(linha)
        celulas = tabela.add_row().cells
        for i in range(len(cabecalho)):
            texto = valores[i] if i < len(valores) else ""
            paragrafo = celulas[i].paragraphs[0]
            _adicionar_texto_formatado(paragrafo, texto)
            if indice == 0:
                for run in paragrafo.runs:
                    run.bold = True


def gerar_docx(titulo: str, conteudo_markdown: str) -> bytes:
    doc = Document()
    doc.styles["Normal"].font.size = Pt(11)
    doc.add_heading(titulo, level=1)
    rodape = doc.add_paragraph("Material gerado com apoio da Yara • Assistente Educacional (PET/UFOPA)")
    rodape.runs[0].italic = True

    linhas = conteudo_markdown.splitlines()
    i = 0
    while i < len(linhas):
        linha = linhas[i].strip()
        if not linha:
            i += 1
            continue
        if linha.startswith("|"):
            bloco = []
            while i < len(linhas) and linhas[i].strip().startswith("|"):
                bloco.append(linhas[i])
                i += 1
            _adicionar_tabela(doc, bloco)
            continue
        if re.fullmatch(r"[-*_]{3,}", linha):
            doc.add_paragraph("_" * 60)
        elif linha.startswith("#"):
            nivel = min(len(linha) - len(linha.lstrip("#")), 4)
            doc.add_heading(linha.lstrip("#").strip().replace("**", ""), level=max(nivel, 1))
        elif linha.startswith(("- ", "* ", "• ")):
            _adicionar_texto_formatado(doc.add_paragraph(style="List Bullet"), linha[2:].strip())
        elif _NUMERADO.match(linha):
            _adicionar_texto_formatado(doc.add_paragraph(style="List Number"), _NUMERADO.sub("", linha))
        else:
            _adicionar_texto_formatado(doc.add_paragraph(), linha)
        i += 1

    buffer = io.BytesIO()
    doc.save(buffer)
    return buffer.getvalue()


def nome_arquivo_seguro(titulo: str, extensao: str, limite: int = 50) -> str:
    """Transforma um título em nome de arquivo sem acentos nem símbolos."""
    sem_acento = unicodedata.normalize("NFKD", titulo).encode("ascii", "ignore").decode()
    base = re.sub(r"[^a-zA-Z0-9]+", "_", sem_acento).strip("_").lower()[:limite] or "material"
    return f"{base}.{extensao.lstrip('.')}"
