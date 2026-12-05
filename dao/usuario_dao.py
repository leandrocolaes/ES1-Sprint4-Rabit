from dao.base_dao import BaseDAO
from database.connection import date_de_bd, get_connection, para_bd
from models.carteira import Carteira
from models.exceptions import RegraNegocioException
from models.usuario import Usuario


class UsuarioDAO(BaseDAO):
    """Data Access Object unificado para Usuario (U.05/U.06 + U.07)."""

    def __init__(self, db_path=None) -> None:
        super().__init__(db_path)
        self.db_path = db_path

    def _carregar_usuario(self, conn) -> Usuario | None:
        row = conn.execute(
            """
            SELECT u.id, u.nome, u.streak_atual, u.ultimo_dia_de_uso,
                   c.id AS carteira_id, COALESCE(c.saldo, 0) AS saldo
            FROM usuario u
            LEFT JOIN carteira c ON c.usuario_id = u.id
            ORDER BY u.id ASC
            LIMIT 1
            """
        ).fetchone()
        if row is None:
            return None
        carteira = Carteira(saldo=row["saldo"], id=row["carteira_id"] or 1)
        usuario = Usuario(
            id=row["id"],
            streak_atual=row["streak_atual"],
            ultimo_dia_de_uso=date_de_bd(row["ultimo_dia_de_uso"]),
            nome=row["nome"],
            saldo=row["saldo"],
            carteira=carteira,
        )
        usuario._carteira_vinculada = True
        return usuario

    def obter(self) -> Usuario:
        """O Rabit é local e tem um único usuário (contrato U.07)."""
        with self._conexao() as con:
            usuario = self._carregar_usuario(con)
        return Usuario() if usuario is None else usuario

    def obter_usuario_atual(self) -> Usuario:
        """Obtém o usuário principal já com sua Carteira instanciada (contrato U.05/U.06)."""
        with self._conexao() as con:
            usuario = self._carregar_usuario(con)
        if usuario is None:
            raise RegraNegocioException("Nenhum usuário encontrado no sistema.")
        return usuario

    def atualizar(self, usuario: Usuario, conn=None) -> None:
        """Atualiza o usuário e, quando vinculada, o saldo da carteira (reutilizando `conn` quando fornecida)."""
        owns_connection = conn is None
        active_conn = get_connection(self._caminho_bd) if owns_connection else conn
        try:
            active_conn.execute(
                """
                UPDATE usuario
                SET nome = ?, streak_atual = ?, ultimo_dia_de_uso = ?
                WHERE id = ?
                """,
                (
                    usuario.nome,
                    usuario.streak_atual,
                    para_bd(usuario.ultimo_dia_de_uso),
                    usuario.id,
                ),
            )
            if getattr(usuario, "_carteira_vinculada", False):
                active_conn.execute(
                    """
                    UPDATE carteira
                    SET saldo = ?
                    WHERE usuario_id = ?
                    """,
                    (usuario.get_carteira().get_saldo(), usuario.id),
                )
            if owns_connection:
                active_conn.commit()
        finally:
            if owns_connection:
                active_conn.close()
