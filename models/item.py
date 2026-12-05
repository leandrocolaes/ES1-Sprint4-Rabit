from models.exceptions import DadosInvalidosException, QuantidadeInvalidaException


class Item:
    """Representa um item de recompensa disponível na Loja."""

    def __init__(
        self,
        id: int,
        emoji: str = "😀",
        nome: str = "",
        descricao: str = "",
        custo: int = 1,
        quantidade_comprada: int = 0,
        data_criacao: str = "",
    ) -> None:
        self.id = id
        self.emoji = emoji or "😀"
        self.nome = nome
        self.descricao = descricao
        self.custo = custo
        self.quantidade_comprada = quantidade_comprada
        self.data_criacao = data_criacao

    def validar(self) -> None:
        """Valida os invariantes do item conforme o diagrama de classes."""
        if not isinstance(self.nome, str) or not self.nome.strip():
            raise DadosInvalidosException("O nome do item não pode ser vazio.")
        if isinstance(self.custo, bool) or not isinstance(self.custo, int) or self.custo <= 0:
            raise DadosInvalidosException("O custo do item deve ser um número inteiro maior que zero.")
        if (
            isinstance(self.quantidade_comprada, bool)
            or not isinstance(self.quantidade_comprada, int)
            or self.quantidade_comprada < 0
        ):
            raise DadosInvalidosException("A quantidade comprada não pode ser negativa.")

    def atualizar_dados(self, emoji: str, nome: str, descricao: str, custo: int) -> None:
        """Atualiza os dados editáveis do item e valida o novo estado."""
        self.emoji = emoji.strip() if isinstance(emoji, str) and emoji.strip() else "😀"
        self.nome = nome
        self.descricao = descricao
        self.custo = custo
        self.validar()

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
