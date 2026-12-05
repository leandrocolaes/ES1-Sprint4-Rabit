"""Controlador responsável pelas operações de Tarefas (U.01 e U.02)."""
from datetime import datetime
from typing import Callable

from controllers._persistencia import traduzir_erros_de_banco
from dao.tarefa_dao import TarefaDAO
from models.entidades import Tarefa
from models.enums import CriterioOrganizacao, Prioridade, Repeticao
from models.exceptions import DadosInvalidosException, PermissaoNegadaException


class TarefaController:
    """Coordena a listagem (U.01) e a criação (U.02) de tarefas conforme o diagrama de classes."""

    def __init__(
        self,
        db_path=None,
        tarefa_dao: TarefaDAO | None = None,
        sessao=None,
        relogio: Callable[[], datetime] | None = None,
    ) -> None:
        """Inicializa o controlador com o DAO de tarefas, a sessão de perfil e o relógio opcional."""
        self.db_path = db_path
        self.tarefa_dao = tarefa_dao if tarefa_dao is not None else TarefaDAO(db_path)
        self.sessao = sessao
        self._relogio = relogio or datetime.now

    @traduzir_erros_de_banco("Não foi possível carregar a lista de tarefas. Tente novamente.")
    def listar_tarefas(
        self,
        ordenar_por: CriterioOrganizacao | str | None = CriterioOrganizacao.PRIORIDADE,
    ) -> list[Tarefa]:
        """Retorna todas as tarefas ordenadas por prioridade (padrão), prazo ou data de criação."""
        criterio = self._converter_criterio(ordenar_por)
        return self.tarefa_dao.buscar_todas(criterio)

    @traduzir_erros_de_banco("Não foi possível salvar a tarefa no banco de dados. Tente novamente.")
    def criar_tarefa(
        self,
        nome: str,
        descricao: str | None = None,
        data_fim: datetime | None = None,
        recompensa: int | None = None,
        repeticao: Repeticao | str | None = None,
        prioridade: Prioridade | str | None = None,
    ) -> Tarefa:
        """Valida permissões e dados, aplica valores padrão (Baixa, 0, Nenhuma) e persiste a tarefa."""
        if self.sessao is not None and not self.sessao.perfil_ativo().pode_criar_tarefa():
            raise PermissaoNegadaException("Administrador ativo. Desative antes de prosseguir.")

        nome_limpo = nome.strip() if isinstance(nome, str) else nome
        descricao_limpa = (
            descricao.strip() if isinstance(descricao, str) and descricao.strip() else None
        )
        recompensa_final = 0 if recompensa is None or recompensa == "" else recompensa
        prioridade_final = self._converter_prioridade(prioridade)
        repeticao_final = self._converter_repeticao(repeticao)

        agora = self._relogio()
        tarefa = Tarefa(
            nome=nome_limpo,
            data_criacao=agora,
            descricao=descricao_limpa,
            data_fim=data_fim,
            recompensa=recompensa_final,
            repeticao=repeticao_final,
            prioridade=prioridade_final,
        )
        tarefa.validar(agora)
        return self.tarefa_dao.inserir(tarefa)

    @staticmethod
    def _converter_criterio(
        ordenar_por: CriterioOrganizacao | str | None,
    ) -> CriterioOrganizacao:
        """Converte o critério de ordenação para `CriterioOrganizacao`, usando PRIORIDADE por padrão."""
        if ordenar_por is None or ordenar_por == "":
            return CriterioOrganizacao.PRIORIDADE
        if isinstance(ordenar_por, CriterioOrganizacao):
            return ordenar_por
        try:
            return CriterioOrganizacao(str(ordenar_por).upper())
        except ValueError as erro:
            raise DadosInvalidosException("Critério de ordenação inválido.") from erro

    @staticmethod
    def _converter_prioridade(prioridade: Prioridade | str | None) -> Prioridade:
        """Converte a prioridade informada para `Prioridade`, assumindo BAIXA quando omitida."""
        if prioridade is None or prioridade == "":
            return Prioridade.BAIXA
        if isinstance(prioridade, Prioridade):
            return prioridade
        try:
            return Prioridade(str(prioridade).upper())
        except ValueError as erro:
            raise DadosInvalidosException("Prioridade inválida.") from erro

    @staticmethod
    def _converter_repeticao(repeticao: Repeticao | str | None) -> Repeticao:
        """Converte a repetição informada para `Repeticao`, assumindo NENHUMA quando omitida."""
        if repeticao is None or repeticao == "":
            return Repeticao.NENHUMA
        if isinstance(repeticao, Repeticao):
            return repeticao
        try:
            return Repeticao(str(repeticao).upper())
        except ValueError as erro:
            raise DadosInvalidosException("Repetição inválida.") from erro
