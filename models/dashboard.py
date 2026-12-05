"""Dashboard: serviço de agregação. Não guarda dados: tudo é calculado a cada acesso (RNG-4)."""
import time as _tempo
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from typing import Callable

from models.enums import (Categoria, MetricaMeta, Periodo, TipoTransacao,
                          primeiro_dia_do_mes, segunda_da_semana)
from models.excecoes import DadosInvalidosException

LIMITE_RANKING = 5
SEMANAS_MAPA_CALOR = 16
MARCOS_STREAK = (7, 14, 30, 60, 100)
DIAS_SEM_CONCLUIR_PARA_ALERTA = 2
PERIODOS_RESUMO = (Periodo.DIA, Periodo.SEMANA, Periodo.MES)


# ------------------------------------------------------------------ DTOs
@dataclass(frozen=True)
class FiltroDashboard:
    periodo: Periodo = Periodo.SEMANA
    categoria: Categoria | None = None

    @classmethod
    def de_texto(cls, periodo: str | None, categoria: str | None) -> "FiltroDashboard":
        try:
            p = Periodo[periodo.upper()] if periodo else Periodo.SEMANA
        except KeyError:
            raise DadosInvalidosException("Período inválido.") from None
        if not categoria or categoria.upper() == "TODAS":
            return cls(p, None)
        try:
            return cls(p, Categoria[categoria.upper()])
        except KeyError:
            raise DadosInvalidosException("Categoria inválida.") from None


@dataclass(frozen=True)
class ItemRanking:
    emoji: str
    nome_item: str
    quantidade_total: int
    valor_total: int = 0


@dataclass
class Comparativo:
    atual: float | None
    anterior: float | None
    rotulo_comparacao: str
    delta_pontos: float | None = field(init=False, default=None)

    def __post_init__(self):
        if self.atual is not None and self.anterior is not None:
            self.delta_pontos = round(self.atual - self.anterior, 1)


@dataclass(frozen=True)
class ProgressoMeta:
    nome: str
    atual: int
    alvo: int
    percentual: float
    concluida: bool
    periodo: str


@dataclass(frozen=True)
class PontoSerie:
    data: date
    quantidade: int


@dataclass
class SerieConstancia:
    granularidade: str            # "dia" | "semana"
    pontos: list[PontoSerie] = field(default_factory=list)


@dataclass(frozen=True)
class DesempenhoCategoria:
    categoria: Categoria
    concluidas: int
    no_prazo: int
    percentual_no_prazo: float


@dataclass(frozen=True)
class CelulaCalor:
    data: date
    quantidade: int
    nivel: int                    # 0 (nenhuma) a 4 (máxima)


@dataclass(frozen=True)
class AlertaRotina:
    tipo: str                     # "SEM_CONCLUSOES" | "OFENSIVA_INTERROMPIDA"
    mensagem: str


@dataclass
class ResumoEconomia:
    saldo: int
    ganho_total: int
    gasto_total: int
    ganho_periodo: int
    gasto_periodo: int
    itens: list[ItemRanking] = field(default_factory=list)


@dataclass(frozen=True)
class LinhaDetalhe:
    titulo: str
    subtitulo: str = ""
    valor: str = ""


@dataclass
class Detalhe:
    tipo: str
    titulo: str
    resumo: list[tuple[str, str]] = field(default_factory=list)
    linhas: list[LinhaDetalhe] = field(default_factory=list)
    vazio: str = "Nada para mostrar."


@dataclass
class DadosDashboard:
    filtro: FiltroDashboard = field(default_factory=FiltroDashboard)
    # KPIs
    streak: int = 0
    marco_streak: int | None = None
    alerta: AlertaRotina | None = None
    taxa_conclusao: Comparativo | None = None
    saldo: int = 0
    metas: list[ProgressoMeta] = field(default_factory=list)
    # gráficos
    serie_constancia: SerieConstancia = field(default_factory=lambda: SerieConstancia("dia"))
    desempenho_categorias: list[DesempenhoCategoria] = field(default_factory=list)
    mapa_calor: list[CelulaCalor] = field(default_factory=list)
    # RNG-4 (resumo geral, sem filtro de categoria)
    tarefas_completadas: dict[Periodo, int] = field(default_factory=dict)
    tarefas_fora_do_prazo_mes: int = 0
    moedas_ganhas: dict[Periodo, int] = field(default_factory=dict)
    moedas_gastas: dict[Periodo, int] = field(default_factory=dict)
    ranking_itens: list[ItemRanking] = field(default_factory=list)
    # somente Administrador
    economia: ResumoEconomia | None = None
    tempo_ms: float = 0.0


# ------------------------------------------------------------------ serviço
def _fmt_dia(d: date) -> str:
    nomes = ["seg", "ter", "qua", "qui", "sex", "sáb", "dom"]
    return f"{d.strftime('%d/%m')} ({nomes[d.weekday()]})"


class Dashboard:
    def __init__(self, registro_dao, transacao_dao, compra_dao, usuario_dao, tarefa_dao,
                 carteira_dao, meta_dao, relogio: Callable[[], datetime] = datetime.now):
        self._registro_dao = registro_dao
        self._transacao_dao = transacao_dao
        self._compra_dao = compra_dao
        self._usuario_dao = usuario_dao
        self._tarefa_dao = tarefa_dao
        self._carteira_dao = carteira_dao
        self._meta_dao = meta_dao
        self._relogio = relogio

    # ---- indicadores do RNG-4
    def tarefas_completadas(self, p: Periodo, hoje: date | None = None, categoria: Categoria | None = None) -> int:
        ref = hoje or self._relogio().date()
        return self._registro_dao.contar_concluidas(p.inicio(ref), p.fim(ref), categoria)

    def tarefas_fora_do_prazo(self, hoje: date | None = None, categoria: Categoria | None = None) -> int:
        """Concluídas com atraso no mês + ainda abertas e já vencidas no mês."""
        ref = hoje or self._relogio().date()
        ini, fim = Periodo.MES.inicio(ref), Periodo.MES.fim(ref)
        com_atraso = self._registro_dao.contar_fora_do_prazo(ini, fim, categoria)
        vencidas = self._tarefa_dao.contar_vencidas_abertas(ini, fim, categoria, self._relogio())
        return com_atraso + vencidas

    def streak(self, hoje: date | None = None) -> int:
        ref = hoje or self._relogio().date()
        return self._usuario_dao.obter().get_streak_efetivo(ref)

    def moedas_ganhas(self, p: Periodo, hoje: date | None = None) -> int:
        ref = hoje or self._relogio().date()
        return self._transacao_dao.somar_valor(TipoTransacao.GANHO, p.inicio(ref), p.fim(ref))

    def moedas_gastas(self, p: Periodo, hoje: date | None = None) -> int:
        ref = hoje or self._relogio().date()
        return self._transacao_dao.somar_valor(TipoTransacao.GASTO, p.inicio(ref), p.fim(ref))

    def ranking_itens(self) -> list[ItemRanking]:
        return self._compra_dao.ranking_itens(LIMITE_RANKING)

    # ---- indicadores adicionais do painel
    def taxa_conclusao(self, p: Periodo, hoje: date, categoria: Categoria | None = None) -> Comparativo:
        """Concluídas / (concluídas + abertas já vencidas), comparada ao período anterior."""
        atual = self._taxa(p.inicio(hoje), p.fim(hoje), categoria)
        ini_ant, fim_ant = p.intervalo_anterior(hoje)
        return Comparativo(atual, self._taxa(ini_ant, fim_ant, categoria), p.rotulo_anterior)

    def _taxa(self, inicio: datetime, fim: datetime, categoria) -> float | None:
        concluidas = self._registro_dao.contar_concluidas(inicio, fim, categoria)
        vencidas = self._tarefa_dao.contar_vencidas_abertas(inicio, fim, categoria, self._relogio())
        total = concluidas + vencidas
        return None if total == 0 else round(100 * concluidas / total, 1)

    def saldo_atual(self) -> int:
        return self._carteira_dao.obter().get_saldo()

    def progresso_metas(self, hoje: date) -> list[ProgressoMeta]:
        resultado = []
        for meta in self._meta_dao.listar():
            if meta.metrica is MetricaMeta.TAREFAS_COMPLETADAS:
                atual = self.tarefas_completadas(meta.periodo, hoje)
            elif meta.metrica is MetricaMeta.MOEDAS_GANHAS:
                atual = self.moedas_ganhas(meta.periodo, hoje)
            else:
                atual = self.streak(hoje)
            pct = round(min(100.0, 100 * atual / meta.alvo), 1)
            resultado.append(ProgressoMeta(meta.nome, atual, meta.alvo, pct, atual >= meta.alvo,
                                           meta.periodo.rotulo))
        return resultado

    def serie_constancia(self, p: Periodo, hoje: date, categoria: Categoria | None) -> SerieConstancia:
        """Tarefas concluídas por dia (por semana no trimestre)."""
        ini = p.inicio(hoje).date()
        fim = min(p.fim(hoje).date(), hoje + timedelta(days=1))
        por_dia = self._registro_dao.contar_por_dia(datetime.combine(ini, time.min),
                                                    datetime.combine(fim, time.min), categoria)
        dias = [ini + timedelta(days=i) for i in range((fim - ini).days)]
        if p is not Periodo.TRIMESTRE:
            return SerieConstancia("dia", [PontoSerie(d, por_dia.get(d, 0)) for d in dias])
        semanas: dict[date, int] = {}
        for d in dias:
            semanas[segunda_da_semana(d)] = semanas.get(segunda_da_semana(d), 0) + por_dia.get(d, 0)
        return SerieConstancia("semana", [PontoSerie(d, q) for d, q in sorted(semanas.items())])

    def desempenho_categorias(self, p: Periodo, hoje: date) -> list[DesempenhoCategoria]:
        linhas = self._registro_dao.desempenho_por_categoria(p.inicio(hoje), p.fim(hoje))
        lista = [DesempenhoCategoria(c, total, no_prazo, round(100 * no_prazo / total, 1))
                 for c, total, no_prazo in linhas if total > 0]
        return sorted(lista, key=lambda x: (-x.concluidas, x.categoria.rotulo))

    def mapa_de_calor(self, hoje: date, categoria: Categoria | None) -> list[CelulaCalor]:
        inicio = segunda_da_semana(hoje) - timedelta(weeks=SEMANAS_MAPA_CALOR - 1)
        por_dia = self._registro_dao.contar_por_dia(datetime.combine(inicio, time.min),
                                                    datetime.combine(hoje + timedelta(days=1), time.min),
                                                    categoria)
        maximo = max(por_dia.values(), default=0)
        celulas = []
        for i in range((hoje - inicio).days + 1):
            d = inicio + timedelta(days=i)
            q = por_dia.get(d, 0)
            nivel = 0 if q == 0 else max(1, min(4, -(-q * 4 // maximo)))
            celulas.append(CelulaCalor(d, q, nivel))
        return celulas

    def alerta_rotina(self, hoje: date) -> AlertaRotina | None:
        usuario = self._usuario_dao.obter()
        if usuario.streak_atual > 0 and usuario.get_streak_efetivo(hoje) == 0:
            return AlertaRotina("OFENSIVA_INTERROMPIDA",
                                "Sua ofensiva foi interrompida. Use o Rabit hoje para recomeçar.")
        ultima = self._registro_dao.ultima_conclusao()
        if ultima is not None:
            dias = (hoje - ultima.date()).days
            if dias >= DIAS_SEM_CONCLUIR_PARA_ALERTA:
                return AlertaRotina("SEM_CONCLUSOES", f"Você está há {dias} dias sem concluir tarefas.")
        return None

    @staticmethod
    def marco_streak(streak: int) -> int | None:
        atingidos = [m for m in MARCOS_STREAK if streak >= m]
        return max(atingidos) if atingidos else None

    def resumo_economia(self, filtro: FiltroDashboard, hoje: date) -> ResumoEconomia:
        p = filtro.periodo
        return ResumoEconomia(
            saldo=self.saldo_atual(),
            ganho_total=self._transacao_dao.somar_total(TipoTransacao.GANHO),
            gasto_total=self._transacao_dao.somar_total(TipoTransacao.GASTO),
            ganho_periodo=self.moedas_ganhas(p, hoje),
            gasto_periodo=self.moedas_gastas(p, hoje),
            itens=self._compra_dao.ranking_itens(10),
        )

    # ---- consolidação
    def consolidar(self, hoje: date, filtro: FiltroDashboard | None = None) -> DadosDashboard:
        t0 = _tempo.perf_counter()
        filtro = filtro or FiltroDashboard()
        p, cat = filtro.periodo, filtro.categoria
        dados = DadosDashboard(filtro=filtro)
        dados.streak = self.streak(hoje)
        dados.marco_streak = self.marco_streak(dados.streak)
        dados.alerta = self.alerta_rotina(hoje)
        dados.taxa_conclusao = self.taxa_conclusao(p, hoje, cat)
        dados.saldo = self.saldo_atual()
        dados.metas = self.progresso_metas(hoje)
        dados.serie_constancia = self.serie_constancia(p, hoje, cat)
        dados.desempenho_categorias = self.desempenho_categorias(p, hoje)
        dados.mapa_calor = self.mapa_de_calor(hoje, cat)
        for per in PERIODOS_RESUMO:
            dados.tarefas_completadas[per] = self.tarefas_completadas(per, hoje)
            dados.moedas_ganhas[per] = self.moedas_ganhas(per, hoje)
            dados.moedas_gastas[per] = self.moedas_gastas(per, hoje)
        dados.tarefas_fora_do_prazo_mes = self.tarefas_fora_do_prazo(hoje)
        dados.ranking_itens = self.ranking_itens()
        dados.tempo_ms = round((_tempo.perf_counter() - t0) * 1000, 1)
        return dados

    # ---- detalhamento sob demanda (clique nos indicadores)
    def detalhar(self, tipo: str, filtro: FiltroDashboard, hoje: date, referencia: str | None = None) -> Detalhe:
        metodo = {"streak": self._detalhe_streak, "taxa": self._detalhe_taxa, "saldo": self._detalhe_saldo,
                  "metas": self._detalhe_metas, "dia": self._detalhe_dia,
                  "categoria": self._detalhe_categoria}.get(tipo)
        if metodo is None:
            raise DadosInvalidosException("Indicador inválido.")
        return metodo(filtro, hoje, referencia)

    def _detalhe_streak(self, filtro, hoje, _ref) -> Detalhe:
        ini = hoje - timedelta(days=13)
        por_dia = self._registro_dao.contar_por_dia(datetime.combine(ini, time.min),
                                                    datetime.combine(hoje + timedelta(days=1), time.min), None)
        usuario = self._usuario_dao.obter()
        ativos = sum(1 for q in por_dia.values() if q > 0)
        det = Detalhe("streak", "Ofensiva (dias consecutivos de uso)")
        det.resumo = [("Ofensiva atual", f"{usuario.get_streak_efetivo(hoje)} dias"),
                      ("Último dia de uso", usuario.ultimo_dia_de_uso.strftime("%d/%m/%Y")
                       if usuario.ultimo_dia_de_uso else "—"),
                      ("Dias com tarefas concluídas (14 dias)", str(ativos))]
        for i in range(13, -1, -1):
            d = hoje - timedelta(days=i)
            q = por_dia.get(d, 0)
            det.linhas.append(LinhaDetalhe(_fmt_dia(d), "Sem atividade" if q == 0 else f"{q} tarefa(s) concluída(s)"))
        return det

    def _detalhe_taxa(self, filtro, hoje, _ref) -> Detalhe:
        p, cat = filtro.periodo, filtro.categoria
        ini, fim = p.inicio(hoje), p.fim(hoje)
        concl = self._registro_dao.contar_concluidas(ini, fim, cat)
        atraso = self._registro_dao.contar_fora_do_prazo(ini, fim, cat)
        vencidas = self._tarefa_dao.contar_vencidas_abertas(ini, fim, cat, self._relogio())
        comp = self.taxa_conclusao(p, hoje, cat)
        fmt = lambda v: "—" if v is None else f"{v:.0f}%"
        det = Detalhe("taxa", f"Taxa de conclusão · {p.rotulo}" + (f" · {cat.rotulo}" if cat else ""))
        det.resumo = [("Concluídas no prazo", str(concl - atraso)), ("Concluídas com atraso", str(atraso)),
                      ("Abertas e já vencidas", str(vencidas)), ("Taxa atual", fmt(comp.atual)),
                      (f"Taxa na {p.rotulo_anterior}", fmt(comp.anterior))]
        for r in self._registro_dao.listar(ini, fim, cat, 12):
            det.linhas.append(LinhaDetalhe(r.tarefa_nome, f"{r.categoria.rotulo} · {r.data_conclusao:%d/%m/%Y %H:%M}",
                                           "no prazo" if r.no_prazo else "com atraso"))
        det.vazio = "Nenhuma tarefa concluída neste período."
        return det

    def _detalhe_saldo(self, filtro, hoje, _ref) -> Detalhe:
        p = filtro.periodo
        det = Detalhe("saldo", "Saldo de moedas")
        det.resumo = [("Saldo atual", f"{self.saldo_atual()} moedas"),
                      (f"Ganhas · {p.rotulo}", f"+{self.moedas_ganhas(p, hoje)}"),
                      (f"Gastas · {p.rotulo}", f"−{self.moedas_gastas(p, hoje)}")]
        for t in self._transacao_dao.listar_recentes(10):
            ganho = t.tipo is TipoTransacao.GANHO
            det.linhas.append(LinhaDetalhe("Tarefa concluída" if t.origem.value == "TAREFA" else "Compra na loja",
                                           f"{t.data_hora:%d/%m/%Y %H:%M}", f"{'+' if ganho else '−'}{t.valor}"))
        det.vazio = "Ainda não há movimentações."
        return det

    def _detalhe_metas(self, filtro, hoje, _ref) -> Detalhe:
        metas = self.progresso_metas(hoje)
        det = Detalhe("metas", "Progresso das metas")
        det.resumo = [("Metas atingidas", f"{sum(1 for m in metas if m.concluida)} de {len(metas)}")]
        for m in metas:
            det.linhas.append(LinhaDetalhe(m.nome, m.periodo, f"{m.atual}/{m.alvo}" + (" ✓" if m.concluida else "")))
        det.vazio = "Nenhuma meta cadastrada."
        return det

    def _detalhe_dia(self, filtro, hoje, ref) -> Detalhe:
        try:
            dia = date.fromisoformat(ref or "")
        except ValueError:
            raise DadosInvalidosException("Data inválida.") from None
        ini, fim = datetime.combine(dia, time.min), datetime.combine(dia + timedelta(days=1), time.min)
        regs = self._registro_dao.listar(ini, fim, filtro.categoria, 50)
        det = Detalhe("dia", f"Atividade em {dia:%d/%m/%Y}")
        det.resumo = [("Tarefas concluídas", str(len(regs)))]
        for r in regs:
            det.linhas.append(LinhaDetalhe(r.tarefa_nome, f"{r.categoria.rotulo} · {r.data_conclusao:%H:%M}",
                                           "no prazo" if r.no_prazo else "com atraso"))
        det.vazio = "Sem atividade neste dia."
        return det

    def _detalhe_categoria(self, filtro, hoje, ref) -> Detalhe:
        try:
            cat = Categoria[(ref or "").upper()]
        except KeyError:
            raise DadosInvalidosException("Categoria inválida.") from None
        p = filtro.periodo
        regs = self._registro_dao.listar(p.inicio(hoje), p.fim(hoje), cat, 50)
        det = Detalhe("categoria", f"{cat.rotulo} · {p.rotulo}")
        det.resumo = [("Tarefas concluídas", str(len(regs))),
                      ("Concluídas no prazo", str(sum(1 for r in regs if r.no_prazo)))]
        for r in regs:
            det.linhas.append(LinhaDetalhe(r.tarefa_nome, f"{r.data_conclusao:%d/%m/%Y %H:%M}",
                                           "no prazo" if r.no_prazo else "com atraso"))
        det.vazio = "Nenhuma tarefa concluída nesta categoria."
        return det
