from flask import Blueprint, redirect, render_template, request, session, url_for

from controllers.loja_controller import LojaController
from models.exceptions import (
    ItemNaoEncontradoException,
    PermissaoNegadaException,
    QuantidadeInvalidaException,
    RegraNegocioException,
    SaldoInsuficienteException,
)
from models.item import Item
from models.recibo_compra import ReciboCompra


class RabitView:
    """Camada de visualização principal do Rabit (alinhada ao diagrama R1 + PRG Flask)."""

    def __init__(self, controller: LojaController, dashboard_view=None) -> None:
        self.controller = controller
        self.dashboard_view = dashboard_view
        self.blueprint = Blueprint("loja", __name__)
        self.blueprint.add_url_rule("/loja", endpoint="exibir_loja", view_func=self.exibir_aba_loja, methods=["GET"])
        self.blueprint.add_url_rule(
            "/loja/comprar",
            endpoint="processar_compra",
            view_func=self.processar_compra,
            methods=["POST"],
        )

    def exibir_erro(self, mensagem: str) -> None:
        """Armazena uma mensagem amigável de erro na sessão para exibição após redirect."""
        session["erro_loja"] = mensagem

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
        """Exibe a aba Tarefas (placeholder até a integração do módulo de Tarefas)."""
        return render_template(
            "placeholder.html",
            titulo="Tarefas",
            descricao="O módulo de Tarefas está em desenvolvimento e será integrado em breve.",
            aba_ativa="tarefas",
            saldo=self.controller.obter_saldo_atual(),
        )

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
