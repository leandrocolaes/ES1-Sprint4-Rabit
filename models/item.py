from models.exceptions import QuantidadeInvalidaException


class Item:
    """Representa um item de recompensa disponível na Loja."""

    def __init__(
        self,
        id: int,
        emoji: str,
        nome: str,
        descricao: str,
        custo: int,
        quantidade_comprada: int = 0,
        data_criacao: str = "",
    ) -> None:
        self.id = id
        self.emoji = emoji
        self.nome = nome
        self.descricao = descricao
        self.custo = custo
        self.quantidade_comprada = quantidade_comprada
        self.data_criacao = data_criacao

    @staticmethod
    def _validar_quantidade(qtd: int) -> None:
        if isinstance(qtd, bool) or not isinstance(qtd, int) or qtd < 1:
            raise QuantidadeInvalidaException(
                "A quantidade deve ser um número inteiro maior ou igual a 1."
            )

    def calcular_total(self, qtd: int) -> int:
        """Calcula o custo total para comprar `qtd` unidades do item."""
        self._validar_quantidade(qtd)
        return self.custo * qtd

    def registrar_compra(self, qtd: int) -> None:
        """Incrementa a quantidade comprada do item após validar `qtd`."""
        self._validar_quantidade(qtd)
        self.quantidade_comprada += qtd
