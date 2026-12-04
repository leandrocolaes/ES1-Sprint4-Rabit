import os

from flask import Flask, redirect, render_template, url_for

from controllers.loja_controller import LojaController
from database.connection import init_db
from views.rabit_view import RabitView


def create_app(db_path=None) -> Flask:
    """Cria e configura a aplicação Flask do Rabit."""
    init_db(db_path)

    app = Flask(__name__)
    app.secret_key = os.environ.get("RABIT_SECRET_KEY", "rabit-mvp-loja-secret-key")

    controller = LojaController(db_path=db_path)
    rabit_view = RabitView(controller)
    app.register_blueprint(rabit_view.blueprint)

    @app.route("/")
    def index():
        return redirect(url_for("loja.exibir_loja"))

    @app.route("/tarefas")
    def tarefas():
        return render_template(
            "placeholder.html",
            titulo="Tarefas",
            descricao="O módulo de Tarefas está em desenvolvimento e será integrado em breve.",
            aba_ativa="tarefas",
            saldo=controller.obter_saldo_atual(),
        )

    @app.route("/dashboard")
    def dashboard():
        return render_template(
            "placeholder.html",
            titulo="Dashboard",
            descricao="O Dashboard de progresso e ofensivas estará disponível nas próximas entregas.",
            aba_ativa="dashboard",
            saldo=controller.obter_saldo_atual(),
        )

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(debug=True)
