"""Entidades do modelo conceitual usadas pelo Dashboard e Perfis (unificado)."""
from dataclasses import dataclass
from datetime import datetime

from models.carteira import Carteira
from models.enums import (
    Categoria,
    MetricaMeta,
    OrigemMoeda,
    Periodo,
    Prioridade,
    Repeticao,
    TipoTransacao,
)
from models.exceptions import DadosInvalidosException
from models.servico_hash import ServicoHash
from models.usuario import Perfil, Usuario
from models.validador_credenciais import ValidadorCredenciais

_HASH = ServicoHash()
_VALIDADOR = ValidadorCredenciais()


@dataclass
class Administrador(Perfil):
    id: int = 1
    pin_hash: str = ""
    pin_salt: str = ""
    pergunta_seguranca: str = ""
    resposta_hash: str = ""
    resposta_salt: str = ""

    rotulo = "Administrador"

    def pode_criar_tarefa(self) -> bool:
        return False

    def pode_completar_tarefa(self) -> bool:
        return False

    def pode_gerir_loja(self) -> bool:
        return True

    def pode_comprar_item(self) -> bool:
        return False

    def definir_credenciais(
        self,
        pin_ou_hash: str,
        pergunta_ou_salt: str,
        resposta_ou_pergunta: str,
        resposta_hash: str | None = None,
        resposta_salt: str | None = None,
    ) -> None:
        """Suporta tanto a assinatura do diagrama R1 (pin, pergunta, resposta) quanto a do U.08 com hashes pré-calculados."""
        if resposta_hash is not None and resposta_salt is not None:
            self.pin_hash = pin_ou_hash
            self.pin_salt = pergunta_ou_salt
            self.pergunta_seguranca = resposta_ou_pergunta
            self.resposta_hash = resposta_hash
            self.resposta_salt = resposta_salt
            return

        pin, pergunta, resposta = pin_ou_hash, pergunta_ou_salt, resposta_ou_pergunta
        _VALIDADOR.validar_pin(pin)
        _VALIDADOR.validar_pergunta(pergunta)
        _VALIDADOR.validar_resposta(resposta)
        self.pin_salt = _HASH.gerar_salt()
        self.pin_hash = _HASH.gerar_hash(pin, self.pin_salt)
        self.pergunta_seguranca = pergunta
        self.resposta_salt = _HASH.gerar_salt()
        self.resposta_hash = _HASH.gerar_hash(resposta, self.resposta_salt)

    def validar_pin(self, pin: str) -> bool:
        return bool(pin) and bool(self.pin_salt) and _HASH.verificar(pin, self.pin_salt, self.pin_hash)

    def validar_resposta(self, resposta: str) -> bool:
        return bool(resposta) and bool(self.resposta_salt) and _HASH.verificar(
            resposta, self.resposta_salt, self.resposta_hash
        )

    def redefinir_pin(self, novo_pin: str) -> None:
        _VALIDADOR.validar_pin(novo_pin)
        self.pin_salt = _HASH.gerar_salt()
        self.pin_hash = _HASH.gerar_hash(novo_pin, self.pin_salt)

    def get_pergunta_seguranca(self) -> str:
        return self.pergunta_seguranca


@dataclass
class Tarefa:
    """Representa uma tarefa ou hábito cadastrado pelo usuário no Rabit."""

    nome: str
    data_criacao: datetime
    id: int | None = None
    descricao: str | None = None
    data_fim: datetime | None = None
    recompensa: int = 0
    repeticao: Repeticao | str = Repeticao.NENHUMA
    prioridade: Prioridade | str = Prioridade.BAIXA
    categoria: Categoria = Categoria.GERAL

    def validar(self, agora: datetime | None = None) -> None:
        """Valida nome obrigatório, recompensa não negativa, prazo futuro e enums da tarefa."""
        if not isinstance(self.nome, str) or not self.nome.strip():
            raise DadosInvalidosException("O nome da tarefa é obrigatório.")
        if isinstance(self.recompensa, bool) or not isinstance(self.recompensa, int) or self.recompensa < 0:
            raise DadosInvalidosException("A recompensa deve ser um inteiro maior ou igual a zero.")

        referencia = agora if agora is not None else datetime.now()
        if self.data_fim is not None and self.data_fim < referencia:
            raise DadosInvalidosException(
                "A data/hora de fim não pode ser anterior à data e hora atuais."
            )

        if isinstance(self.prioridade, str):
            try:
                self.prioridade = Prioridade(self.prioridade)
            except ValueError as erro:
                raise DadosInvalidosException("Prioridade inválida.") from erro
        elif not isinstance(self.prioridade, Prioridade):
            raise DadosInvalidosException("Prioridade inválida.")

        if isinstance(self.repeticao, str):
            try:
                self.repeticao = Repeticao(self.repeticao)
            except ValueError as erro:
                raise DadosInvalidosException("Repetição inválida.") from erro
        elif not isinstance(self.repeticao, Repeticao):
            raise DadosInvalidosException("Repetição inválida.")

    def atualizar_dados(
        self,
        nome: str,
        descricao: str | None,
        data_fim: datetime | None,
        recompensa: int,
        repeticao: Repeticao | str,
        prioridade: Prioridade | str,
    ) -> None:
        """Atualiza os campos editáveis da tarefa (preservando data_criacao) e revalida os dados."""
        self.nome = nome
        self.descricao = descricao
        self.data_fim = data_fim
        self.recompensa = recompensa
        self.repeticao = repeticao
        self.prioridade = prioridade
        self.validar()

    def esta_vencida(self, agora: datetime | None = None) -> bool:
        """Retorna True se a tarefa possui prazo definido e ele já passou em relação a `agora`."""
        referencia = agora or datetime.now()
        return self.data_fim is not None and self.data_fim < referencia

    def concluida_no_prazo(self, agora: datetime | None = None) -> bool:
        """Retorna True se a tarefa não tem prazo ou foi concluída até a data/hora limite."""
        referencia = agora or datetime.now()
        return self.data_fim is None or referencia <= self.data_fim


@dataclass
class Compra:
    item_id: int
    quantidade: int
    valor_pago: int
    data_hora: datetime
    id: int | None = None


@dataclass
class TransacaoMoeda:
    tipo: TipoTransacao
    valor: int
    data_hora: datetime
    origem: OrigemMoeda
    id: int | None = None


@dataclass
class RegistroConclusao:
    tarefa_nome: str
    data_conclusao: datetime
    no_prazo: bool
    categoria: Categoria = Categoria.GERAL
    id: int | None = None


@dataclass
class Meta:
    nome: str
    metrica: MetricaMeta
    alvo: int
    periodo: Periodo
    id: int | None = None


__all__ = [
    "Administrador",
    "Carteira",
    "Compra",
    "Meta",
    "Perfil",
    "RegistroConclusao",
    "Tarefa",
    "TransacaoMoeda",
    "Usuario",
]
