from database.connection import get_connection
from models.carteira import Carteira
from models.exceptions import RegraNegocioException
from models.usuario import Usuario


class UsuarioDAO:
    """Data Access Object responsável pela persistência de Usuario."""

    def __init__(self, db_path=None) -> None:
        self.db_path = db_path

    def obter_usuario_atual(self) -> Usuario:
        """Obtém o usuário principal já com sua Carteira instanciada."""
        conn = get_connection(self.db_path)
        try:
            row = conn.execute(
                """
                SELECT id, nome, saldo, streak_atual
                FROM usuarios
                ORDER BY id ASC
                LIMIT 1
                """
            ).fetchone()
            if row is None:
                raise RegraNegocioException("Nenhum usuário encontrado no sistema.")
            carteira = Carteira(saldo=row["saldo"])
            return Usuario(
                id=row["id"],
                nome=row["nome"],
                saldo=row["saldo"],
                streak_atual=row["streak_atual"],
                carteira=carteira,
            )
        finally:
            conn.close()

    def atualizar(self, usuario: Usuario, conn=None) -> None:
        """Atualiza os dados do usuário e seu saldo (reutilizando `conn` quando fornecida)."""
        owns_connection = conn is None
        active_conn = get_connection(self.db_path) if owns_connection else conn
        try:
            active_conn.execute(
                """
                UPDATE usuarios
                SET nome = ?, saldo = ?, streak_atual = ?
                WHERE id = ?
                """,
                (
                    usuario.nome,
                    usuario.get_carteira().get_saldo(),
                    usuario.streak_atual,
                    usuario.id,
                ),
            )
            if owns_connection:
                active_conn.commit()
        finally:
            if owns_connection:
                active_conn.close()
