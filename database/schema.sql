CREATE TABLE IF NOT EXISTS usuarios (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT NOT NULL,
    saldo INTEGER NOT NULL DEFAULT 0 CHECK (saldo >= 0),
    streak_atual INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS itens (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    emoji TEXT NOT NULL DEFAULT '🎁',
    nome TEXT NOT NULL UNIQUE,
    descricao TEXT NOT NULL DEFAULT '',
    custo INTEGER NOT NULL CHECK (custo > 0),
    quantidade_comprada INTEGER NOT NULL DEFAULT 0 CHECK (quantidade_comprada >= 0),
    data_criacao TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);
