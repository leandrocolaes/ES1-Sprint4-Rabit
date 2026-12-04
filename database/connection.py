from pathlib import Path
import sqlite3

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_DB_PATH = BASE_DIR / "rabit.db"


def get_connection(db_path=None) -> sqlite3.Connection:
    """Abre e retorna uma conexão SQLite configurada com Row factory."""
    target_path = Path(db_path) if db_path is not None else DEFAULT_DB_PATH
    target_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(target_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(db_path=None) -> None:
    """Cria o schema e aplica o seed caso o banco ainda não exista."""
    target_path = Path(db_path) if db_path is not None else DEFAULT_DB_PATH
    db_exists = target_path.exists() and target_path.stat().st_size > 0
    if db_exists:
        return

    schema_sql = (BASE_DIR / "schema.sql").read_text(encoding="utf-8")
    seed_sql = (BASE_DIR / "seed.sql").read_text(encoding="utf-8")

    conn = get_connection(target_path)
    try:
        conn.executescript(schema_sql)
        conn.executescript(seed_sql)
        conn.commit()
    finally:
        conn.close()
