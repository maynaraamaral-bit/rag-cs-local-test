-- RAG - CS - LOCAL TEST · esquema inicial (banco rag_cs, Postgres 18 + pgvector 0.8.7)
-- Genérico de propósito: "source" pode ser o KB do CS hoje e os documentos de Engineering amanhã.
-- Rodar uma vez:  psql -U postgres -d rag_cs -f db/001_init.sql

-- O arquivo está em UTF-8; sem isto o SQL Shell do Windows (WIN1252) falha nos acentos/emojis.
SET client_encoding = 'UTF8';

BEGIN;

CREATE EXTENSION IF NOT EXISTS vector;

-- 1. Uma linha por versão de cada base carregada (ex.: cs-kb v4.39).
CREATE TABLE source (
    id           bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name         text        NOT NULL,              -- 'cs-kb'
    version      text        NOT NULL,              -- 'v4.39'
    file_path    text        NOT NULL,              -- data/kb/v4.39/HTML.html
    file_sha256  text        NOT NULL,              -- impressão digital do arquivo
    is_active    boolean     NOT NULL DEFAULT false,-- só a versão ativa responde perguntas
    loaded_at    timestamptz NOT NULL DEFAULT now(),
    UNIQUE (name, version)
);

-- 2. Os trechos: a unidade que a busca encontra e que o Claude lê.
CREATE TABLE chunk (
    id               bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source_id        bigint  NOT NULL REFERENCES source(id) ON DELETE CASCADE,
    kind             text    NOT NULL CHECK (kind IN ('qa','glossary','flow')),
    topic_code       text,                 -- 'CO-01'
    topic_title      text,                 -- "JEM's Subsidiary"
    category         text,                 -- 'Company Structure'
    question         text,                 -- a pergunta do par (ou o termo do glossário)
    content_text     text    NOT NULL,     -- texto limpo, sem HTML: é o que vira vetor e vai para o Claude
    content_html     text    NOT NULL,     -- original (tabelas, links), para mostrar no bubble
    has_placeholder  boolean NOT NULL DEFAULT false,  -- tem "[Insert ...]": conteúdo incompleto
    content_hash     text    NOT NULL,     -- evita duplicar o mesmo trecho numa recarga
    embedding        vector(1024),         -- bge-m3 gera 1024 números por texto
    tsv              tsvector GENERATED ALWAYS AS (
                        to_tsvector('english', coalesce(question,'') || ' ' || content_text)) STORED,
    UNIQUE (source_id, content_hash)
);

-- Busca por significado (vetor): índice HNSW com distância de cosseno.
CREATE INDEX chunk_embedding_hnsw ON chunk USING hnsw (embedding vector_cosine_ops);
-- Busca por palavra exata (RMA, TFAS, SO1234...): índice de texto completo.
CREATE INDEX chunk_tsv_gin ON chunk USING gin (tsv);

-- 3. Imagens (prints do KB), guardadas uma vez só mesmo se aparecerem em vários trechos.
CREATE TABLE asset (
    id      bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    sha256  text  NOT NULL UNIQUE,
    mime    text  NOT NULL,               -- image/png, image/jpeg, image/webp, application/pdf
    bytes   bytea NOT NULL
);

-- Ligação trecho → imagens, na ordem em que aparecem.
CREATE TABLE chunk_asset (
    chunk_id  bigint   NOT NULL REFERENCES chunk(id) ON DELETE CASCADE,
    asset_id  bigint   NOT NULL REFERENCES asset(id),
    position  smallint NOT NULL,
    PRIMARY KEY (chunk_id, position)
);

-- 4. Registro de cada pergunta feita ao bubble: base para medir qualidade e achar lacunas do KB.
CREATE TABLE query_log (
    id             bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    asked_at       timestamptz NOT NULL DEFAULT now(),
    question       text        NOT NULL,
    lang           text,                  -- 'pt' / 'en'
    chunk_ids      bigint[],              -- trechos usados na resposta
    answer         text,
    model          text,
    latency_ms     integer,
    feedback       smallint CHECK (feedback IN (-1, 1)),  -- 👎 / 👍 no bubble
    error          text
);

COMMIT;
