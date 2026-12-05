from dataclasses import dataclass

from models.exceptions import (
    DadosInvalidosException,
    QuantidadeInvalidaException,
    SaldoInsuficienteException,
)


@dataclass
class Carteira:
    """Gerencia o saldo de moedas de um usuário (unificado U.05/U.06 + U.07/A.03)."""

    saldo: int = 0
    id: int = 1

    def __post_init__(self) -> None:
        if isinstance(self.saldo, bool) or not isinstance(self.saldo, int) or self.saldo < 0:
            raise ValueError("Saldo inicial deve ser um inteiro maior ou igual a zero.")

    def possui_saldo_para(self, valor: int) -> bool:
        """Verifica se há saldo suficiente para cobrir o valor informado."""
        return not isinstance(valor, bool) and isinstance(valor, int) and valor >= 0 and self.saldo >= valor

    def creditar(self, valor: int) -> None:
        """Credita um valor positivo no saldo da carteira."""
        if isinstance(valor, bool) or not isinstance(valor, int) or valor <= 0:
            raise QuantidadeInvalidaException("O valor do crédito deve ser maior que zero.")
        self.saldo += valor

    def debitar(self, valor: int) -> None:
        """Debita um valor positivo do saldo após validar disponibilidade."""
        if isinstance(valor, bool) or not isinstance(valor, int) or valor <= 0:
            raise QuantidadeInvalidaException("O valor do débito deve ser maior que zero.")
        if not self.possui_saldo_para(valor):
            raise SaldoInsuficienteException("Saldo insuficiente para realizar esta compra.")
        self.saldo -= valor

    def definir_saldo(self, novo: int) -> None:
        """A.03: o valor digitado sobrepõe o saldo; inteiro e não negativo."""
        if isinstance(novo, bool) or not isinstance(novo, int) or novo < 0:
            raise DadosInvalidosException("O saldo deve ser um número inteiro, maior ou igual a 0.")
        self.saldo = novo

    def get_saldo(self) -> int:
        """Retorna o saldo atual da carteira."""
        return self.saldo
