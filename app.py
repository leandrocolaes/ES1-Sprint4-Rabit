from datetime import date
import os

from flask import Flask, redirect, render_template, request, url_for

from controllers.dashboard_controller import DashboardController
from controllers.economia_controller import EconomiaController
from controllers.loja_controller import LojaController
from controllers.perfil_controller import PerfilController
from controllers.pin_controller import PinController
from controllers.tarefa_controller import TarefaController
from dao.administrador_dao import AdministradorDAO
from dao.carteira_dao import CarteiraDAO
from dao.compra_dao import CompraDAO
from dao.item_dao import ItemDAO
from dao.meta_dao import MetaDAO
from dao.registro_conclusao_dao import RegistroConclusaoDAO
from dao.tarefa_dao import TarefaDAO
from dao.transacao_moeda_dao import TransacaoMoedaDAO
from dao.usuario_dao import UsuarioDAO
from database.connection import init_db
from models.dashboard import Dashboard
from models.sessao_perfil import SessaoPerfil
from views.dashboard_view import DashboardView
from views.perfil_view import PerfilView
from views.rabit_view import RabitView


def create_app(db_path=None, registrar_uso: bool = False, relogio=None) -> Flask:
    """Cria e configura a aplicação Flask unificada do Rabit (Loja + Dashboard + Perfis)."""
    init_db(db_path)

    app = Flask(__name__)
    app.secret_key = os.environ.get("RABIT_SECRET_KEY", "rabit-mvp-loja-secret-key")

    usuario_dao = UsuarioDAO(db_path)
    administrador_dao = AdministradorDAO(db_path)
    carteira_dao = CarteiraDAO(db_path)
    item_dao = ItemDAO(db_path)
    compra_dao = CompraDAO(db_path)
    transacao_dao = TransacaoMoedaDAO(db_path)
    registro_dao = RegistroConclusaoDAO(db_path)
    tarefa_dao = TarefaDAO(db_path)
    meta_dao = MetaDAO(db_path)

    sessao = SessaoPerfil(usuario_dao, administrador_dao)

    loja_controller = LojaController(
        db_path=db_path,
        item_dao=item_dao,
        usuario_dao=usuario_dao,
        compra_dao=compra_dao,
        transacao_dao=transacao_dao,
        sessao=sessao,
    )
    opcoes = {"relogio": relogio} if relogio else {}
    dashboard = Dashboard(
        registro_dao,
        transacao_dao,
        compra_dao,
        usuario_dao,
        tarefa_dao,
        carteira_dao,
        meta_dao,
        **opcoes,
    )
    dashboard_view = DashboardView(DashboardController(dashboard, sessao), PerfilController(sessao))
    perfil_view = PerfilView(
        PerfilController(sessao),
        PinController(administrador_dao),
        EconomiaController(sessao, carteira_dao),
    )

    tarefa_controller = TarefaController(
        db_path=db_path,
        tarefa_dao=tarefa_dao,
        sessao=sessao,
        relogio=relogio,
        carteira_dao=carteira_dao,
        registro_dao=registro_dao,
        transacao_dao=transacao_dao,
    )
    rabit_view = RabitView(
        loja_controller,
        dashboard_view=dashboard_view,
        tarefa_controller=tarefa_controller,
    )
    app.register_blueprint(rabit_view.blueprint)

    if registrar_uso:
        usuario = usuario_dao.obter()
        usuario.registrar_uso(date.today())
        usuario_dao.atualizar(usuario)

    @app.route("/")
    def index():
        return redirect(url_for("loja.exibir_loja"))

    @app.route("/dashboard", endpoint="dashboard")
    def dashboard_pagina():
        return rabit_view.exibir_aba_dashboard()

    @app.route("/tarefas", methods=["GET"])
    def tarefas():
        """Exibe a aba de Tarefas com ordenação selecionável (U.01)."""
        return rabit_view.exibir_aba_tarefas()

    @app.route("/tarefas/nova", methods=["GET"])
    def nova_tarefa():
        """Solicita abertura do formulário de nova tarefa verificando permissão do perfil (U.02)."""
        return rabit_view.solicitar_nova_tarefa()

    @app.route("/tarefas/criar", methods=["POST"])
    def criar_tarefa():
        """Processa a criação de uma nova tarefa via formulário (U.02)."""
        return rabit_view.processar_nova_tarefa()

    @app.route("/tarefas/cancelar", methods=["POST"])
    def cancelar_tarefa():
        """Cancela a criação de tarefa descartando os dados preenchidos (U.02)."""
        return rabit_view.cancelar_nova_tarefa()

    @app.route("/tarefas/<int:id_tarefa>/completar", methods=["POST"])
    def completar_tarefa(id_tarefa: int):
        """Conclui a tarefa selecionada, credita moedas e remove da lista (U.03)."""
        return rabit_view.processar_conclusao_tarefa(id_tarefa)

    # ---- API JSON do Dashboard, Perfis, PIN e Economia (U.07 / U.08 / A.03)
    @app.get("/api/dashboard")
    def api_dashboard():
        return dashboard_view.atualizar(request.args.get("periodo"), request.args.get("categoria"))

    @app.get("/api/detalhe")
    def api_detalhe():
        return dashboard_view.detalhar(
            request.args.get("tipo"),
            request.args.get("periodo"),
            request.args.get("categoria"),
            request.args.get("ref"),
        )

    @app.get("/api/perfil")
    def api_perfil():
        return perfil_view.exibir_perfil()

    @app.post("/api/perfil/administrador")
    def api_perfil_administrador():
        return perfil_view.alternar_para_administrador((request.get_json(silent=True) or {}).get("pin"))

    @app.post("/api/perfil/usuario")
    def api_perfil_usuario():
        return perfil_view.alternar_para_usuario()

    @app.post("/api/pin")
    def api_pin():
        corpo = request.get_json(silent=True) or {}
        return perfil_view.confirmar_criacao(corpo.get("pin"), corpo.get("pergunta"), corpo.get("resposta"))

    @app.post("/api/economia/saldo")
    def api_saldo():
        return perfil_view.definir_saldo((request.get_json(silent=True) or {}).get("valor"))

    return app


if __name__ == "__main__":
    create_app(registrar_uso=True).run(host="127.0.0.1", port=5000, debug=True)
