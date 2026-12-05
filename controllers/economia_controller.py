from controllers._persistencia import traduzir_erros_de_banco
from models.excecoes import DadosInvalidosException, PermissaoNegadaException


class EconomiaController:
    """Controles da economia local (A.03 – alterar saldo): exclusivos do perfil Administrador."""

    def __init__(self, sessao, carteira_dao):
        self._sessao = sessao
        self._carteira_dao = carteira_dao

    @traduzir_erros_de_banco("Não foi possível alterar o saldo agora. Tente novamente.")
    def definir_saldo(self, valor: str | int | None) -> int:
        if not self._sessao.perfil_ativo().pode_gerir_loja():
            raise PermissaoNegadaException("Apenas o Administrador pode alterar o saldo de moedas.")
        try:
            novo = int(str(valor).strip())
        except (TypeError, ValueError):
            raise DadosInvalidosException("O saldo deve ser um número inteiro, maior ou igual a 0.") from None
        carteira = self._carteira_dao.obter()
        carteira.definir_saldo(novo)
        self._carteira_dao.atualizar(carteira)
        return carteira.get_saldo()
