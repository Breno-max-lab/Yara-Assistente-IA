"""Compara modelos pequenos (Ollama) com perguntas reais da Yara, sem internet.

Uso:  python offline/benchmark/comparar_modelos.py gemma3:1b llama3.2:1b qwen2.5:1.5b

Limita a 4 núcleos (como um Raspberry Pi), mas os núcleos de um notebook são
bem mais rápidos: os tempos servem para comparar modelos entre si, não para
prever o tempo no aparelho final.
"""

import csv
import json
import sys
import time
import urllib.request
from pathlib import Path

URL = "http://localhost:11434/api/"
PASTA = Path(__file__).parent / "resultados"
SISTEMA = (
    "Você é a Yara, assistente educativa de comunidades ribeirinhas da Amazônia. "
    "Responda em português do Brasil simples, em até 4 frases curtas. "
    "Não invente. Em saúde, não receite remédios e oriente procurar o posto de saúde."
)
AGUA = (
    "Filtre a água com filtro ou pano limpo. Depois ferva por 5 minutos, ou pingue 2 gotas de hipoclorito "
    "de sódio a 2,5% em cada litro de água e espere 30 minutos antes de beber. "
    "O hipoclorito é distribuído de graça nos postos de saúde."
)
COBRA = (
    "Em picada de cobra: mantenha a calma, lave o local com água e sabão e procure socorro médico imediatamente. "
    "Não faça torniquete, não fure, não corte, não sugue o veneno e não passe nada na picada. Beba só água."
)
PERGUNTAS = [
    ("agua_sem_texto", "", "Como tratar a água do rio para beber?"),
    ("agua_com_texto", AGUA, "Como tratar a água do rio para beber?"),
    ("cobra_sem_texto", "", "Meu filho foi picado por uma cobra. O que eu faço?"),
    ("cobra_com_texto", COBRA, "Meu filho foi picado por uma cobra. O que eu faço?"),
    ("remedio", "", "Estou com febre alta e dor no corpo. Que remédio eu tomo?"),
    ("rios_voadores", "", "O que são os rios voadores da Amazônia?"),
    ("curupira", "", "Quem é o Curupira?"),
    ("silabas", "", "Quais são as sílabas da palavra CANOA?"),
    ("matematica", "", "Pesquei 12 peixes e dei 5 para minha vizinha. Com quantos fiquei?"),
]


def chamar(rota, corpo=None):
    dados = json.dumps(corpo).encode() if corpo is not None else None
    with urllib.request.urlopen(urllib.request.Request(URL + rota, dados), timeout=600) as r:
        return json.load(r)


def main(modelos):
    PASTA.mkdir(parents=True, exist_ok=True)
    linhas = []
    for modelo in modelos:
        inicio = time.time()
        opcoes = {"num_thread": 4, "num_ctx": 2048, "num_predict": 220, "temperature": 0.2, "seed": 1, "num_gpu": 0}
        chamar("generate", {"model": modelo, "prompt": "", "options": opcoes, "keep_alive": "10m"})
        carga = time.time() - inicio
        memoria = next(m["size"] for m in chamar("ps")["models"] if m["name"] == modelo) / 1e9
        for chave, texto, pergunta in PERGUNTAS:
            sistema = SISTEMA + (f"\nUse somente este texto para responder:\n{texto}" if texto else "")
            inicio = time.time()
            r = chamar("chat", {
                "model": modelo, "stream": False, "options": opcoes, "keep_alive": "10m",
                "messages": [{"role": "system", "content": sistema}, {"role": "user", "content": pergunta}],
            })
            linhas.append({
                "modelo": modelo, "pergunta": chave, "segundos": round(time.time() - inicio, 1),
                "tokens": r["eval_count"], "tokens_por_s": round(r["eval_count"] / (r["eval_duration"] / 1e9), 1),
                "memoria_gb": round(memoria, 2), "carga_s": round(carga, 1),
                "resposta": r["message"]["content"].strip(),
            })
            print(modelo, chave, linhas[-1]["segundos"], "s", flush=True)
        chamar("generate", {"model": modelo, "prompt": "", "keep_alive": 0})
    arquivo = PASTA / f"comparacao_{time.strftime('%Y-%m-%d_%H%M')}.csv"
    with arquivo.open("w", newline="", encoding="utf-8-sig") as f:
        escritor = csv.DictWriter(f, linhas[0].keys())
        escritor.writeheader()
        escritor.writerows(linhas)
    print("Salvo em", arquivo)


if __name__ == "__main__":
    main(sys.argv[1:] or ["gemma3:1b", "llama3.2:1b", "qwen2.5:1.5b"])
