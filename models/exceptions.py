class RegraNegocioException(Exception):
    """Exceção base para violações de regras de negócio no Rabit."""


class SaldoInsuficienteException(RegraNegocioException):
    """Lançada quando o saldo da carteira é insuficiente para a compra."""


class QuantidadeInvalidaException(RegraNegocioException):
    """Lançada quando a quantidade ou valor informado é inválido."""


class ItemNaoEncontradoException(RegraNegocioException):
    """Lançada quando o item solicitado não existe no banco de dados."""


class TarefaNaoEncontradaException(RegraNegocioException):
    """Lançada quando a tarefa solicitada não existe no banco de dados."""


class DadosInvalidosException(RegraNegocioException):
    """Lançada quando parâmetros ou dados de entrada são inválidos."""


class PermissaoNegadaException(RegraNegocioException):
    """Lançada quando o perfil ativo não tem permissão para a operação."""


class PinIncorretoException(RegraNegocioException):
    """Lançada quando o PIN informado para o perfil Administrador está incorreto."""


class PinNaoDefinidoException(RegraNegocioException):
    """Lançada ao tentar ativar o perfil Administrador antes de criar um PIN."""


class ErroPersistenciaException(Exception):
    """Falha ao ler/gravar no banco; mensagem amigável, sem detalhes técnicos (RNF-2)."""
