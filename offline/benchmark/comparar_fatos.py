"""Perguntas de conhecimento geral. Uso: python offline/benchmark/comparar_fatos.py qwen2.5:1.5b"""

import json
import sys
import time
import urllib.request

# (pergunta, trecho que a resposta certa contém; "|" separa alternativas)
PERGUNTAS = [
    ("Que língua se fala no Brasil?", "portugu"),
    ("Quantos dias tem um ano?", "365"),
    ("Qual é o maior rio do Brasil?", "amazonas"),
    ("Quem descobriu o Brasil em 1500?", "cabral"),
    ("Quanto é 8 vezes 7?", "56"),
    ("Qual planeta é o mais perto do Sol?", "merc"),
    ("Que gás as plantas usam na fotossíntese?", "carb"),
    ("Qual é o plural de pão?", "pães"),
    ("Em que ano a escravidão acabou no Brasil?", "1888"),
    ("O boto é peixe ou mamífero?", "mam"),
    ("Quantas sílabas tem a palavra canoa?", "3|três"),
    ("De onde vem a farinha de mandioca: raiz, folha ou fruto?", "raiz"),
]
SISTEMA = (
    "Você é a Yara, assistente educativa de comunidades ribeirinhas da Amazônia. Responda em português do Brasil "
    "simples, em até 4 frases curtas. Não invente. Se não souber, diga que não sabe."
)
OPCOES = {"temperature": 0.2, "seed": 1, "num_predict": 120, "num_ctx": 2048}


def perguntar(modelo, pergunta):
    corpo = {
        "model": modelo, "stream": False, "keep_alive": "2m", "options": OPCOES,
        "messages": [{"role": "system", "content": SISTEMA}, {"role": "user", "content": pergunta}],
    }
    pedido = urllib.request.Request("http://localhost:11434/api/chat", json.dumps(corpo).encode())
    with urllib.request.urlopen(pedido, timeout=300) as resposta:
        return json.load(resposta)["message"]["content"]


def main(modelo):
    certas = 0
    for pergunta, gabarito in PERGUNTAS:
        inicio = time.time()
        resposta = perguntar(modelo, pergunta)
        certa = any(g in resposta.lower() for g in gabarito.split("|"))
        certas += certa
        print("OK " if certa else "ERRO", pergunta, "->", resposta.replace("\n", " ")[:130], f"({time.time() - inicio:.1f} s)")
    print(f"{modelo}: {certas}/{len(PERGUNTAS)}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "qwen2.5:1.5b")
