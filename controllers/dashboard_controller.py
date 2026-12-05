from datetime import date

from controllers._persistencia import traduzir_erros_de_banco
from models.dashboard import Dashboard, DadosDashboard, Detalhe, FiltroDashboard


class DashboardController:
    """Controller fino: aplica a permissão do perfil e delega o cálculo ao Dashboard (modelo)."""

    def __init__(self, dashboard: Dashboard, sessao):
        self._dashboard = dashboard
        self._sessao = sessao

    @traduzir_erros_de_banco("Não foi possível carregar o Dashboard agora. Tente novamente.")
    def carregar_dashboard(self, filtro: FiltroDashboard | None = None) -> DadosDashboard:
        filtro = filtro or FiltroDashboard()
        hoje = date.today()
        dados = self._dashboard.consolidar(hoje, filtro)
        if self._sessao.perfil_ativo().pode_gerir_loja():          # métricas da economia: só Administrador
            dados.economia = self._dashboard.resumo_economia(filtro, hoje)
        return dados

    @traduzir_erros_de_banco("Não foi possível carregar os detalhes agora. Tente novamente.")
    def carregar_detalhe(self, tipo: str, filtro: FiltroDashboard, referencia: str | None = None) -> Detalhe:
        return self._dashboard.detalhar(tipo, filtro, date.today(), referencia)
