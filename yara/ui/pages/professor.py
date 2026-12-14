"""Área do Professor: login + Estúdio Pedagógico + curadoria de vídeos e documentos."""

from __future__ import annotations

import json
import time
from datetime import datetime

import streamlit as st

from yara.config import MODULOS_VIDEO
from yara.seguranca import youtube_id
from yara.services import videos as servico_videos
from yara.services.auth import AuthError, autenticar, login_configurado
from yara.services.docx_export import gerar_docx, nome_arquivo_seguro
from yara.services.llm import LLMError
from yara.services.rag import EXTENSOES_ACEITAS, processar_documento
from yara.storage.models import STATUS_PENDENTE, STATUS_PUBLICADO, Documento, Video
from yara.ui import contexto as ctx
from yara.ui.componentes import banner
from yara.ui.pages.modulo_videos import MODULOS, limpar_cache_videos

MAX_TENTATIVAS = 5
ESPERA_BLOQUEIO_S = 60
TAMANHO_MAX_DOC_MB = 15

DISCIPLINAS = [
    "Língua Portuguesa", "Matemática", "Ciências / Biologia", "Geografia", "História",
    "Educação Ambiental", "Artes e Cultura Regional", "Alfabetização / EJA", "Outra (especificar no tema)",
]
ETAPAS = [
    "Educação Infantil", "Ensino Fundamental I (1º ao 5º ano)", "Ensino Fundamental II (6º ao 9º ano)",
    "Ensino Médio", "EJA (Educação de Jovens e Adultos)", "Turma Multisseriada (Comunitária)",
]


# =============================================================================== login
def _tela_login() -> None:
    banner("🔐 Área do Professor", "Entre para criar materiais didáticos e cuidar dos conteúdos da Yara.")
    settings = ctx.settings()
    if not login_configurado(settings):
        st.warning(
            "O login ainda não foi configurado. Conecte o Supabase ou defina PROFESSOR_SENHA_HASH "
            "(gere com `python -m scripts.gerar_hash_senha`). Veja o README."
        )
        return

    bloqueado_ate = st.session_state.get("login_bloqueado_ate", 0)
    if time.time() < bloqueado_ate:
        st.error(f"Muitas tentativas. Aguarde {int(bloqueado_ate - time.time())} segundos e tente de novo.")
        return

    with st.form("form_login"):
        email = st.text_input("E-mail", disabled=not settings.usa_supabase,
                              placeholder="professor@escola.br" if settings.usa_supabase else "Não é necessário no modo local")
        senha = st.text_input("Senha", type="password")
        entrar = st.form_submit_button("Entrar", type="primary", width="stretch")
    if not entrar:
        return
    try:
        professor = autenticar(settings, email, senha, ctx.repositorio())
    except AuthError as erro:
        st.error(str(erro))
        return
    if professor is None:
        tentativas = st.session_state.get("login_tentativas", 0) + 1
        st.session_state.login_tentativas = tentativas
        if tentativas >= MAX_TENTATIVAS:
            st.session_state.login_bloqueado_ate = time.time() + ESPERA_BLOQUEIO_S
            st.session_state.login_tentativas = 0
        st.error("E-mail ou senha incorretos, ou usuário sem permissão de professor.")
        return
    st.session_state.login_tentativas = 0
    ctx.entrar(professor)
    st.rerun()


# ============================================================ materiais didáticos
def _registrar_material(titulo: str, categoria: str, conteudo: str) -> None:
    historico = st.session_state.setdefault("prof_historico", [])
    historico.insert(0, {"hora": datetime.now().strftime("%H:%M"), "titulo": titulo, "categoria": categoria, "conteudo": conteudo})
    st.session_state.prof_selecionado = 0


def _gerar(titulo: str, categoria: str, prompt: str, mensagem_espera: str) -> None:
    try:
        with st.spinner(mensagem_espera):
            conteudo = ctx.llm().gerar([{"role": "user", "content": prompt}], modo="professor")
    except LLMError as erro:
        st.error(str(erro))
        return
    if ctx.settings().offline:
        conteudo += "\n\n---\n⚠️ Escrito pela IA do aparelho, sem internet. Ela erra mais: confira tudo antes de usar, principalmente em saúde."
    _registrar_material(titulo, categoria, conteudo)


def _dados_da_aula() -> tuple[str, str, bool, str]:
    with st.container(border=True):
        st.markdown("#### 1. Dados da aula ou avaliação")
        c1, c2, c3 = st.columns(3)
        disciplina = c1.selectbox("Disciplina / Área", DISCIPLINAS)
        etapa = c2.selectbox("Etapa / Turma", ETAPAS)
        amazonia = c3.toggle("🌿 Realidade amazônica", value=True, help="Traz exemplos dos rios, da floresta e do cotidiano ribeirinho.")
        tema = st.text_input("Tema ou conteúdo", placeholder="Ex.: Frações e medidas; Ciclo da água e rios voadores...")
    return disciplina, etapa, amazonia, tema.strip()[:300]


def _aba_plano(disciplina: str, etapa: str, amazonia: bool, tema: str) -> None:
    c1, c2 = st.columns(2)
    duracao = c1.selectbox("Duração", ["1 aula (50 min)", "2 aulas (1h40)", "Sequência didática (1 semana)"])
    recursos = c2.selectbox("Recursos da escola", ["Quadro e caderno (sem internet)", "Material impresso e cartolina", "Projetor / TV / celular"])
    obs = st.text_input("Observações (opcional)", key="obs_plano", placeholder="Ex.: alunos em diferentes níveis de leitura")
    if st.button("✨ Gerar plano de aula", type="primary", width="stretch", disabled=not tema):
        prompt = (
            "Elabore um PLANO DE AULA completo:\n"
            f"- Disciplina: {disciplina}\n- Turma: {etapa}\n- Tema: {tema}\n- Duração: {duracao}\n"
            f"- Recursos: {recursos}\n- Contexto amazônico: {'sim' if amazonia else 'abordagem geral'}\n"
            f"- Observações: {obs or 'nenhuma'}\n\n"
            "Estrutura: 1. Identificação e objetivos; 2. Habilidades da BNCC; 3. Desenvolvimento "
            "(acolhimento, explicação, prática); 4. Recursos; 5. Avaliação."
        )
        _gerar(f"Plano de Aula - {disciplina} ({tema})", "Plano de Aula", prompt, "Yara está estruturando o plano de aula...")


def _aba_prova(disciplina: str, etapa: str, amazonia: bool, tema: str) -> None:
    c1, c2, c3 = st.columns(3)
    qtd = c1.slider("Número de questões", 3, 15, 5)
    formato = c2.selectbox("Formato", ["Mista (múltipla escolha + discursivas)", "Só múltipla escolha (A–D)", "Só discursivas", "Verdadeiro ou falso + associação"])
    nivel = c3.selectbox("Dificuldade", ["Básico", "Intermediário", "Desafiador"])
    if st.button("📝 Gerar avaliação + gabarito", type="primary", width="stretch", disabled=not tema):
        prompt = (
            "Crie uma AVALIAÇÃO pronta para imprimir:\n"
            f"- Disciplina: {disciplina} | Turma: {etapa}\n- Conteúdo: {tema}\n"
            f"- {qtd} questões | Formato: {formato} | Nível: {nivel}\n"
            f"{'- Use situações-problema da realidade amazônica.' if amazonia else ''}\n\n"
            "Inclua cabeçalho (Escola, Nome, Data), questões numeradas e, após uma linha divisória, o GABARITO COMENTADO."
        )
        _gerar(f"Avaliação - {disciplina} ({tema})", "Prova", prompt, "Yara está elaborando as questões...")


def _aba_apostila(disciplina: str, etapa: str, amazonia: bool, tema: str) -> None:
    estilo = st.selectbox("Estilo", ["Resumo didático para o caderno", "História educativa para leitura em sala", "Guia visual com glossário"])
    if st.button("📖 Gerar material de apoio", type="primary", width="stretch", disabled=not tema):
        prompt = (
            f"Escreva um MATERIAL DE APOIO ({estilo}):\n- Disciplina: {disciplina} | Turma: {etapa}\n- Tema: {tema}\n"
            f"{'- Conecte com exemplos dos rios, floresta e comunidades amazônicas.' if amazonia else ''}\n\n"
            "Linguagem adequada à faixa etária. No final: glossário com 4–5 termos e 3 perguntas de compreensão."
        )
        _gerar(f"Material de Apoio - {disciplina} ({tema})", "Apostila", prompt, "Yara está escrevendo o material...")


def _aba_dinamicas(disciplina: str, etapa: str, amazonia: bool, tema: str) -> None:
    local = st.selectbox("Local", ["Sala de aula", "Pátio / ao ar livre", "Roda de conversa"])
    if st.button("🎲 Sugerir dinâmicas e jogos", type="primary", width="stretch", disabled=not tema):
        prompt = (
            f"Sugira 3 DINÂMICAS OU JOGOS EDUCATIVOS para ensinar '{tema}' em {disciplina} para {etapa} (local: {local}). "
            "Priorize materiais recicláveis, elementos da natureza ou só papel e voz. "
            "Para cada uma: objetivo, materiais e passo a passo."
        )
        _gerar(f"Dinâmicas - {disciplina} ({tema})", "Dinâmica", prompt, "Yara está criando atividades...")


def _resultado_materiais() -> None:
    historico = st.session_state.get("prof_historico", [])
    if not historico:
        return
    st.markdown("---")
    if len(historico) > 1:
        indice = st.selectbox(
            "Materiais gerados nesta sessão", range(len(historico)),
            index=st.session_state.get("prof_selecionado", 0),
            format_func=lambda i: f"[{historico[i]['hora']}] {historico[i]['titulo']}",
        )
    else:
        indice = 0
    item = historico[indice]
    with st.container(border=True):
        c_tit, c_docx, c_txt = st.columns([2.5, 1, 1], vertical_alignment="center")
        c_tit.markdown(f"### 📄 {item['titulo']}")
        c_docx.download_button(
            "⬇️ Word", gerar_docx(item["titulo"], item["conteudo"]), file_name=nome_arquivo_seguro(item["titulo"], "docx"),
            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document", width="stretch",
        )
        c_txt.download_button(
            "⬇️ Texto", item["conteudo"].encode("utf-8"), file_name=nome_arquivo_seguro(item["titulo"], "txt"),
            mime="text/plain", width="stretch",
        )
        st.caption("Revise o material antes de usar: a IA pode errar fatos ou códigos da BNCC.")
        st.markdown(item["conteudo"])


# ================================================================ curadoria de vídeos
def _texto_para_lista(texto: str) -> list[str]:
    return [t.strip() for t in texto.replace("\n", ",").split(",") if t.strip()]


def _formulario_video(video: Video, chave: str, novo: bool = False) -> None:
    with st.form(f"form_video_{chave}", clear_on_submit=novo):
        c1, c2, c3 = st.columns([2, 1, 1])
        titulo = c1.text_input("Título", value=video.titulo)
        categoria = c2.text_input("Categoria", value=video.categoria)
        duracao = c3.text_input("Duração", value=video.duracao, placeholder="4 min")
        url = st.text_input("Link do YouTube", value=video.video_url or "", placeholder="https://www.youtube.com/watch?v=...")
        descricao = st.text_area("Resumo (o que o vídeo ensina)", value=video.descricao, height=90)
        topicos = st.text_input("Pontos-chave (separados por vírgula)", value=", ".join(video.topicos_chave))
        perguntas = st.text_area("Perguntas sugeridas (uma por linha)", value="\n".join(video.perguntas_rapidas), height=90)
        publicar = st.checkbox("Publicado (visível para os alunos)", value=video.status == STATUS_PUBLICADO)
        salvar = st.form_submit_button("💾 Salvar vídeo" if novo else "💾 Salvar alterações", type="primary")
    if not salvar:
        return
    url = url.strip()
    if not titulo.strip():
        st.error("O título é obrigatório.")
        return
    if url and not youtube_id(url):
        st.error("Use um link válido do YouTube (youtube.com/watch?v=..., youtu.be/... ou /shorts/...).")
        return
    video.titulo = titulo.strip()[:200]
    video.categoria = categoria.strip()[:80] or "Geral"
    video.duracao = duracao.strip()[:20]
    video.video_url = url or None
    video.descricao = descricao.strip()[:1000]
    video.topicos_chave = _texto_para_lista(topicos)[:5]
    video.perguntas_rapidas = [p.strip() for p in perguntas.splitlines() if p.strip()][:3]
    video.status = STATUS_PUBLICADO if publicar else STATUS_PENDENTE
    if novo:
        video.criado_por = ctx.professor_logado().nome
    ctx.repositorio().salvar_video(video)
    limpar_cache_videos()
    st.success("Vídeo salvo!")
    st.rerun()


def _aba_videos() -> None:
    repo = ctx.repositorio()
    modulo = st.segmented_control(
        "Módulo", MODULOS_VIDEO, default="saude", format_func=lambda m: f"{MODULOS[m].icone} {MODULOS[m].titulo}",
        key="curadoria_modulo",
    ) or "saude"
    todos = repo.listar_videos(modulo=modulo)
    pendentes = [v for v in todos if v.status == STATUS_PENDENTE]
    publicados = [v for v in todos if v.status == STATUS_PUBLICADO]
    st.caption(f"✅ {len(publicados)} publicados · ⏳ {len(pendentes)} aguardando revisão. Só os publicados aparecem para os alunos.")

    with st.expander("🔍 Buscar vídeos no YouTube"):
        with st.form(f"form_busca_{modulo}"):
            termo = st.text_input("Assunto", placeholder="Ex.: lenda da mandioca, higiene das mãos...")
            buscar = st.form_submit_button("Buscar e adicionar como pendente")
        if ctx.settings().offline:
            st.info("A busca no YouTube precisa de internet.", icon="📴")
        if buscar and termo.strip():
            with st.spinner("Buscando no YouTube e preparando a ficha..."):
                achados = servico_videos.buscar_youtube(f"animação educativa {termo.strip()}", limite=1)
                if achados:
                    video = servico_videos.criar_ficha(ctx.llm(), achados[0], "Busca temática", modulo, ctx.professor_logado().nome)
                    repo.salvar_video(video)
                    st.success(f"'{video.titulo}' adicionado como pendente. Revise abaixo antes de publicar.")
                else:
                    st.warning("Nada encontrado (ou o YouTube não respondeu). Tente outras palavras.")
        if st.button("✨ Sugerir 1 vídeo por categoria deste módulo"):
            with st.spinner("Selecionando sugestões..."):
                existentes = {youtube_id(v.video_url) for v in todos if youtube_id(v.video_url)}
                novos = servico_videos.sugerir_para_modulo(ctx.llm(), modulo, existentes, ctx.professor_logado().nome)
                for video in novos:
                    repo.salvar_video(video)
            if novos:
                st.success(f"{len(novos)} sugestões adicionadas como pendentes.")
                st.rerun()
            st.warning("Nenhuma sugestão nova encontrada agora.")

    with st.expander("➕ Cadastrar vídeo manualmente"):
        _formulario_video(Video(modulo=modulo, titulo="", origem="manual"), f"novo_{modulo}", novo=True)

    for rotulo, grupo in (("⏳ Aguardando revisão", pendentes), ("✅ Publicados", publicados)):
        if not grupo:
            continue
        st.markdown(f"##### {rotulo}")
        for video in grupo:
            icone_link = "🔗" if youtube_id(video.video_url) else "🚫 sem link"
            with st.expander(f"{video.titulo} · {video.categoria} · {icone_link}"):
                if youtube_id(video.video_url):
                    st.video(video.video_url)
                _formulario_video(video, video.id)
                confirmar = st.checkbox("Confirmo que quero remover este vídeo", key=f"conf_rm_{video.id}")
                if st.button("🗑️ Remover", key=f"rm_{video.id}", disabled=not confirmar):
                    repo.remover_video(video.id)
                    limpar_cache_videos()
                    st.rerun()

    st.download_button(
        "⬇️ Baixar backup do catálogo (JSON)",
        json.dumps([v.para_dict() for v in repo.listar_videos()], ensure_ascii=False, indent=2).encode("utf-8"),
        file_name="catalogo_videos_yara.json", mime="application/json",
    )


# ====================================================================== documentos
def _aba_documentos() -> None:
    repo = ctx.repositorio()
    settings = ctx.settings()
    st.markdown("#### 📚 Base de conhecimento da Yara")
    st.caption("Cartilhas e apostilas enviadas aqui são usadas nas respostas do chat, com a fonte citada.")
    if settings.usa_embeddings:
        st.success("Busca por significado ativa (embeddings do Gemini) + busca por palavras.", icon="🧠")
    else:
        st.info("Busca por palavras ativa. Para buscar também por significado, configure GEMINI_API_KEY.", icon="🔤")

    with st.form("form_upload_doc", clear_on_submit=True):
        arquivo = st.file_uploader("Enviar documento", type=[e.lstrip(".") for e in EXTENSOES_ACEITAS])
        enviar = st.form_submit_button("Adicionar à base", type="primary")
    if enviar and arquivo is not None:
        conteudo = arquivo.getvalue()
        if len(conteudo) > TAMANHO_MAX_DOC_MB * 1024 * 1024:
            st.error(f"Arquivo maior que {TAMANHO_MAX_DOC_MB} MB.")
        else:
            with st.spinner("Lendo e indexando o documento..."):
                aviso = ""
                try:
                    trechos = processar_documento(arquivo.name, conteudo, ctx.embedder())
                except ValueError as erro:
                    st.error(str(erro))
                    trechos = None
                except Exception:
                    # Falhou nos embeddings ou na leitura com embeddings: tenta só o texto.
                    try:
                        trechos = processar_documento(arquivo.name, conteudo, None)
                        aviso = "Os embeddings falharam; o documento foi indexado só para busca por palavras."
                    except Exception:
                        st.error("Não consegui ler este arquivo. Se for um PDF escaneado (imagem), converta para texto antes.")
                        trechos = None
                if trechos is not None:
                    if not trechos:
                        st.warning("Não encontrei texto neste arquivo (talvez seja um PDF escaneado).")
                    else:
                        doc = repo.salvar_documento(Documento(nome=arquivo.name, criado_por=ctx.professor_logado().nome), conteudo, trechos)
                        ctx.invalidar_indice()
                        st.success(f"'{doc.nome}' adicionado com {len(trechos)} trechos.")
                        if aviso:
                            st.warning(aviso)

    documentos = repo.listar_documentos()
    if not documentos:
        st.info("Nenhum documento na base ainda.")
        return
    for doc in documentos:
        c_nome, c_baixar, c_rm = st.columns([4, 1, 1], vertical_alignment="center")
        c_nome.markdown(f"📄 **{doc.nome}** · {doc.total_trechos} trechos · {doc.tamanho_bytes / 1024:.0f} KB")
        if c_baixar.button("⬇️", key=f"prep_{doc.id}", help="Preparar download"):
            st.session_state[f"arq_{doc.id}"] = repo.baixar_documento(doc)
        if st.session_state.get(f"arq_{doc.id}"):
            c_baixar.download_button("Salvar", st.session_state[f"arq_{doc.id}"], file_name=doc.nome, key=f"dl_{doc.id}")
        if c_rm.button("🗑️", key=f"rmdoc_{doc.id}", help="Remover da base"):
            repo.remover_documento(doc.id)
            ctx.invalidar_indice()
            st.rerun()


# ====================================================================== avaliações
def _aba_avaliacoes() -> None:
    itens = ctx.repositorio().listar_feedback()
    if not itens:
        st.info("Ainda não há avaliações das respostas do chat.")
        return
    positivos = sum(1 for f in itens if f.nota == 1)
    c1, c2 = st.columns(2)
    c1.metric("👍 Respostas aprovadas", positivos)
    c2.metric("👎 Respostas a melhorar", len(itens) - positivos)
    so_negativas = st.toggle("Mostrar só as respostas a melhorar", value=True)
    for f in itens:
        if so_negativas and f.nota == 1:
            continue
        with st.expander(f"{'👍' if f.nota else '👎'} {f.pergunta[:90]}"):
            st.caption(f.criado_em)
            st.markdown(f"**Pergunta:** {f.pergunta}")
            st.markdown(f.resposta)


# =========================================================================== página
def render() -> None:
    professor = ctx.professor_logado()
    if professor is None:
        _tela_login()
        return

    banner("🎓 Estúdio Pedagógico", f"Olá, {professor.nome}! Crie materiais e cuide dos conteúdos da Yara.")
    if not ctx.repositorio().persistente:
        st.warning(
            "Modo local: vídeos e documentos ficam salvos só neste servidor e podem sumir num reinício. "
            "Conecte o Supabase para guardar de forma permanente.", icon="⚠️",
        )

    aba_criar, aba_videos, aba_docs, aba_avaliacoes = st.tabs(
        ["✏️ Criar materiais", "🎬 Vídeos", "📚 Documentos", "💬 Avaliações"]
    )
    with aba_criar:
        dados = _dados_da_aula()
        plano, prova, apostila, dinamicas = st.tabs(["📋 Plano de aula", "📝 Prova", "📖 Apostila", "🎲 Dinâmicas"])
        with plano:
            _aba_plano(*dados)
        with prova:
            _aba_prova(*dados)
        with apostila:
            _aba_apostila(*dados)
        with dinamicas:
            _aba_dinamicas(*dados)
        if not dados[3]:
            st.caption("Preencha o tema para liberar os botões.")
        _resultado_materiais()
    with aba_videos:
        _aba_videos()
    with aba_docs:
        _aba_documentos()
    with aba_avaliacoes:
        _aba_avaliacoes()
