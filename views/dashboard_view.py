from flask import jsonify, render_template

from models.dashboard import DadosDashboard, Detalhe, FiltroDashboard
from models.enums import Categoria, Periodo
from models.excecoes import ErroPersistenciaException, RegraNegocioException
from views.serializacao import para_dict

OPCOES = {
    "periodos": [{"valor": "SEMANA", "rotulo": "Semana"}, {"valor": "MES", "rotulo": "Mês"},
                 {"valor": "TRIMESTRE", "rotulo": "3 meses"}],
    "categorias": [{"valor": c.name, "rotulo": c.rotulo} for c in Categoria],
    "rotulos_periodo": {p.name: p.rotulo for p in Periodo},
}


class DashboardView:
    """View da aba Dashboard. Só apresenta: sem regra de negócio nem cálculo aqui."""

    def __init__(self, controller, perfil_controller):
        self._controller = controller
        self._perfil_controller = perfil_controller

    # --- página (primeira carga já traz os dados, evitando uma segunda requisição)
    def exibir_aba_dashboard(self):
        try:
            dados = self._controller.carregar_dashboard(FiltroDashboard())
            perfil = self._perfil_controller.consultar_perfil()
        except ErroPersistenciaException as erro:
            return render_template("erro.html", aba_ativa="dashboard", mensagem=str(erro)), 500
        inicial = {"dados": para_dict(dados), "perfil": para_dict(perfil), "opcoes": OPCOES}
        return render_template("dashboard.html", aba_ativa="dashboard", inicial=inicial)

    # --- eventos da interface (JSON, sem recarregar a página)
    def atualizar(self, periodo: str | None, categoria: str | None):
        try:
            filtro = FiltroDashboard.de_texto(periodo, categoria)
            return self.exibir_dashboard(self._controller.carregar_dashboard(filtro))
        except RegraNegocioException as erro:
            return self.exibir_erro(str(erro), 400)
        except ErroPersistenciaException as erro:
            return self.exibir_erro(str(erro), 500)

    def detalhar(self, tipo: str | None, periodo: str | None, categoria: str | None, referencia: str | None):
        try:
            filtro = FiltroDashboard.de_texto(periodo, categoria)
            return self.exibir_detalhe(self._controller.carregar_detalhe(tipo or "", filtro, referencia))
        except RegraNegocioException as erro:
            return self.exibir_erro(str(erro), 400)
        except ErroPersistenciaException as erro:
            return self.exibir_erro(str(erro), 500)

    def exibir_dashboard(self, dados: DadosDashboard):
        return jsonify(para_dict(dados))

    def exibir_detalhe(self, detalhe: Detalhe):
        return jsonify(para_dict(detalhe))

    def exibir_erro(self, mensagem: str, status: int = 400):
        return jsonify({"erro": mensagem}), status
