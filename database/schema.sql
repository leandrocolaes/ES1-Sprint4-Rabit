-- Esquema unificado do banco do Rabit (SQLite) – U.05/U.06 (Loja) + U.07/U.08/A.03 (Dashboard, Perfis e PIN).
-- Datas em texto ISO-8601 ("2026-11-29T14:30:00"): comparáveis direto no SQL.

CREATE TABLE IF NOT EXISTS usuario (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    nome              TEXT NOT NULL DEFAULT 'Estudante',
    streak_atual      INTEGER NOT NULL DEFAULT 0 CHECK (streak_atual >= 0),
    ultimo_dia_de_uso TEXT
);

CREATE TABLE IF NOT EXISTS administrador (          -- U.08: PIN e pergunta (somente hash + salt, RNF-6)
    id                 INTEGER PRIMARY KEY,
    pin_hash           TEXT NOT NULL,
    pin_salt           TEXT NOT NULL,
    pergunta_seguranca TEXT NOT NULL,
    resposta_hash      TEXT NOT NULL,
    resposta_salt      TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS carteira (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    usuario_id INTEGER NOT NULL REFERENCES usuario(id),
    saldo      INTEGER NOT NULL DEFAULT 0 CHECK (saldo >= 0)
);

CREATE TABLE IF NOT EXISTS tarefa (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    nome         TEXT NOT NULL CHECK (length(trim(nome)) > 0),
    descricao    TEXT,
    data_fim     TEXT,
    recompensa   INTEGER NOT NULL DEFAULT 0 CHECK (recompensa >= 0),
    repeticao    TEXT NOT NULL DEFAULT 'NENHUMA' CHECK (repeticao IN ('NENHUMA','DIARIA','SEMANAL','MENSAL')),
    prioridade   TEXT NOT NULL DEFAULT 'BAIXA' CHECK (prioridade IN ('ALTA','MEDIA','BAIXA')),
    categoria    TEXT NOT NULL DEFAULT 'GERAL',
    data_criacao TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS item (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    emoji               TEXT NOT NULL DEFAULT '😀',
    nome                TEXT NOT NULL UNIQUE,
    descricao           TEXT NOT NULL DEFAULT '',
    custo               INTEGER NOT NULL CHECK (custo > 0),
    quantidade_comprada INTEGER NOT NULL DEFAULT 0 CHECK (quantidade_comprada >= 0),
    data_criacao        TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS compra (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    item_id    INTEGER NOT NULL REFERENCES item(id),
    quantidade INTEGER NOT NULL CHECK (quantidade >= 1),
    valor_pago INTEGER NOT NULL CHECK (valor_pago >= 0),
    data_hora  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS transacao_moeda (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    tipo      TEXT NOT NULL CHECK (tipo IN ('GANHO','GASTO')),
    valor     INTEGER NOT NULL CHECK (valor >= 0),
    data_hora TEXT NOT NULL,
    origem    TEXT NOT NULL CHECK (origem IN ('TAREFA','COMPRA'))
);

-- A tarefa é REMOVIDA ao ser completada (U.03 RN-3); este registro guarda o histórico.
CREATE TABLE IF NOT EXISTS registro_conclusao (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    tarefa_nome    TEXT NOT NULL,
    categoria      TEXT NOT NULL DEFAULT 'GERAL',
    data_conclusao TEXT NOT NULL,
    no_prazo       INTEGER NOT NULL CHECK (no_prazo IN (0,1))
);

CREATE TABLE IF NOT EXISTS meta (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    nome    TEXT NOT NULL,
    metrica TEXT NOT NULL CHECK (metrica IN ('TAREFAS_COMPLETADAS','MOEDAS_GANHAS','STREAK')),
    alvo    INTEGER NOT NULL CHECK (alvo > 0),
    periodo TEXT NOT NULL CHECK (periodo IN ('DIA','SEMANA','MES','TRIMESTRE'))
);

CREATE INDEX IF NOT EXISTS idx_registro_data  ON registro_conclusao(data_conclusao, categoria);
CREATE INDEX IF NOT EXISTS idx_transacao_data ON transacao_moeda(tipo, data_hora);
CREATE INDEX IF NOT EXISTS idx_compra_item    ON compra(item_id);
CREATE INDEX IF NOT EXISTS idx_tarefa_fim     ON tarefa(data_fim);
