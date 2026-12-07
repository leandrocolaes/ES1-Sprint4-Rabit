"""Controlador responsável pelas operações de Tarefas (U.01, U.02 e U.03)."""
from datetime import datetime
from typing import Callable

from controllers._persistencia import traduzir_erros_de_banco
from dao.carteira_dao import CarteiraDAO
from dao.registro_conclusao_dao import RegistroConclusaoDAO
from dao.tarefa_dao import TarefaDAO
from dao.transacao_moeda_dao import TransacaoMoedaDAO
from database.connection import get_connection
from models.entidades import RegistroConclusao, Tarefa, TransacaoMoeda
from models.enums import CriterioOrganizacao, OrigemMoeda, Prioridade, Repeticao, TipoTransacao
from models.exceptions import (
    DadosInvalidosException,
    PermissaoNegadaException,
    TarefaNaoEncontradaException,
)


class TarefaController:
    """Coordena listagem (U.01), criação (U.02) e conclusão (U.03) de tarefas conforme o diagrama."""

    def __init__(
        self,
        db_path=None,
        tarefa_dao: TarefaDAO | None = None,
        sessao=None,
        relogio: Callable[[], datetime] | None = None,
        carteira_dao: CarteiraDAO | None = None,
        registro_dao: RegistroConclusaoDAO | None = None,
        transacao_dao: TransacaoMoedaDAO | None = None,
    ) -> None:
        """Inicializa o controlador com os DAOs necessários, a sessão de perfil e o relógio opcional."""
        self.db_path = db_path
        self.tarefa_dao = tarefa_dao if tarefa_dao is not None else TarefaDAO(db_path)
        self.carteira_dao = carteira_dao if carteira_dao is not None else CarteiraDAO(db_path)
        self.registro_dao = registro_dao if registro_dao is not None else RegistroConclusaoDAO(db_path)
        self.transacao_dao = transacao_dao if transacao_dao is not None else TransacaoMoedaDAO(db_path)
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

    @traduzir_erros_de_banco("Não foi possível concluir a tarefa agora. Nenhuma alteração foi salva.")
    def completar_tarefa(self, id_tarefa: int) -> None:
        """Conclui a tarefa de forma atômica: credita moedas, remove da lista e atualiza histórico (U.03)."""
        if self.sessao is not None and not self.sessao.perfil_ativo().pode_completar_tarefa():
            raise PermissaoNegadaException(
                "Apenas o perfil Usuário pode completar tarefas. Desative o modo Administrador para continuar."
            )

        if isinstance(id_tarefa, bool) or not isinstance(id_tarefa, int) or id_tarefa <= 0:
            raise DadosInvalidosException("Identificador de tarefa inválido.")

        tarefa = self.tarefa_dao.buscar_por_id(id_tarefa)
        if tarefa is None:
            raise TarefaNaoEncontradaException("A tarefa selecionada não foi encontrada.")

        agora = self._relogio()
        recompensa = tarefa.recompensa
        carteira = self.carteira_dao.obter()
        if recompensa > 0:
            carteira.creditar(recompensa)

        registro = RegistroConclusao(
            tarefa_nome=tarefa.nome,
            data_conclusao=agora,
            no_prazo=tarefa.concluida_no_prazo(agora),
            categoria=tarefa.categoria,
        )

        conn = get_connection(self.db_path)
        try:
            conn.execute("BEGIN")
            if recompensa > 0:
                self.carteira_dao.atualizar(carteira, conn=conn)
                self.transacao_dao.inserir(
                    TransacaoMoeda(TipoTransacao.GANHO, recompensa, agora, OrigemMoeda.TAREFA),
                    conn=conn,
                )
            self.tarefa_dao.remover(tarefa, conn=conn)
            self.registro_dao.inserir(registro, conn=conn)
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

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
