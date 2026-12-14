"""Motores locais: Ollama (texto), Whisper e Vosk (ouvir) e Piper (falar). Nenhum usa internet."""

from __future__ import annotations

import io
import json
import wave
from functools import lru_cache
from pathlib import Path
from threading import Lock
from types import SimpleNamespace
from typing import Iterator

import httpx

from yara.services.llm import LLMError
from yara.services.speech import TranscricaoError

TAMANHO_CONTEXTO = 4096
# Palavras da região que o reconhecimento costuma errar
DICA_WHISPER = "Conversa com a Yara sobre o Curupira, o boto, a Boiúna, igarapé, açaí, hipoclorito e malária."


class OllamaCliente:
    """Fala com o Ollama usando o mesmo formato do cliente da Groq esperado pelo LLMService."""

    def __init__(self, url: str = "http://localhost:11434", transporte: httpx.BaseTransport | None = None):
        # trust_env=False: um proxy configurado no computador não pode desviar a conversa local
        self._http = httpx.Client(base_url=url, timeout=300.0, transport=transporte, trust_env=False)
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._criar))

    def _criar(self, *, model: str, messages: list[dict], temperature: float, max_tokens: int, stream: bool):
        corpo = {
            "model": model,
            "messages": messages,
            "stream": True,
            "keep_alive": "30m",
            "options": {"temperature": temperature, "num_predict": max_tokens, "num_ctx": TAMANHO_CONTEXTO},
        }
        pedacos = self._pedacos(corpo)
        if stream:
            return (SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content=p))]) for p in pedacos)
        mensagem = SimpleNamespace(content="".join(pedacos))
        return SimpleNamespace(choices=[SimpleNamespace(message=mensagem)])

    def _pedacos(self, corpo: dict) -> Iterator[str]:
        try:
            with self._http.stream("POST", "/api/chat", json=corpo) as resposta:
                if resposta.status_code == 404:
                    raise LLMError(f"O modelo {corpo['model']} não está instalado. Rode: ollama pull {corpo['model']}")
                resposta.raise_for_status()
                for linha in resposta.iter_lines():
                    if not linha:
                        continue
                    dados = json.loads(linha)
                    if dados.get("error"):
                        raise LLMError("A IA do aparelho parou no meio da resposta. Tente perguntar de novo.")
                    yield dados.get("message", {}).get("content", "")
        except httpx.ConnectError as exc:
            raise LLMError("A IA do aparelho está desligada. Abra o programa Ollama e tente de novo.") from exc
        except httpx.HTTPError as exc:
            raise LLMError("A IA do aparelho demorou demais ou falhou. Tente uma pergunta mais curta.") from exc


TAXA = 16000
BLOCO = TAXA // 50  # 20 ms


def preparar_audio(audio: bytes):
    """WAV → amostras em 16 kHz, sem os silêncios longos e com o volume ajustado."""
    import numpy as np

    try:
        with wave.open(io.BytesIO(audio)) as arquivo:
            if arquivo.getsampwidth() != 2:
                raise TranscricaoError("O formato do áudio não é aceito. Tente gravar de novo.")
            canais, taxa = arquivo.getnchannels(), arquivo.getframerate()
            som = np.frombuffer(arquivo.readframes(arquivo.getnframes()), "<i2").astype("float32") / 32768
    except (wave.Error, EOFError) as exc:
        raise TranscricaoError("Não consegui abrir o áudio. Tente gravar de novo.") from exc
    if canais > 1:
        som = som[: len(som) // canais * canais].reshape(-1, canais).mean(axis=1)
    if taxa != TAXA and len(som):
        som = np.interp(np.arange(0, len(som), taxa / TAXA), np.arange(len(som)), som).astype("float32")
    if len(som) < TAXA // 10:
        raise TranscricaoError("A gravação ficou muito curta. Toque no microfone, fale e só depois pare.")

    som = som - som.mean()
    blocos = som[: len(som) // BLOCO * BLOCO].reshape(-1, BLOCO)
    volume = np.sqrt((blocos**2).mean(axis=1))
    forte = float(np.percentile(volume, 99))
    if forte < 0.0015:
        raise TranscricaoError("Quase não saiu som na gravação. Fale mais perto e confira o volume do microfone.")
    # Mantém a fala e 0,3 s em volta dela: pausas longas confundem o reconhecimento.
    fala = volume > max(forte * 0.08, float(np.percentile(volume, 10)) * 1.5)
    perto = np.convolve(fala, np.ones(31), mode="same") > 0
    if perto.any():
        som = blocos[perto].reshape(-1)
    ganho = min(0.9 / float(np.percentile(np.abs(som), 99.9)), 30.0)
    return np.clip(som * ganho, -1, 1).astype("float32")


class VozOffline:
    """Fala → texto no aparelho. Mesma interface do SpeechService.

    Whisper entende frases; o Vosk, com lista de palavras, serve à alfabetização e de reserva.
    """

    def __init__(self, pasta_whisper: Path, pasta_vosk: Path):
        self._pasta_whisper, self._pasta_vosk = Path(pasta_whisper), Path(pasta_vosk)
        self._whisper = self._vosk = None
        self._trava = Lock()  # o modelo é dividido entre as pessoas conectadas

    @property
    def disponivel(self) -> bool:
        return self._pasta_whisper.is_dir() or self._pasta_vosk.is_dir()

    def transcrever(
        self, audio: bytes, nome_arquivo: str = "audio.wav", dica: str = "", palavras: tuple[str, ...] = ()
    ) -> str:
        """``palavras``: vocabulário esperado (alfabetização)."""
        if not self.disponivel:
            raise TranscricaoError("O reconhecimento de voz offline não está instalado neste aparelho.")
        if not audio:
            raise TranscricaoError("Não recebi nenhum áudio. Tente gravar de novo.")
        som = preparar_audio(audio)
        with self._trava:
            # Em palavras soltas o Whisper inventa ("barco" virou "Ars!"); só o Vosk com lista serve.
            if self._pasta_vosk.is_dir() and (palavras or not self._pasta_whisper.is_dir()):
                texto = self._ouvir_vosk(som, palavras)
            else:
                texto = self._ouvir_whisper(som)
        if not texto:
            raise TranscricaoError("Não entendi. Tente falar de novo, mais perto do microfone.")
        return texto

    def _ouvir_whisper(self, som) -> str:
        from faster_whisper import WhisperModel

        if self._whisper is None:
            self._whisper = WhisperModel(str(self._pasta_whisper), device="cpu", compute_type="int8", cpu_threads=4)
        partes, _ = self._whisper.transcribe(
            som, language="pt", beam_size=1, initial_prompt=DICA_WHISPER, condition_on_previous_text=False,
            temperature=0, max_new_tokens=100,  # sem limite, áudio ruim faz o modelo repetir por minutos
        )
        return " ".join(p.text.strip() for p in partes if p.no_speech_prob < 0.8).strip()

    def _ouvir_vosk(self, som, palavras: tuple[str, ...] = ()) -> str:
        import vosk

        if self._vosk is None:
            vosk.SetLogLevel(-1)
            self._vosk = vosk.Model(str(self._pasta_vosk))
        extra = [json.dumps([*palavras, "[unk]"], ensure_ascii=False)] if palavras else []
        reconhecedor = vosk.KaldiRecognizer(self._vosk, TAXA, *extra)
        silencio = bytes(TAXA)  # meio segundo antes e depois ajuda em palavras curtas
        dados = silencio + (som * 32767).astype("<i2").tobytes() + silencio
        partes = []
        for inicio in range(0, len(dados), 8000):
            if reconhecedor.AcceptWaveform(dados[inicio : inicio + 8000]):
                partes.append(json.loads(reconhecedor.Result())["text"])
        partes.append(json.loads(reconhecedor.FinalResult())["text"])
        return " ".join(" ".join(partes).replace("[unk]", "").split())


@lru_cache(maxsize=1)
def _voz_piper(caminho: str):
    from piper_tts import PiperVoice

    return PiperVoice.load(caminho)


def falar_piper(texto: str, caminho_voz: str) -> bytes:
    """Texto → fala (WAV) com a voz Piper salva no aparelho."""
    saida = io.BytesIO()
    with wave.open(saida, "wb") as arquivo:
        _voz_piper(caminho_voz).synthesize_wav(texto, arquivo)
    return saida.getvalue()
