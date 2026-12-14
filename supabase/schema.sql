-- =============================================================================
-- Yara • Esquema do banco no Supabase
-- Como usar: Supabase → SQL Editor → cole este arquivo inteiro → Run.
-- Pode ser executado mais de uma vez sem problema.
-- =============================================================================

create extension if not exists "pgcrypto";

-- Vídeos dos módulos (Saúde, Ambiental, Cultura) -------------------------------
create table if not exists public.videos (
    id                uuid primary key default gen_random_uuid(),
    modulo            text not null check (modulo in ('saude', 'ambiental', 'cultura')),
    titulo            text not null,
    categoria         text not null default 'Geral',
    duracao           text not null default '',
    descricao         text not null default '',
    video_url         text,
    topicos_chave     text[] not null default '{}',
    perguntas_rapidas text[] not null default '{}',
    status            text not null default 'pendente' check (status in ('publicado', 'pendente')),
    origem            text not null default 'manual',
    criado_por        text not null default '',
    criado_em         timestamptz not null default now()
);
create index if not exists videos_modulo_status_idx on public.videos (modulo, status);

-- Documentos da base de conhecimento (arquivo original fica no Storage) --------
create table if not exists public.documentos (
    id             uuid primary key default gen_random_uuid(),
    nome           text not null unique,
    caminho        text not null default '',
    tamanho_bytes  integer not null default 0,
    total_trechos  integer not null default 0,
    criado_por     text not null default '',
    criado_em      timestamptz not null default now()
);

-- Trechos indexados para a busca (RAG) ------------------------------------------
create table if not exists public.documento_trechos (
    id            bigserial primary key,
    documento_id  uuid not null references public.documentos (id) on delete cascade,
    ordem         integer not null,
    pagina        integer,
    texto         text not null,
    embedding     real[]
);
create index if not exists documento_trechos_doc_idx on public.documento_trechos (documento_id);

-- Avaliações (👍/👎) das respostas da Yara --------------------------------------
create table if not exists public.feedback (
    id         uuid primary key default gen_random_uuid(),
    pergunta   text not null,
    resposta   text not null,
    nota       smallint not null check (nota in (0, 1)),
    modo       text not null default 'chat',
    criado_em  timestamptz not null default now()
);

-- Lista de professores autorizados (vinculada ao Supabase Auth) -----------------
create table if not exists public.professores (
    user_id    uuid primary key references auth.users (id) on delete cascade,
    nome       text not null default '',
    criado_em  timestamptz not null default now()
);

-- Segurança: RLS ligado e nenhuma política pública ------------------------------
-- O app acessa o banco pelo servidor com a chave secreta (service_role), que
-- ignora o RLS. Com o RLS ligado e sem políticas, a chave pública (anon) não
-- consegue ler nem alterar nada diretamente.
alter table public.videos            enable row level security;
alter table public.documentos        enable row level security;
alter table public.documento_trechos enable row level security;
alter table public.feedback          enable row level security;
alter table public.professores       enable row level security;

-- Permissões explícitas ---------------------------------------------------------
-- Desde 2026, o Supabase não libera mais tabelas novas para a API por padrão.
-- Só o servidor (service_role / chave secreta) recebe acesso.
grant usage on schema public to service_role;
grant select, insert, update, delete on
    public.videos, public.documentos, public.documento_trechos, public.feedback, public.professores
    to service_role;
grant usage, select on sequence public.documento_trechos_id_seq to service_role;

-- Bucket privado para os arquivos originais dos documentos ----------------------
insert into storage.buckets (id, name, public)
values ('documentos', 'documentos', false)
on conflict (id) do nothing;
