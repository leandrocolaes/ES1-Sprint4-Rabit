from datetime import datetime

from dao.compra_dao import CompraDAO
from dao.item_dao import ItemDAO
from dao.transacao_moeda_dao import TransacaoMoedaDAO
from dao.usuario_dao import UsuarioDAO
from database.connection import get_connection
from models.entidades import Compra, TransacaoMoeda
from models.enums import OrigemMoeda, TipoTransacao
from models.exceptions import (
    ItemNaoEncontradoException,
    PermissaoNegadaException,
    QuantidadeInvalidaException,
    SaldoInsuficienteException,
)
from models.item import Item
from models.recibo_compra import ReciboCompra


class LojaController:
    """Controlador responsável pelas operações da Loja no Rabit (integrado ao Dashboard/Perfis)."""

    def __init__(
        self,
        db_path=None,
        item_dao: ItemDAO | None = None,
        usuario_dao: UsuarioDAO | None = None,
        compra_dao: CompraDAO | None = None,
        transacao_dao: TransacaoMoedaDAO | None = None,
        sessao=None,
    ) -> None:
        self.db_path = db_path
        self.item_dao = item_dao if item_dao is not None else ItemDAO(db_path=db_path)
        self.usuario_dao = usuario_dao if usuario_dao is not None else UsuarioDAO(db_path=db_path)
        self.compra_dao = compra_dao if compra_dao is not None else CompraDAO(db_path)
        self.transacao_dao = transacao_dao if transacao_dao is not None else TransacaoMoedaDAO(db_path)
        self.sessao = sessao

    def listar_itens(self) -> list[Item]:
        """Retorna os itens da loja ordenados por data de criação."""
        return self.item_dao.listar_por_criacao()

    def obter_saldo_atual(self) -> int:
        """Retorna o saldo atual de moedas do usuário."""
        usuario = self.usuario_dao.obter_usuario_atual()
        return usuario.get_carteira().get_saldo()

    def comprar_item(self, id_item: int, qtd: int) -> ReciboCompra:
        """Executa a compra de `qtd` unidades de um item de forma atômica, registrando Compra e TransacaoMoeda."""
        if self.sessao is not None and not self.sessao.perfil_ativo().pode_comprar_item():
            raise PermissaoNegadaException(
                "Apenas o perfil Usuário pode comprar itens. Volte para o perfil Usuário para continuar."
            )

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
        agora = datetime.now()

        conn = get_connection(self.db_path)
        try:
            conn.execute("BEGIN")
            self.usuario_dao.atualizar(usuario, conn=conn)
            self.item_dao.atualizar(item, conn=conn)
            self.compra_dao.inserir(Compra(item.id, qtd, custo_total, agora), conn=conn)
            self.transacao_dao.inserir(
                TransacaoMoeda(TipoTransacao.GASTO, custo_total, agora, OrigemMoeda.COMPRA),
                conn=conn,
            )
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
