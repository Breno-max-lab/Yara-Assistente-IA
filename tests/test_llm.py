from types import SimpleNamespace

import pytest

from yara.services.llm import LIMITE_HISTORICO, LLMError, LLMService, extrair_json


def _resposta(texto):
    return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=texto))])


def _pedaco(texto):
    return SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content=texto))])


class ClienteFalso:
    def __init__(self, resposta=None, pedacos=None, erro=None):
        self.chamadas = []
        self.resposta, self.pedacos, self.erro = resposta, pedacos, erro
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._criar))
        self.models = SimpleNamespace(list=lambda: SimpleNamespace(data=[SimpleNamespace(id="llama-3.1-8b-instant"), SimpleNamespace(id="whisper-large-v3")]))

    def _criar(self, **kwargs):
        self.chamadas.append(kwargs)
        if self.erro:
            raise self.erro
        return iter(self.pedacos) if kwargs["stream"] else self.resposta


def test_sem_chave_gera_erro_amigavel():
    llm = LLMService(api_key="")
    assert not llm.disponivel
    with pytest.raises(LLMError, match="GROQ_API_KEY"):
        llm.gerar([{"role": "user", "content": "oi"}])


def test_escolhe_modelo_disponivel_ignorando_whisper():
    assert LLMService("", client=ClienteFalso()).modelo == "llama-3.1-8b-instant"
    assert LLMService("", modelo_preferido="meu-modelo", client=ClienteFalso()).modelo == "meu-modelo"


def test_gerar_remove_bloco_think_e_monta_mensagens():
    cliente = ClienteFalso(resposta=_resposta("<think>pensando...</think>Olá!"))
    llm = LLMService("", client=cliente)
    historico = [{"role": "user", "content": f"m{i}"} for i in range(30)] + [{"role": "assistant", "content": ""}]
    assert llm.gerar(historico, contexto_extra="CTX") == "Olá!"
    mensagens = cliente.chamadas[0]["messages"]
    assert mensagens[0]["role"] == "system" and "CTX" in mensagens[0]["content"]
    assert len(mensagens) <= LIMITE_HISTORICO + 1
    assert all(m["content"] for m in mensagens)


def test_stream_filtra_think():
    cliente = ClienteFalso(pedacos=[_pedaco("<think>"), _pedaco("rascunho"), _pedaco("</think>Res"), _pedaco("posta"), _pedaco(None)])
    assert "".join(LLMService("", client=cliente).gerar_stream([{"role": "user", "content": "x"}])) == "Resposta"


def test_erro_da_api_vira_llmerror_sem_vazar_detalhes():
    class RateLimitError(Exception):
        pass

    llm = LLMService("", client=ClienteFalso(erro=RateLimitError("429 segredo-interno")))
    with pytest.raises(LLMError) as info:
        llm.gerar([{"role": "user", "content": "x"}])
    assert "segredo-interno" not in str(info.value)
    assert "Espere" in str(info.value)


def test_extrair_json():
    assert extrair_json('Claro! {"a": 1} Espero ter ajudado') == {"a": 1}
    with pytest.raises(ValueError):
        extrair_json("sem json")
