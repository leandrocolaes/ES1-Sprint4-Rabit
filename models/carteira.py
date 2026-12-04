from models.exceptions import (
    QuantidadeInvalidaException,
    SaldoInsuficienteException,
)


class Carteira:
    """Gerencia o saldo de moedas de um usuário."""

    def __init__(self, saldo: int = 0) -> None:
        if isinstance(saldo, bool) or not isinstance(saldo, int) or saldo < 0:
            raise ValueError("Saldo inicial deve ser um inteiro maior ou igual a zero.")
        self.saldo = saldo

    def possui_saldo_para(self, valor: int) -> bool:
        """Verifica se há saldo suficiente para cobrir o valor informado."""
        return not isinstance(valor, bool) and isinstance(valor, int) and valor >= 0 and self.saldo >= valor

    def debitar(self, valor: int) -> None:
        """Debita um valor positivo do saldo após validar disponibilidade."""
        if isinstance(valor, bool) or not isinstance(valor, int) or valor <= 0:
            raise QuantidadeInvalidaException("O valor do débito deve ser maior que zero.")
        if not self.possui_saldo_para(valor):
            raise SaldoInsuficienteException("Saldo insuficiente para realizar esta compra.")
        self.saldo -= valor

    def get_saldo(self) -> int:
        """Retorna o saldo atual da carteira."""
        return self.saldo
