"""Escolinha de Voz: trilha de alfabetização para quem ainda não lê."""

from __future__ import annotations

import base64
import json

import streamlit as st
import streamlit.components.v1 as components

from yara.alfabetizacao import FALA_FINAL, acertou, carregar_trilha, textos_para_audio
from yara.services import tts
from yara.services.speech import TranscricaoError
from yara.ui import contexto as ctx


@st.cache_data(show_spinner=False)
def _audios_da_trilha(voz: str) -> list[str]:
    """Gera (uma vez) a voz neural de todas as falas da trilha, em base64."""
    audios = tts.sintetizar_varios(textos_para_audio(carregar_trilha()), voz, velocidade="-4%")
    return [base64.b64encode(a).decode() if a else "" for a in audios]


def _dados_para_js() -> str:
    trilha = carregar_trilha()
    etapas = [
        {
            "emoji": e.emoji,
            "foco": e.foco,
            "aceitas": list(e.aceitas),
            "fala": e.fala_inicial,
            "elogio": e.elogio(i),
            "dica": e.dica,
        }
        for i, e in enumerate(trilha)
    ]
    audios = _audios_da_trilha(ctx.settings().tts_voice)
    dados = {"etapas": etapas, "final": FALA_FINAL, "audios": audios}
    # "</" escapado para que o JSON nunca feche a tag <script> por engano
    return json.dumps(dados, ensure_ascii=False).replace("</", "<\\/")


HTML_ESCOLINHA = """
<!DOCTYPE html><html><head><meta charset="utf-8"><style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@500;600;700;800&display=swap');
* { box-sizing: border-box; }
body { margin: 0; background: transparent; font-family: 'Inter', sans-serif; color: #F8FAFC; user-select: none; }
.palco { background: #05070B; border: 1px solid #141E2B; border-radius: 28px; padding: 26px 20px 30px;
  display: flex; flex-direction: column; align-items: center; text-align: center; box-shadow: 0 18px 45px rgba(0,0,0,.65); }
.estrelas { display: flex; gap: 8px; margin-bottom: 18px; background: #0D131F; padding: 6px 18px; border-radius: 999px; border: 1px solid #1E293B; }
.estrela { font-size: 22px; color: #263244; transition: all .35s ease; }
.estrela.ganha { color: #FBBF24; text-shadow: 0 0 14px rgba(251,191,36,.85); transform: scale(1.18); }
.orbe-area { width: 145px; height: 145px; display: flex; align-items: center; justify-content: center; margin-bottom: 18px; cursor: pointer; }
.orbe { width: 130px; height: 130px; border-radius: 50%;
  background: radial-gradient(circle at 32% 28%, #ECFDF5 0%, #6EE7B7 28%, #10B981 60%, #047857 100%);
  box-shadow: 0 0 34px rgba(16,185,129,.45), inset 0 -12px 22px rgba(6,78,59,.75); animation: flutuar 3.5s ease-in-out infinite; }
.orbe.falando { animation: pulsar .6s ease-in-out infinite alternate; box-shadow: 0 0 55px rgba(52,211,153,.95), 0 0 95px rgba(16,185,129,.5); }
.orbe.ouvindo { background: radial-gradient(circle at 32% 28%, #FEF3C7 0%, #FCD34D 30%, #F59E0B 65%, #B45309 100%);
  box-shadow: 0 0 50px rgba(245,158,11,.85); animation: pulsar .7s ease-in-out infinite alternate; }
@keyframes flutuar { 0%,100% { transform: scale(.97); } 50% { transform: scale(1.03); } }
@keyframes pulsar { 0% { transform: scale(.94); } 100% { transform: scale(1.14); } }
.pista { display: flex; align-items: center; gap: 24px; background: #0D131F; border: 1px solid #1E293B; border-radius: 22px; padding: 14px 32px; margin-bottom: 14px; }
.pista-emoji { font-size: 62px; line-height: 1; }
.pista-letra { font-size: 72px; font-weight: 800; letter-spacing: .06em; line-height: 1; text-shadow: 0 4px 20px rgba(16,185,129,.4); }
.status { font-size: 15px; font-weight: 600; color: #94A3B8; min-height: 22px; margin-bottom: 6px; }
.status.fala { color: #6EE7B7; } .status.ouve { color: #FCD34D; }
.ouvido { font-size: 13.5px; color: #CBD5E1; min-height: 20px; margin-bottom: 18px; font-style: italic; }
.controles { display: flex; align-items: center; justify-content: center; gap: 14px; flex-wrap: wrap; }
.btn-mic { background: linear-gradient(135deg, #10B981, #059669); color: #fff; border: none; border-radius: 999px; padding: 16px 32px;
  font-size: 17px; font-weight: 700; cursor: pointer; box-shadow: 0 6px 24px rgba(16,185,129,.35); }
.btn-mic.gravando { background: linear-gradient(135deg, #F59E0B, #D97706); }
.btn-sec { background: #111827; color: #E2E8F0; border: 1px solid #1F2937; border-radius: 999px; padding: 14px 20px; font-size: 14px; font-weight: 600; cursor: pointer; }
.inicio { padding: 36px 16px; } .inicio h2 { margin: 12px 0 8px; font-size: 24px; }
.inicio p { color: #94A3B8; max-width: 420px; margin: 0 auto 24px; font-size: 15px; }
.aviso { color: #FCD34D; font-size: 13.5px; max-width: 420px; margin: 0 auto 16px; }
</style></head><body>
<div class="palco">
  <div id="tela_inicio" class="inicio">
    <div style="font-size:64px">🌿🦜</div>
    <h2>Escolinha de Voz da Professora Yara</h2>
    <p>Aperte o botão verde para ouvir a professora e brincar com os sons das letras!</p>
    <div id="aviso_navegador" class="aviso" style="display:none">
      Este navegador não reconhece a voz aqui. Use o Chrome ou o Edge, ou ligue o <b>Modo compatível</b> logo abaixo.
    </div>
    <button class="btn-mic" onclick="iniciar()">▶ Começar aula</button>
  </div>
  <div id="tela_aula" style="display:none;width:100%;flex-direction:column;align-items:center;">
    <div class="estrelas" id="estrelas"></div>
    <div class="orbe-area" onclick="repetir()" title="Toque para ouvir de novo"><div class="orbe" id="orbe"></div></div>
    <div class="pista"><span class="pista-emoji" id="emoji"></span><span class="pista-letra" id="letra"></span></div>
    <div class="status" id="status">Preparando...</div>
    <div class="ouvido" id="ouvido"></div>
    <div class="controles">
      <button class="btn-sec" onclick="repetir()">🔊 Ouvir de novo</button>
      <button class="btn-mic" id="btn_mic" onclick="microfone()">🎙️ Falar com a Yara</button>
      <button class="btn-sec" onclick="pular()" title="Próxima figura">⏭️</button>
      <button class="btn-sec" onclick="reiniciar()" title="Recomeçar">↺</button>
    </div>
  </div>
</div>
<script>
const D = __DADOS__;
const E = D.etapas;
const Reconhecedor = window.SpeechRecognition || window.webkitSpeechRecognition;
let etapa = 0, estrelas = 0, ultimaFala = [], rec = null, gravando = false, tocador = null;
const $ = id => document.getElementById(id);
if (!Reconhecedor) $('aviso_navegador').style.display = 'block';

// índice do áudio pré-gerado: [fala, elogio, dica] por etapa e, no fim, a fala final
const idxAudio = (i, tipo) => tipo === 'final' ? E.length * 3 : i * 3 + ({fala: 0, elogio: 1, dica: 2})[tipo];
const textoDe = (i, tipo) => tipo === 'final' ? D.final : E[i][tipo];

function norm(s) { return s.toLowerCase().normalize('NFD').replace(/[\\u0300-\\u036f]/g, '').replace(/[^a-z ]/g, ' '); }
function acertou(fala) {
  const palavras = new Set(norm(fala).split(/\\s+/).filter(Boolean));
  return E[etapa].aceitas.some(a => palavras.has(norm(a).trim()));
}

function desenhar() {
  $('emoji').innerText = E[etapa].emoji;
  $('letra').innerText = E[etapa].foco;
  $('estrelas').innerHTML = E.map((_, i) => `<span class="estrela${i < estrelas ? ' ganha' : ''}">★</span>`).join('');
}
function estado(classeOrbe, classeStatus, texto) {
  $('orbe').className = 'orbe ' + classeOrbe;
  $('status').className = 'status ' + classeStatus;
  $('status').innerText = texto;
}
function pararFala() {
  if (tocador) { tocador.pause(); tocador = null; }
  if ('speechSynthesis' in window) speechSynthesis.cancel();
}

// Fala uma sequência de trechos [[etapa, tipo], ...] com a voz neural; se faltar áudio, usa a voz do navegador.
function falar(sequencia) {
  pararFala();
  ultimaFala = sequencia;
  let pos = 0;
  const proximo = () => {
    if (pos >= sequencia.length) { estado('', '', 'Sua vez! Aperte o botão verde e fale'); return; }
    const [i, tipo] = sequencia[pos++];
    estado('falando', 'fala', 'Professora Yara está falando...');
    const b64 = D.audios[idxAudio(i, tipo)];
    if (b64) {
      tocador = new Audio('data:audio/mp3;base64,' + b64);
      tocador.onended = proximo;
      tocador.onerror = proximo;
      tocador.play().catch(proximo);
    } else if ('speechSynthesis' in window) {
      const u = new SpeechSynthesisUtterance(textoDe(i, tipo));
      u.lang = 'pt-BR'; u.rate = 0.96; u.pitch = 1.08;
      const voz = speechSynthesis.getVoices().find(v => v.lang.startsWith('pt'));
      if (voz) u.voice = voz;
      u.onend = proximo; u.onerror = proximo;
      speechSynthesis.speak(u);
    } else {
      $('status').innerText = textoDe(i, tipo);
      setTimeout(proximo, 2500);
    }
  };
  proximo();
}

function iniciar() {
  $('tela_inicio').style.display = 'none';
  $('tela_aula').style.display = 'flex';
  reiniciar();
}
function reiniciar() { etapa = 0; estrelas = 0; $('ouvido').innerText = ''; desenhar(); falar([[0, 'fala']]); }
function repetir() { if (ultimaFala.length) falar(ultimaFala); }
function pular() { etapa = (etapa + 1) % E.length; $('ouvido').innerText = ''; desenhar(); falar([[etapa, 'fala']]); }

function avaliar(fala) {
  $('ouvido').innerText = `Você falou: "${fala}"`;
  if (!acertou(fala)) { falar([[etapa, 'dica']]); return; }
  estrelas = Math.min(E.length, estrelas + 1);
  const atual = etapa;
  if (etapa + 1 < E.length) { etapa++; desenhar(); falar([[atual, 'elogio'], [etapa, 'fala']]); }
  else { desenhar(); falar([[atual, 'elogio'], [0, 'final']]); }
}

function microfone() {
  if (!Reconhecedor) { $('status').innerText = 'Use o Chrome/Edge ou o Modo compatível abaixo da escolinha.'; return; }
  if (gravando && rec) { rec.stop(); return; }
  pararFala();
  rec = new Reconhecedor();
  rec.lang = 'pt-BR'; rec.interimResults = true; rec.maxAlternatives = 3;
  let final = '';
  const btn = $('btn_mic');
  rec.onstart = () => { gravando = true; btn.classList.add('gravando'); btn.innerText = '⏹️ Ouvindo... (toque para enviar)'; estado('ouvindo', 'ouve', 'Pode falar agora! Estou ouvindo...'); };
  rec.onresult = ev => {
    let parcial = '';
    for (let i = ev.resultIndex; i < ev.results.length; i++) {
      const alternativas = Array.from(ev.results[i]).map(r => r.transcript);
      if (ev.results[i].isFinal) final += ' ' + alternativas.join(' '); else parcial += alternativas[0];
    }
    $('ouvido').innerText = `Ouvindo: "${(final || parcial).trim()}"`;
  };
  const encerrar = () => { gravando = false; btn.classList.remove('gravando'); btn.innerText = '🎙️ Falar com a Yara'; };
  rec.onerror = () => { encerrar(); estado('', '', 'Não ouvi bem. Aperte o botão verde e tente de novo!'); };
  rec.onend = () => {
    encerrar();
    if (final.trim()) avaliar(final.trim());
    else estado('', '', 'Não captei nenhuma palavra. Aperte o microfone e fale de novo!');
  };
  rec.start();
}
</script></body></html>
"""


def _modo_compativel() -> None:
    """Versão que funciona em qualquer navegador: grava o áudio e transcreve com Whisper."""
    trilha = carregar_trilha()
    st.session_state.setdefault("alfa_etapa", 0)
    st.session_state.setdefault("alfa_estrelas", 0)
    st.session_state.setdefault("alfa_tentativa", 0)
    indice = st.session_state.alfa_etapa
    etapa = trilha[indice]

    estrelas = "".join("⭐" if i < st.session_state.alfa_estrelas else "☆" for i in range(len(trilha)))
    st.markdown(f"<div style='text-align:center;font-size:26px'>{estrelas}</div>", unsafe_allow_html=True)
    st.markdown(
        f"<div style='text-align:center;font-size:84px;line-height:1.1'>{etapa.emoji} "
        f"<b style='font-size:80px'>{etapa.foco}</b></div>",
        unsafe_allow_html=True,
    )

    retorno = st.session_state.pop("alfa_retorno", None)
    if retorno:
        tipo, texto = retorno
        (st.success if tipo == "ok" else st.info)(texto)
        audio = ctx.audio_fala(texto)
        if audio:
            st.audio(audio, format=tts.formato_audio(audio), autoplay=True)
    else:
        st.info(etapa.fala_inicial)
        audio = ctx.audio_fala(etapa.fala_inicial)
        if audio:
            st.audio(audio, format=tts.formato_audio(audio))

    if not ctx.stt().disponivel:
        st.warning("O modo compatível precisa da chave GROQ_API_KEY para entender a voz."
                   if not ctx.settings().offline else "O reconhecimento de voz offline não está instalado neste aparelho.")
        return

    gravacao = st.audio_input(
        "🎙️ Toque e fale a palavra", key=f"alfa_mic_{indice}_{st.session_state.alfa_tentativa}"
    )
    col_a, col_b = st.columns(2)
    if col_a.button("⏭️ Próxima figura", width="stretch"):
        st.session_state.alfa_etapa = (indice + 1) % len(trilha)
        st.rerun()
    if col_b.button("↺ Recomeçar", width="stretch"):
        for chave in ("alfa_etapa", "alfa_estrelas", "alfa_tentativa"):
            st.session_state.pop(chave, None)
        st.rerun()

    if gravacao is None:
        return
    try:
        with st.spinner("A professora está ouvindo..."):
            fala = ctx.stt().transcrever(gravacao.getvalue(), dica=etapa.palavra_falada, palavras=etapa.aceitas)
    except TranscricaoError as erro:
        st.warning(str(erro))
        return

    st.session_state.alfa_tentativa += 1
    if acertou(fala, etapa):
        st.session_state.alfa_estrelas = min(len(trilha), st.session_state.alfa_estrelas + 1)
        if indice + 1 < len(trilha):
            st.session_state.alfa_etapa = indice + 1
            proxima = trilha[indice + 1]
            st.session_state.alfa_retorno = ("ok", f"{etapa.elogio(indice)} {proxima.fala_inicial}")
        else:
            st.session_state.alfa_retorno = ("ok", f"{etapa.elogio(indice)} {FALA_FINAL}")
    else:
        st.session_state.alfa_retorno = ("tentar", f'Você falou: "{fala}". {etapa.dica}')
    st.rerun()


def render() -> None:
    st.markdown("## 🗣️ Escolinha de Voz")
    st.caption("Trilha de alfabetização com figuras, letras e sons. Feita para quem ainda não sabe ler.")

    if ctx.settings().offline:  # o microfone da escolinha usa a internet do navegador
        _modo_compativel()
        return
    compativel = st.toggle(
        "Modo compatível (qualquer navegador, inclusive Firefox e iPhone)",
        help="Grava sua voz e a Yara entende pelo servidor. Use se o microfone da escolinha não funcionar.",
    )
    if compativel:
        _modo_compativel()
        return
    with st.spinner("Preparando a voz da professora Yara..."):
        dados = _dados_para_js()
    components.html(HTML_ESCOLINHA.replace("__DADOS__", dados), height=540)
