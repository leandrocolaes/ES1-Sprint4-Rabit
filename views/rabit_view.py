from datetime import datetime

from flask import Blueprint, redirect, render_template, request, session, url_for

from controllers.loja_controller import LojaController
from controllers.tarefa_controller import TarefaController
from models.entidades import Tarefa
from models.enums import CriterioOrganizacao, Prioridade, Repeticao
from models.exceptions import (
    DadosInvalidosException,
    ErroPersistenciaException,
    ItemNaoEncontradoException,
    PermissaoNegadaException,
    QuantidadeInvalidaException,
    RegraNegocioException,
    SaldoInsuficienteException,
    TarefaNaoEncontradaException,
)
from models.item import Item
from models.recibo_compra import ReciboCompra


class RabitView:
    """Camada de visualização principal do Rabit (alinhada ao diagrama R1 + PRG Flask)."""

    def __init__(
        self,
        controller: LojaController,
        dashboard_view=None,
        tarefa_controller: TarefaController | None = None,
    ) -> None:
        """Inicializa a view principal com os controladores de Loja, Dashboard e Tarefas."""
        self.controller = controller
        self.dashboard_view = dashboard_view
        self.tarefa_controller = (
            tarefa_controller
            if tarefa_controller is not None
            else TarefaController(db_path=controller.db_path, sessao=getattr(controller, "sessao", None))
        )
        self.blueprint = Blueprint("loja", __name__)
        self.blueprint.add_url_rule("/loja", endpoint="exibir_loja", view_func=self.exibir_aba_loja, methods=["GET"])
        self.blueprint.add_url_rule(
            "/loja/comprar",
            endpoint="processar_compra",
            view_func=self.processar_compra,
            methods=["POST"],
        )

    def exibir_erro(self, mensagem: str, escopo: str = "loja") -> None:
        """Armazena uma mensagem amigável de erro na sessão para exibição após redirect."""
        chave = "erro_tarefa" if escopo == "tarefas" else "erro_loja"
        session[chave] = mensagem

    def exibir_comemoracao(self, recibo: ReciboCompra) -> None:
        """Registra o recibo de compra na sessão para exibir o banner de comemoração e acionar o som."""
        session["recibo_compra"] = {
            "nome_item": recibo.nome_item,
            "quantidade": recibo.quantidade,
            "valor_pago": recibo.valor_pago,
            "saldo_restante": recibo.saldo_restante,
        }

    def exibir_itens(self, itens: list[Item]):
        """Renderiza a lista de itens na aba Loja."""
        saldo = self.controller.obter_saldo_atual()
        recibo = session.pop("recibo_compra", None)
        erro = session.pop("erro_loja", None)
        perfil_ativo = (
            self.controller.sessao.descrever()
            if getattr(self.controller, "sessao", None) is not None
            else None
        )
        return render_template(
            "loja.html",
            itens=itens,
            saldo=saldo,
            recibo=recibo,
            erro=erro,
            perfil_ativo=perfil_ativo,
            aba_ativa="loja",
        )

    def exibir_aba_loja(self):
        """Exibe a aba Loja listando os itens ordenados por criação."""
        return self.exibir_itens(self.controller.listar_itens())

    def exibir_loja(self):
        """Alias compatível com a rota original da Loja."""
        return self.exibir_aba_loja()

    def exibir_aba_dashboard(self):
        """Delega a exibição da aba Dashboard à DashboardView quando integrada."""
        if self.dashboard_view is not None:
            return self.dashboard_view.exibir_aba_dashboard()
        return render_template(
            "placeholder.html",
            titulo="Dashboard",
            descricao="O módulo de Dashboard ainda não está disponível.",
            aba_ativa="dashboard",
            saldo=self.controller.obter_saldo_atual(),
        )

    def exibir_aba_tarefas(self):
        """Exibe a aba Tarefas inicialmente ordenada por prioridade ou pelo critério selecionado (U.01)."""
        criterio_param = request.args.get("ordenar_por")
        return self.selecionar_ordenacao(criterio_param or CriterioOrganizacao.PRIORIDADE)

    def selecionar_ordenacao(self, criterio: CriterioOrganizacao | str):
        """Reordena a lista de tarefas conforme o critério escolhido (PRIORIDADE, PRAZO ou DATA_CRIACAO)."""
        try:
            criterio_enum = (
                criterio
                if isinstance(criterio, CriterioOrganizacao)
                else CriterioOrganizacao(str(criterio).upper())
            )
        except ValueError:
            criterio_enum = CriterioOrganizacao.PRIORIDADE
            self.exibir_erro("Critério de ordenação inválido. Exibindo por prioridade.", escopo="tarefas")

        try:
            tarefas = self.tarefa_controller.listar_tarefas(criterio_enum)
        except ErroPersistenciaException as exc:
            self.exibir_erro(str(exc), escopo="tarefas")
            tarefas = []

        return self.exibir_lista_tarefas(tarefas, criterio_atual=criterio_enum)

    def exibir_lista_tarefas(
        self,
        tarefas: list[Tarefa],
        criterio_atual: CriterioOrganizacao = CriterioOrganizacao.PRIORIDADE,
    ):
        """Renderiza a aba Tarefas com a listagem, ordenação ativa e estado do formulário de criação."""
        saldo = self.controller.obter_saldo_atual()
        erro = session.pop("erro_tarefa", None)
        sucesso = session.pop("sucesso_tarefa", None)
        form_dados = session.pop("form_tarefa", None)
        abrir_modal = session.pop("abrir_modal_tarefa", False)
        perfil_ativo = (
            self.controller.sessao.descrever()
            if getattr(self.controller, "sessao", None) is not None
            else None
        )
        return render_template(
            "tarefas.html",
            tarefas=tarefas,
            criterio_atual=criterio_atual,
            criterios=CriterioOrganizacao,
            prioridades=Prioridade,
            repeticoes=Repeticao,
            saldo=saldo,
            erro=erro,
            sucesso=sucesso,
            form_dados=form_dados or {},
            abrir_modal=abrir_modal,
            perfil_ativo=perfil_ativo,
            aba_ativa="tarefas",
        )

    def solicitar_nova_tarefa(self):
        """Verifica permissão do perfil ativo e solicita abertura do formulário de nova tarefa (U.02)."""
        sessao = getattr(self.tarefa_controller, "sessao", None)
        if sessao is not None and not sessao.perfil_ativo().pode_criar_tarefa():
            self.exibir_erro("Administrador ativo. Desative antes de prosseguir.", escopo="tarefas")
            return redirect(url_for("tarefas"))

        session["abrir_modal_tarefa"] = True
        return redirect(url_for("tarefas"))

    def confirmar_nova_tarefa(
        self,
        nome: str,
        descricao: str | None = None,
        data_fim: datetime | None = None,
        recompensa: int | None = None,
        repeticao: Repeticao | str | None = None,
        prioridade: Prioridade | str | None = None,
    ) -> Tarefa:
        """Aciona o TarefaController para validar e cadastrar uma nova tarefa (U.02)."""
        return self.tarefa_controller.criar_tarefa(
            nome=nome,
            descricao=descricao,
            data_fim=data_fim,
            recompensa=recompensa,
            repeticao=repeticao,
            prioridade=prioridade,
        )

    def cancelar_nova_tarefa(self):
        """Descarta dados temporários do formulário de nova tarefa e retorna à lista sem salvar (U.02)."""
        session.pop("form_tarefa", None)
        session.pop("abrir_modal_tarefa", None)
        return redirect(url_for("tarefas"))

    def completar_tarefa_selecionada(self, id_tarefa: int) -> None:
        """Aciona o TarefaController para concluir a tarefa selecionada e creditar a recompensa (U.03)."""
        self.tarefa_controller.completar_tarefa(id_tarefa)

    def processar_conclusao_tarefa(self, id_tarefa: int):
        """Processa a conclusão de uma tarefa (PRG), atualizando saldo e lista com feedback amigável."""
        ordenar_por = request.form.get("ordenar_por") or CriterioOrganizacao.PRIORIDADE.value
        try:
            tarefa = self.tarefa_controller.tarefa_dao.buscar_por_id(id_tarefa)
            self.completar_tarefa_selecionada(id_tarefa)
            if tarefa is not None and tarefa.recompensa > 0:
                session["sucesso_tarefa"] = (
                    f'Tarefa "{tarefa.nome}" concluída! +{tarefa.recompensa} moedas adicionadas ao seu saldo.'
                )
            else:
                session["sucesso_tarefa"] = "Tarefa concluída com sucesso!"
        except (
            PermissaoNegadaException,
            TarefaNaoEncontradaException,
            DadosInvalidosException,
            RegraNegocioException,
            ErroPersistenciaException,
        ) as exc:
            self.exibir_erro(str(exc), escopo="tarefas")
        except Exception:
            self.exibir_erro("Não foi possível concluir a tarefa agora. Tente novamente.", escopo="tarefas")

        return redirect(url_for("tarefas", ordenar_por=ordenar_por))

    def processar_nova_tarefa(self):
        """Processa o envio do formulário de criação de tarefa (PRG), preservando dados em caso de erro."""
        ordenar_por = request.form.get("ordenar_por") or CriterioOrganizacao.PRIORIDADE.value
        nome = request.form.get("nome", "")
        descricao = request.form.get("descricao", "")
        data_fim_raw = (request.form.get("data_fim") or "").strip()
        recompensa_raw = (request.form.get("recompensa") or "").strip()
        repeticao_raw = (request.form.get("repeticao") or "").strip()
        prioridade_raw = (request.form.get("prioridade") or "").strip()

        dados_preservados = {
            "nome": nome,
            "descricao": descricao,
            "data_fim": data_fim_raw,
            "recompensa": recompensa_raw,
            "repeticao": repeticao_raw or Repeticao.NENHUMA.value,
            "prioridade": prioridade_raw or Prioridade.BAIXA.value,
        }

        try:
            data_fim = self._converter_data_fim(data_fim_raw)
            recompensa = self._converter_recompensa(recompensa_raw)
            self.confirmar_nova_tarefa(
                nome=nome,
                descricao=descricao,
                data_fim=data_fim,
                recompensa=recompensa,
                repeticao=repeticao_raw or None,
                prioridade=prioridade_raw or None,
            )
            session["sucesso_tarefa"] = "Tarefa criada com sucesso!"
            session.pop("form_tarefa", None)
            session.pop("abrir_modal_tarefa", None)
        except PermissaoNegadaException as exc:
            self.exibir_erro(str(exc), escopo="tarefas")
            session.pop("abrir_modal_tarefa", None)
        except (DadosInvalidosException, RegraNegocioException, ErroPersistenciaException) as exc:
            self.exibir_erro(str(exc), escopo="tarefas")
            session["form_tarefa"] = dados_preservados
            session["abrir_modal_tarefa"] = True
        except Exception:
            self.exibir_erro("Não foi possível criar a tarefa agora. Tente novamente.", escopo="tarefas")
            session["form_tarefa"] = dados_preservados
            session["abrir_modal_tarefa"] = True

        return redirect(url_for("tarefas", ordenar_por=ordenar_por))

    @staticmethod
    def _converter_data_fim(valor: str) -> datetime | None:
        """Converte a string de data/hora do formulário para `datetime` (ou `None` se vazia)."""
        if not valor:
            return None
        for formato in ("%Y-%m-%dT%H:%M", "%Y-%m-%dT%H:%M:%S", "%d/%m/%Y %H:%M"):
            try:
                return datetime.strptime(valor, formato)
            except ValueError:
                continue
        raise DadosInvalidosException("Informe uma data/hora de fim válida.")

    @staticmethod
    def _converter_recompensa(valor: str) -> int | None:
        """Converte o campo de recompensa em inteiro (ou `None` para aplicar o padrão 0)."""
        if not valor:
            return None
        try:
            return int(valor)
        except ValueError as erro:
            raise DadosInvalidosException(
                "A recompensa deve ser um número inteiro maior ou igual a zero."
            ) from erro

    def confirmar_compra(self, id_item: int, qtd: int) -> ReciboCompra:
        """Aciona o controller para efetivar a compra de `qtd` unidades do item."""
        return self.controller.comprar_item(id_item, qtd)

    def processar_compra(self):
        """Processa o formulário de compra e redireciona (Post-Redirect-Get)."""
        try:
            id_item = int(request.form.get("id_item", ""))
            qtd = int(request.form.get("quantidade", ""))
        except (TypeError, ValueError):
            self.exibir_erro("Informe uma quantidade numérica válida para concluir a compra.")
            return redirect(url_for("loja.exibir_loja"))

        try:
            recibo = self.confirmar_compra(id_item, qtd)
            self.exibir_comemoracao(recibo)
        except PermissaoNegadaException as exc:
            self.exibir_erro(str(exc))
        except SaldoInsuficienteException:
            self.exibir_erro(
                "Moedas insuficientes! Conclua mais tarefas para acumular saldo e resgatar este item."
            )
        except QuantidadeInvalidaException:
            self.exibir_erro("Escolha pelo menos 1 unidade para realizar a compra.")
        except ItemNaoEncontradoException:
            self.exibir_erro("Não encontramos esse item na loja. Atualize a página e tente novamente.")
        except RegraNegocioException as exc:
            self.exibir_erro(str(exc))
        except Exception:
            self.exibir_erro("Não foi possível concluir sua compra agora. Tente novamente em instantes.")

        return redirect(url_for("loja.exibir_loja"))
