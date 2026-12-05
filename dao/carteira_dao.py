from dao.base_dao import BaseDAO
from database.connection import get_connection
from models.carteira import Carteira


class CarteiraDAO(BaseDAO):
    def obter(self) -> Carteira:
        with self._conexao() as con:
            row = con.execute("SELECT id, saldo FROM carteira ORDER BY id ASC LIMIT 1").fetchone()
        return Carteira() if row is None else Carteira(row["saldo"], row["id"])

    def atualizar(self, carteira: Carteira, conn=None) -> None:
        owns_connection = conn is None
        active_conn = get_connection(self._caminho_bd) if owns_connection else conn
        try:
            active_conn.execute("UPDATE carteira SET saldo = ? WHERE id = ?", (carteira.saldo, carteira.id))
            if owns_connection:
                active_conn.commit()
        finally:
            if owns_connection:
                active_conn.close()
