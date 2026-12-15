"""Compara reconhecedores de voz offline com gravações reais.

Uso: python offline/benchmark/comparar_voz.py PASTA vosk|base|small

PASTA tem ref.json ({"f0.wav": "frase correta"}) e p_PALAVRA_N.wav (palavras soltas).
No teste: google/fleurs (frases) e MLCommons/ml_spoken_words (palavras), ambos em português.
"""

import json
import sys
import time
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from yara.alfabetizacao import normalizar  # noqa: E402

MODELOS = Path.home() / ".yara" / "modelos"


def erros(certa, ouvida):
    """Distância de edição entre listas de palavras."""
    linha = list(range(len(ouvida) + 1))
    for i, a in enumerate(certa, 1):
        anterior, linha[0] = linha[0], i
        for j, b in enumerate(ouvida, 1):
            anterior, linha[j] = linha[j], min(linha[j] + 1, linha[j - 1] + 1, anterior + (a != b))
    return linha[-1]


def criar(motor):
    if motor == "vosk":
        import vosk

        vosk.SetLogLevel(-1)
        modelo = vosk.Model(str(MODELOS / "vosk-model-small-pt-0.3"))

        def ouvir(caminho, lista=()):
            with wave.open(str(caminho)) as w:
                taxa, dados = w.getframerate(), w.readframes(w.getnframes())
            extra = [json.dumps([*lista, "[unk]"], ensure_ascii=False)] if lista else []
            r = vosk.KaldiRecognizer(modelo, taxa, *extra)
            r.AcceptWaveform(bytes(taxa) + dados + bytes(taxa))
            return json.loads(r.FinalResult())["text"].replace("[unk]", "")

        return ouvir
    import numpy as np
    from faster_whisper import WhisperModel

    modelo = WhisperModel(str(MODELOS / f"faster-whisper-{motor}"), device="cpu", compute_type="int8", cpu_threads=4)

    def ouvir(caminho, lista=()):
        dica = f"Palavras: {', '.join(lista)}." if lista else None
        with wave.open(str(caminho)) as w:  # 16 kHz, mono, 16 bits
            audio = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype("float32") / 32768
        partes, _ = modelo.transcribe(audio, language="pt", beam_size=1, initial_prompt=dica,
                                      temperature=0, max_new_tokens=100, condition_on_previous_text=False)
        return " ".join(p.text for p in partes)

    return ouvir


def main(pasta, motor):
    pasta = Path(pasta)
    inicio = time.time()
    ouvir = criar(motor)
    print(f"{motor}: carga {time.time() - inicio:.1f} s")
    ref = json.loads((pasta / "ref.json").read_text(encoding="utf-8"))
    total = errou = 0
    inicio = time.time()
    for nome, frase in ref.items():
        certa, ouvida = normalizar(frase).split(), normalizar(ouvir(pasta / nome)).split()
        total, errou = total + len(certa), errou + erros(certa, ouvida)
        if nome in ("f0.wav", "f1.wav", "f2.wav"):
            print("  certo :", " ".join(certa), "\n  ouviu :", " ".join(ouvida))
    print(f"  frases: {100 * errou / total:.0f}% das palavras erradas, {(time.time() - inicio) / len(ref):.1f} s por frase")
    soltas = sorted(pasta.glob("p_*.wav"))
    lista = sorted({p.stem.split("_")[1] for p in soltas})
    for rotulo, dica in (("livre", ()), ("com lista", lista)):
        inicio, falhas = time.time(), []
        for p in soltas:
            alvo, ouvida = p.stem.split("_")[1], ouvir(p, dica)
            if normalizar(alvo) not in normalizar(ouvida).split():
                falhas.append(f"{alvo}->{ouvida.strip()}")
        print(f"  palavras soltas ({rotulo}): {len(soltas) - len(falhas)}/{len(soltas)} certas, "
              f"{(time.time() - inicio) / len(soltas):.1f} s cada. Erros: {falhas[:14]}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
