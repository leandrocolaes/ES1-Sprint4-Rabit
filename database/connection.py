from contextlib import closing
from datetime import date, datetime
from pathlib import Path
import sqlite3

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_DB_PATH = BASE_DIR / "rabit.db"
BD_PADRAO = DEFAULT_DB_PATH
FORMATO_BD = "%Y-%m-%dT%H:%M:%S"


def para_bd(valor: datetime | date | None) -> str | None:
    if valor is None:
        return None
    if isinstance(valor, datetime):
        return valor.strftime(FORMATO_BD)
    return valor.isoformat()


def datetime_de_bd(texto: str | None) -> datetime | None:
    return datetime.strptime(texto, FORMATO_BD) if texto else None


def date_de_bd(texto: str | None) -> date | None:
    return date.fromisoformat(texto[:10]) if texto else None


def get_connection(db_path=None) -> sqlite3.Connection:
    """Abre e retorna uma conexão SQLite configurada com Row factory e foreign_keys."""
    target_path = Path(db_path) if db_path is not None else DEFAULT_DB_PATH
    target_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(target_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def conectar(caminho: str | Path = BD_PADRAO) -> sqlite3.Connection:
    """Alias compatível com o módulo U.07 (Dashboard)."""
    return get_connection(caminho)


def inicializar_bd(caminho: str | Path = BD_PADRAO) -> None:
    """Cria as tabelas (se não existirem) e o usuário/carteira padrão (saldo 0, sem itens)."""
    schema_sql = (BASE_DIR / "schema.sql").read_text(encoding="utf-8")
    with closing(get_connection(caminho)) as con:
        con.executescript(schema_sql)
        if con.execute("SELECT COUNT(*) FROM usuario").fetchone()[0] == 0:
            con.execute("INSERT INTO usuario (id, nome, streak_atual) VALUES (1, 'Estudante', 0)")
            con.execute("INSERT INTO carteira (usuario_id, saldo) VALUES (1, 0)")
        con.commit()


def init_db(db_path=None) -> None:
    """Garante o schema unificado e aplica o seed da Loja caso o banco ainda não possua usuário."""
    target_path = Path(db_path) if db_path is not None else DEFAULT_DB_PATH
    schema_sql = (BASE_DIR / "schema.sql").read_text(encoding="utf-8")
    seed_sql = (BASE_DIR / "seed.sql").read_text(encoding="utf-8")

    conn = get_connection(target_path)
    try:
        conn.executescript(schema_sql)
        tem_usuario = conn.execute("SELECT COUNT(*) FROM usuario").fetchone()[0] > 0
        if not tem_usuario:
            conn.executescript(seed_sql)
        conn.commit()
    finally:
        conn.close()
