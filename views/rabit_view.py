from flask import Blueprint, redirect, render_template, request, session, url_for

from controllers.loja_controller import LojaController
from models.exceptions import (
    ItemNaoEncontradoException,
    QuantidadeInvalidaException,
    RegraNegocioException,
    SaldoInsuficienteException,
)


class RabitView:
    """Camada de visualização Flask da Loja utilizando padrão PRG."""

    def __init__(self, controller: LojaController) -> None:
        self.controller = controller
        self.blueprint = Blueprint("loja", __name__)
        self.blueprint.add_url_rule("/loja", endpoint="exibir_loja", view_func=self.exibir_loja, methods=["GET"])
        self.blueprint.add_url_rule(
            "/loja/comprar",
            endpoint="processar_compra",
            view_func=self.processar_compra,
            methods=["POST"],
        )

    def exibir_erro(self, mensagem: str) -> None:
        """Armazena uma mensagem amigável de erro na sessão para exibição após redirect."""
        session["erro_loja"] = mensagem

    def exibir_loja(self):
        """Renderiza a página principal da Loja com itens, saldo e feedbacks da sessão."""
        itens = self.controller.listar_itens()
        saldo = self.controller.obter_saldo_atual()
        recibo = session.pop("recibo_compra", None)
        erro = session.pop("erro_loja", None)
        return render_template(
            "loja.html",
            itens=itens,
            saldo=saldo,
            recibo=recibo,
            erro=erro,
            aba_ativa="loja",
        )

    def processar_compra(self):
        """Processa o formulário de compra e redireciona (Post-Redirect-Get)."""
        try:
            id_item = int(request.form.get("id_item", ""))
            qtd = int(request.form.get("quantidade", ""))
        except (TypeError, ValueError):
            self.exibir_erro("Informe uma quantidade numérica válida para concluir a compra.")
            return redirect(url_for("loja.exibir_loja"))

        try:
            recibo = self.controller.comprar_item(id_item, qtd)
            session["recibo_compra"] = {
                "nome_item": recibo.nome_item,
                "quantidade": recibo.quantidade,
                "valor_pago": recibo.valor_pago,
                "saldo_restante": recibo.saldo_restante,
            }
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
