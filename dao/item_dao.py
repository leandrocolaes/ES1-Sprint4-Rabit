from database.connection import get_connection
from models.item import Item


class ItemDAO:
    """Data Access Object responsável pela persistência de Item (tabela `item`)."""

    def __init__(self, db_path=None) -> None:
        self.db_path = db_path

    @staticmethod
    def _row_to_item(row) -> Item:
        return Item(
            id=row["id"],
            emoji=row["emoji"] or "😀",
            nome=row["nome"],
            descricao=row["descricao"] or "",
            custo=row["custo"],
            quantidade_comprada=row["quantidade_comprada"],
            data_criacao=row["data_criacao"] or "",
        )

    def listar_por_criacao(self) -> list[Item]:
        """Lista todos os itens ordenados por data_criacao crescente."""
        conn = get_connection(self.db_path)
        try:
            rows = conn.execute(
                """
                SELECT id, emoji, nome, descricao, custo, quantidade_comprada, data_criacao
                FROM item
                ORDER BY data_criacao ASC, id ASC
                """
            ).fetchall()
            return [self._row_to_item(row) for row in rows]
        finally:
            conn.close()

    def buscar_por_id(self, id_item: int) -> Item | None:
        """Busca um item pelo seu identificador; retorna None se não encontrado."""
        conn = get_connection(self.db_path)
        try:
            row = conn.execute(
                """
                SELECT id, emoji, nome, descricao, custo, quantidade_comprada, data_criacao
                FROM item
                WHERE id = ?
                """,
                (id_item,),
            ).fetchone()
            return self._row_to_item(row) if row is not None else None
        finally:
            conn.close()

    def atualizar(self, item: Item, conn=None) -> None:
        """Atualiza os dados de um item no banco (reutilizando `conn` quando fornecida)."""
        owns_connection = conn is None
        active_conn = get_connection(self.db_path) if owns_connection else conn
        try:
            active_conn.execute(
                """
                UPDATE item
                SET emoji = ?, nome = ?, descricao = ?, custo = ?, quantidade_comprada = ?, data_criacao = ?
                WHERE id = ?
                """,
                (
                    item.emoji,
                    item.nome,
                    item.descricao,
                    item.custo,
                    item.quantidade_comprada,
                    item.data_criacao,
                    item.id,
                ),
            )
            if owns_connection:
                active_conn.commit()
        finally:
            if owns_connection:
                active_conn.close()
