from models.carteira import Carteira


class Usuario:
    """Representa um usuário do sistema Rabit e sua carteira."""

    def __init__(
        self,
        id: int,
        nome: str,
        saldo: int = 0,
        streak_atual: int = 0,
        carteira: Carteira | None = None,
    ) -> None:
        self.id = id
        self.nome = nome
        self.streak_atual = streak_atual
        self.carteira = carteira if carteira is not None else Carteira(saldo)

    def get_carteira(self) -> Carteira:
        """Retorna a carteira associada ao usuário."""
        return self.carteira
