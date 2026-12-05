"""Dados de exemplo (RNG-3) e histórico de demonstração para Loja + Dashboard.

Uso:
    python seed.py             # banco com ~16 semanas de histórico + PIN de demonstração (12345)
    python seed.py --vazio     # só dados iniciais, SEM PIN: demonstra o primeiro acesso (U.08)
    python seed.py --quebra    # como o demo, mas sem conclusões nos últimos 3 dias (alerta de rotina)
"""
import random
import sys
from datetime import date, datetime, time, timedelta
from pathlib import Path

from dao.administrador_dao import AdministradorDAO
from dao.carteira_dao import CarteiraDAO
from dao.compra_dao import CompraDAO
from dao.meta_dao import MetaDAO
from dao.registro_conclusao_dao import RegistroConclusaoDAO
from dao.tarefa_dao import TarefaDAO
from dao.transacao_moeda_dao import TransacaoMoedaDAO
from dao.usuario_dao import UsuarioDAO
from database.connection import BD_PADRAO, conectar, inicializar_bd
from models.entidades import Administrador, Compra, Meta, RegistroConclusao, Tarefa, TransacaoMoeda
from models.enums import Categoria, MetricaMeta, OrigemMoeda, Periodo, TipoTransacao
from models.servico_hash import ServicoHash

PIN_DEMO, PERGUNTA_DEMO, RESPOSTA_DEMO = "12345", "Nome do seu primeiro pet?", "rex"

ITENS_EXEMPLO = [  # (emoji, nome, descricao, custo, data_criacao)
    ("☕", "Café especial", "Um café na cafeteria favorita", 10, "2026-01-01 09:00:00"),
    ("🍫", "Chocolate", "Uma barra de chocolate", 8, "2026-01-02 10:00:00"),
    ("🎮", "1h de videogame", "Uma hora livre de culpa", 15, "2026-01-03 11:00:00"),
    ("🎬", "Cinema", "Um ingresso de cinema", 50, "2026-01-04 12:00:00"),
    ("👕", "Camisa nova", "Aquela camisa que você queria", 120, "2026-01-05 13:00:00"),
]

CATALOGO = {
    Categoria.SAUDE: [("Beber 2L de água", 5), ("Caminhada de 30 min", 10), ("Treino na academia", 25), ("Alongamento", 8)],
    Categoria.ESTUDOS: [("Estudar 1h", 20), ("Ler 20 páginas", 15), ("Revisar anotações", 12)],
    Categoria.TRABALHO: [("Responder e-mails", 8), ("Planejar o dia", 10), ("Entregar relatório", 25)],
    Categoria.CASA: [("Lavar a louça", 5), ("Arrumar o quarto", 10), ("Cozinhar em casa", 12)],
    Categoria.BEM_ESTAR: [("Meditar 10 min", 8), ("Dormir antes das 23h", 15)],
    Categoria.GERAL: [("Organizar a mesa", 5)],
}
PESOS = {
    Categoria.SAUDE: 3,
    Categoria.ESTUDOS: 3,
    Categoria.TRABALHO: 2,
    Categoria.CASA: 2,
    Categoria.BEM_ESTAR: 2,
    Categoria.GERAL: 0.5,
}


def popular_base(caminho=BD_PADRAO, agora: datetime | None = None, com_pin: bool = True) -> None:
    """Dados iniciais (RNG-3): itens da loja, tarefas abertas e metas. Com PIN de demonstração."""
    agora = agora or datetime.now()
    inicializar_bd(caminho)
    with conectar(caminho) as con:
        for emoji, nome, descricao, custo, data_criacao in ITENS_EXEMPLO:
            con.execute(
                "INSERT OR IGNORE INTO item (emoji, nome, descricao, custo, data_criacao) VALUES (?,?,?,?,?)",
                (emoji, nome, descricao, custo, data_criacao),
            )
    tarefas = TarefaDAO(caminho)
    tarefas.inserir(
        Tarefa(
            "Beber 2L de água",
            agora,
            descricao="Hábito diário",
            recompensa=5,
            repeticao="DIARIA",
            prioridade="ALTA",
            categoria=Categoria.SAUDE,
            data_fim=datetime.combine(agora.date(), time(23, 59)),
        )
    )
    tarefas.inserir(
        Tarefa(
            "Estudar Engenharia de Software",
            agora,
            recompensa=20,
            prioridade="MEDIA",
            categoria=Categoria.ESTUDOS,
            data_fim=agora + timedelta(days=3),
        )
    )
    tarefas.inserir(
        Tarefa(
            "Caminhada de 30 min",
            agora,
            recompensa=10,
            categoria=Categoria.SAUDE,
            data_fim=agora + timedelta(days=1),
        )
    )
    metas = MetaDAO(caminho)
    metas.inserir(Meta("Concluir 15 tarefas na semana", MetricaMeta.TAREFAS_COMPLETADAS, 15, Periodo.SEMANA))
    metas.inserir(Meta("Ganhar 1000 moedas no mês", MetricaMeta.MOEDAS_GANHAS, 1000, Periodo.MES))
    metas.inserir(Meta("Ofensiva de 14 dias", MetricaMeta.STREAK, 14, Periodo.MES))
    if com_pin:
        hasher = ServicoHash()
        admin = Administrador()
        ps, rs = hasher.gerar_salt(), hasher.gerar_salt()
        admin.definir_credenciais(
            hasher.gerar_hash(PIN_DEMO, ps),
            ps,
            PERGUNTA_DEMO,
            hasher.gerar_hash(RESPOSTA_DEMO, rs),
            rs,
        )
        AdministradorDAO(caminho).salvar(admin)


def popular_historico_demo(
    caminho=BD_PADRAO,
    hoje: date | None = None,
    dias_sem_atividade: int = 0,
    semente: int = 42,
    agora: datetime | None = None,
) -> None:
    """~16 semanas de histórico: conclusões, ganhos, compras, um buraco de rotina e tarefas vencidas."""
    agora = agora or datetime.now()
    hoje = hoje or agora.date()
    rng = random.Random(semente)
    registros, transacoes = RegistroConclusaoDAO(caminho), TransacaoMoedaDAO(caminho)
    compras, tarefas, usuarios = CompraDAO(caminho), TarefaDAO(caminho), UsuarioDAO(caminho)

    with conectar(caminho) as con:
        itens = [(r["id"], r["custo"]) for r in con.execute("SELECT id, custo FROM item ORDER BY custo")]
    cats, pesos = list(PESOS), list(PESOS.values())
    saldo, ativos, quantidades = 0, set(), {}

    for dias_atras in range(111, -1, -1):
        dia = hoje - timedelta(days=dias_atras)
        buraco = 24 <= dias_atras <= 27
        if buraco or dias_atras < dias_sem_atividade or rng.random() > 0.84:
            continue
        ativos.add(dia)
        taxa_no_prazo = 0.78 if 7 <= dias_atras <= 13 else 0.90
        for _ in range(rng.choice([1, 2, 2, 3, 3, 4, 5])):
            cat = rng.choices(cats, pesos)[0]
            nome, recompensa = rng.choice(CATALOGO[cat])
            hora = rng.randint(7, 21)
            quando = datetime.combine(dia, time(hora, rng.randint(0, 59)))
            if quando > agora:
                quando = agora - timedelta(minutes=rng.randint(1, 30))
            registros.inserir(RegistroConclusao(nome, quando, rng.random() < taxa_no_prazo, cat))
            transacoes.inserir(TransacaoMoeda(TipoTransacao.GANHO, recompensa, quando, OrigemMoeda.TAREFA))
            saldo += recompensa
        if rng.random() < 0.45:
            item_id, custo = rng.choice(itens[:3] if rng.random() < 0.55 else itens)
            qtd = rng.choice([1, 1, 2])
            if saldo >= custo * qtd:
                quando = min(datetime.combine(dia, time(19, rng.randint(0, 59))), agora - timedelta(minutes=1))
                compras.inserir(Compra(item_id, qtd, custo * qtd, quando))
                transacoes.inserir(TransacaoMoeda(TipoTransacao.GASTO, custo * qtd, quando, OrigemMoeda.COMPRA))
                saldo -= custo * qtd
                quantidades[item_id] = quantidades.get(item_id, 0) + qtd

    with conectar(caminho) as con:
        for item_id, qtd in quantidades.items():
            con.execute("UPDATE item SET quantidade_comprada = ? WHERE id = ?", (qtd, item_id))
    carteiras = CarteiraDAO(caminho)
    carteira = carteiras.obter()
    carteira.saldo = saldo
    carteiras.atualizar(carteira)

    for offset in (1, 8, 9, 10, 12, 17, 40):
        cat = rng.choices(cats, pesos)[0]
        nome, recompensa = rng.choice(CATALOGO[cat])
        fim = datetime.combine(hoje - timedelta(days=offset), time(18, 0))
        if fim < agora:
            tarefas.inserir(Tarefa(nome, fim - timedelta(days=5), recompensa=recompensa, categoria=cat, data_fim=fim))

    cursor = hoje if hoje in ativos else hoje - timedelta(days=1)
    streak = 0
    while cursor in ativos:
        streak += 1
        cursor -= timedelta(days=1)
    u = usuarios.obter()
    u.streak_atual = streak
    u.ultimo_dia_de_uso = max(ativos) if ativos else None
    usuarios.atualizar(u)


def recriar_bd(caminho=BD_PADRAO, com_historico: bool = True, dias_sem_atividade: int = 0) -> None:
    Path(caminho).unlink(missing_ok=True)
    popular_base(caminho, com_pin=com_historico)
    if com_historico:
        popular_historico_demo(caminho, dias_sem_atividade=dias_sem_atividade)


if __name__ == "__main__":
    vazio, quebra = "--vazio" in sys.argv, "--quebra" in sys.argv
    recriar_bd(com_historico=not vazio, dias_sem_atividade=3 if quebra else 0)
    if vazio:
        print("Banco recriado: somente dados iniciais, SEM PIN (primeiro acesso).")
    else:
        print(
            f"Banco recriado com histórico de demonstração. PIN do Administrador: {PIN_DEMO}"
            + (" (cenário de rotina quebrada)" if quebra else "")
        )
