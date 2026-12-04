from dao.item_dao import ItemDAO
from dao.usuario_dao import UsuarioDAO
from database.connection import get_connection
from models.exceptions import (
    ItemNaoEncontradoException,
    QuantidadeInvalidaException,
    SaldoInsuficienteException,
)
from models.item import Item
from models.recibo_compra import ReciboCompra


class LojaController:
    """Controlador responsável pelas operações da Loja no Rabit."""

    def __init__(
        self,
        db_path=None,
        item_dao: ItemDAO | None = None,
        usuario_dao: UsuarioDAO | None = None,
    ) -> None:
        self.db_path = db_path
        self.item_dao = item_dao if item_dao is not None else ItemDAO(db_path=db_path)
        self.usuario_dao = usuario_dao if usuario_dao is not None else UsuarioDAO(db_path=db_path)

    def listar_itens(self) -> list[Item]:
        """Retorna os itens da loja ordenados por data de criação."""
        return self.item_dao.listar_por_criacao()

    def obter_saldo_atual(self) -> int:
        """Retorna o saldo atual de moedas do usuário."""
        usuario = self.usuario_dao.obter_usuario_atual()
        return usuario.get_carteira().get_saldo()

    def comprar_item(self, id_item: int, qtd: int) -> ReciboCompra:
        """Executa a compra de `qtd` unidades de um item de forma atômica."""
        if isinstance(qtd, bool) or not isinstance(qtd, int) or qtd < 1:
            raise QuantidadeInvalidaException(
                "Informe uma quantidade válida (mínimo de 1 unidade)."
            )

        item = self.item_dao.buscar_por_id(id_item)
        if item is None:
            raise ItemNaoEncontradoException("O item selecionado não foi encontrado na loja.")

        usuario = self.usuario_dao.obter_usuario_atual()
        carteira = usuario.get_carteira()

        custo_total = item.calcular_total(qtd)
        if not carteira.possui_saldo_para(custo_total):
            raise SaldoInsuficienteException(
                "Você não possui moedas suficientes para concluir esta compra."
            )

        carteira.debitar(custo_total)
        item.registrar_compra(qtd)

        conn = get_connection(self.db_path)
        try:
            conn.execute("BEGIN")
            self.usuario_dao.atualizar(usuario, conn=conn)
            self.item_dao.atualizar(item, conn=conn)
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

        return ReciboCompra(
            nome_item=item.nome,
            quantidade=qtd,
            valor_pago=custo_total,
            saldo_restante=carteira.get_saldo(),
        )
