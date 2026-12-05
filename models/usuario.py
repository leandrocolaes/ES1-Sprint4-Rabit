from abc import ABC, abstractmethod
from datetime import date, timedelta

from models.carteira import Carteira


class Perfil(ABC):
    """Generaliza Usuário e Administrador; as permissões são polimórficas."""

    def __init__(self, id: int = 1) -> None:
        self.id = id

    @property
    @abstractmethod
    def rotulo(self) -> str: ...

    def pode_visualizar(self) -> bool:
        return True

    @abstractmethod
    def pode_criar_tarefa(self) -> bool: ...

    @abstractmethod
    def pode_completar_tarefa(self) -> bool: ...

    @abstractmethod
    def pode_gerir_loja(self) -> bool: ...

    @abstractmethod
    def pode_comprar_item(self) -> bool: ...


class Usuario(Perfil):
    """Representa o usuário local do Rabit (unificado U.05/U.06 + U.07)."""

    rotulo = "Usuário"

    def __init__(
        self,
        id: int = 1,
        streak_atual: int = 0,
        ultimo_dia_de_uso: date | None = None,
        nome: str = "Estudante",
        saldo: int = 0,
        carteira: Carteira | None = None,
    ) -> None:
        super().__init__(id=id)
        self.nome = nome
        self.streak_atual = streak_atual
        self.ultimo_dia_de_uso = ultimo_dia_de_uso
        self.carteira = carteira if carteira is not None else Carteira(saldo=saldo)

    def pode_criar_tarefa(self) -> bool:
        return True

    def pode_completar_tarefa(self) -> bool:
        return True

    def pode_gerir_loja(self) -> bool:
        return False

    def pode_comprar_item(self) -> bool:
        return True

    def get_carteira(self) -> Carteira:
        """Retorna a carteira associada ao usuário."""
        return self.carteira

    def get_streak_atual(self) -> int:
        return self.streak_atual

    def get_streak_efetivo(self, hoje: date) -> int:
        """Ofensiva válida hoje: se o último uso foi antes de ontem, a sequência já quebrou."""
        if self.ultimo_dia_de_uso is None or self.ultimo_dia_de_uso < hoje - timedelta(days=1):
            return 0
        return self.streak_atual

    def registrar_uso(self, hoje: date) -> None:
        """Atualiza o streak: chamado uma vez por dia, na abertura do aplicativo."""
        if self.ultimo_dia_de_uso == hoje:
            return
        if self.ultimo_dia_de_uso == hoje - timedelta(days=1):
            self.streak_atual += 1
        else:
            self.streak_atual = 1
        self.ultimo_dia_de_uso = hoje
