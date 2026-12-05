from dao.base_dao import BaseDAO
from database.connection import get_connection, para_bd
from models.dashboard import ItemRanking
from models.entidades import Compra


class CompraDAO(BaseDAO):
    def ranking_itens(self, limite: int) -> list[ItemRanking]:
        """Itens mais comprados (soma das quantidades) e valor total gasto em cada um."""
        with self._conexao() as con:
            linhas = con.execute(
                "SELECT COALESCE(i.emoji, '') AS emoji, i.nome AS nome, SUM(c.quantidade) AS total, "
                "       SUM(c.valor_pago) AS valor FROM compra c JOIN item i ON i.id = c.item_id "
                "GROUP BY i.id ORDER BY total DESC, i.nome ASC LIMIT ?",
                (limite,),
            ).fetchall()
        return [ItemRanking(l["emoji"], l["nome"], l["total"], l["valor"]) for l in linhas]

    def inserir(self, compra: Compra, conn=None) -> Compra:
        """Usado pela U.06 (comprar item) e pelo seed; aceita `conn` para transação atômica."""
        owns_connection = conn is None
        active_conn = get_connection(self._caminho_bd) if owns_connection else conn
        try:
            cur = active_conn.execute(
                "INSERT INTO compra (item_id, quantidade, valor_pago, data_hora) VALUES (?,?,?,?)",
                (compra.item_id, compra.quantidade, compra.valor_pago, para_bd(compra.data_hora)),
            )
            if owns_connection:
                active_conn.commit()
            compra.id = cur.lastrowid
            return compra
        finally:
            if owns_connection:
                active_conn.close()
