"""Enums do domínio."""
from datetime import date, datetime, time, timedelta
from enum import Enum


class TipoTransacao(Enum):
    GANHO = "GANHO"
    GASTO = "GASTO"


class OrigemMoeda(Enum):
    TAREFA = "TAREFA"
    COMPRA = "COMPRA"


class Prioridade(Enum):
    ALTA = "ALTA"
    MEDIA = "MEDIA"
    BAIXA = "BAIXA"


class Repeticao(Enum):
    NENHUMA = "NENHUMA"
    DIARIA = "DIARIA"
    SEMANAL = "SEMANAL"
    MENSAL = "MENSAL"


class CriterioOrganizacao(Enum):
    PRIORIDADE = "PRIORIDADE"
    PRAZO = "PRAZO"
    DATA_CRIACAO = "DATA_CRIACAO"


CriterioOrdenacao = CriterioOrganizacao


class Categoria(Enum):
    SAUDE = "Saúde"
    ESTUDOS = "Estudos"
    TRABALHO = "Trabalho"
    CASA = "Casa"
    BEM_ESTAR = "Bem-estar"
    GERAL = "Geral"

    @property
    def rotulo(self) -> str:
        return self.value


class MetricaMeta(Enum):
    TAREFAS_COMPLETADAS = "TAREFAS_COMPLETADAS"
    MOEDAS_GANHAS = "MOEDAS_GANHAS"
    STREAK = "STREAK"


def primeiro_dia_do_mes(d: date, deslocamento_meses: int = 0) -> date:
    indice = d.year * 12 + (d.month - 1) + deslocamento_meses
    return date(indice // 12, indice % 12 + 1, 1)


def segunda_da_semana(d: date) -> date:
    return d - timedelta(days=d.weekday())


class Periodo(Enum):
    """Parametriza as consultas do Dashboard. Intervalos semiabertos: [inicio(hoje), fim(hoje)).

    DIA -> dia de hoje · SEMANA -> segunda a domingo · MES -> mês corrente ·
    TRIMESTRE -> mês corrente e os dois anteriores.
    """
    DIA = "DIA"
    SEMANA = "SEMANA"
    MES = "MES"
    TRIMESTRE = "TRIMESTRE"

    def inicio(self, hoje: date) -> datetime:
        if self is Periodo.DIA:
            dia = hoje
        elif self is Periodo.SEMANA:
            dia = segunda_da_semana(hoje)
        elif self is Periodo.MES:
            dia = primeiro_dia_do_mes(hoje)
        else:
            dia = primeiro_dia_do_mes(hoje, -2)
        return datetime.combine(dia, time.min)

    def fim(self, hoje: date) -> datetime:
        inicio = self.inicio(hoje)
        if self is Periodo.DIA:
            return inicio + timedelta(days=1)
        if self is Periodo.SEMANA:
            return inicio + timedelta(days=7)
        return datetime.combine(primeiro_dia_do_mes(hoje, 1), time.min)

    def intervalo_anterior(self, hoje: date) -> tuple[datetime, datetime]:
        """Período imediatamente anterior, de mesma natureza (semana anterior, mês anterior...)."""
        inicio = self.inicio(hoje)
        if self is Periodo.DIA:
            return inicio - timedelta(days=1), inicio
        if self is Periodo.SEMANA:
            return inicio - timedelta(days=7), inicio
        meses = 1 if self is Periodo.MES else 3
        return datetime.combine(primeiro_dia_do_mes(inicio.date(), -meses), time.min), inicio

    @property
    def rotulo(self) -> str:
        return {"DIA": "Hoje", "SEMANA": "Esta semana", "MES": "Este mês", "TRIMESTRE": "Últimos 3 meses"}[self.value]

    @property
    def rotulo_anterior(self) -> str:
        return {"DIA": "ontem", "SEMANA": "semana anterior", "MES": "mês anterior",
                "TRIMESTRE": "trimestre anterior"}[self.value]
