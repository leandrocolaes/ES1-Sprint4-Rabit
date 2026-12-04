class RegraNegocioException(Exception):
    """Exceção base para violações de regras de negócio no Rabit."""


class SaldoInsuficienteException(RegraNegocioException):
    """Lançada quando o saldo da carteira é insuficiente para a compra."""


class QuantidadeInvalidaException(RegraNegocioException):
    """Lançada quando a quantidade ou valor informado é inválido."""


class ItemNaoEncontradoException(RegraNegocioException):
    """Lançada quando o item solicitado não existe no banco de dados."""
