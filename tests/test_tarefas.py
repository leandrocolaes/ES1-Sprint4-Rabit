"""Testes automatizados das regras de negócio e fluxo das histórias U.01, U.02 e U.03 (RNF-9)."""
import importlib.util
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch

from controllers.tarefa_controller import TarefaController
from dao.administrador_dao import AdministradorDAO
from dao.carteira_dao import CarteiraDAO
from dao.compra_dao import CompraDAO
from dao.meta_dao import MetaDAO
from dao.registro_conclusao_dao import RegistroConclusaoDAO
from dao.tarefa_dao import TarefaDAO
from dao.transacao_moeda_dao import TransacaoMoedaDAO
from dao.usuario_dao import UsuarioDAO
from database.connection import init_db
from models.dashboard import Dashboard
from models.entidades import Administrador, Tarefa
from models.enums import CriterioOrganizacao, OrigemMoeda, Periodo, Prioridade, Repeticao, TipoTransacao
from models.exceptions import (
    DadosInvalidosException,
    PermissaoNegadaException,
    TarefaNaoEncontradaException,
)
from models.sessao_perfil import SessaoPerfil

FLASK_DISPONIVEL = importlib.util.find_spec("flask") is not None


class TestTarefasRegrasNegocio(unittest.TestCase):
    """Testes unitários de Tarefa, TarefaDAO e TarefaController (U.01 e U.02)."""

    def setUp(self) -> None:
        """Cria um banco SQLite temporário e instancia o TarefaController com relógio fixo."""
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test_tarefas.db"
        init_db(self.db_path)

        self.agora = datetime(2026, 12, 5, 18, 0, 0)
        self.usuario_dao = UsuarioDAO(self.db_path)
        self.admin_dao = AdministradorDAO(self.db_path)
        self.carteira_dao = CarteiraDAO(self.db_path)
        self.registro_dao = RegistroConclusaoDAO(self.db_path)
        self.transacao_dao = TransacaoMoedaDAO(self.db_path)
        self.tarefa_dao = TarefaDAO(self.db_path)
        self.sessao = SessaoPerfil(self.usuario_dao, self.admin_dao)
        self.controller = TarefaController(
            db_path=self.db_path,
            tarefa_dao=self.tarefa_dao,
            sessao=self.sessao,
            relogio=lambda: self.agora,
            carteira_dao=self.carteira_dao,
            registro_dao=self.registro_dao,
            transacao_dao=self.transacao_dao,
        )

    def tearDown(self) -> None:
        """Remove o diretório temporário após cada teste."""
        self.temp_dir.cleanup()

    def test_01_criar_tarefa_completa_registra_timestamp_e_persiste(self) -> None:
        """U.02 RN-2/RN-6: cria tarefa com todos os campos e registra timestamp de criação."""
        prazo = self.agora + timedelta(days=2)
        criada = self.controller.criar_tarefa(
            nome="Estudar ES1",
            descricao="Revisar diagramas UML",
            data_fim=prazo,
            recompensa=30,
            repeticao=Repeticao.SEMANAL,
            prioridade=Prioridade.ALTA,
        )

        self.assertIsNotNone(criada.id)
        self.assertEqual(criada.nome, "Estudar ES1")
        self.assertEqual(criada.descricao, "Revisar diagramas UML")
        self.assertEqual(criada.data_fim, prazo)
        self.assertEqual(criada.recompensa, 30)
        self.assertEqual(criada.repeticao, Repeticao.SEMANAL)
        self.assertEqual(criada.prioridade, Prioridade.ALTA)
        self.assertEqual(criada.data_criacao, self.agora)

        salvas = self.controller.listar_tarefas()
        self.assertEqual(len(salvas), 1)
        self.assertEqual(salvas[0].id, criada.id)

    def test_02_criar_tarefa_aplica_valores_padrao(self) -> None:
        """U.02 RN-5 e UC.02: aplica prioridade BAIXA, recompensa 0 e repetição NENHUMA por padrão."""
        criada = self.controller.criar_tarefa(nome="Beber água")

        self.assertEqual(criada.prioridade, Prioridade.BAIXA)
        self.assertEqual(criada.recompensa, 0)
        self.assertEqual(criada.repeticao, Repeticao.NENHUMA)
        self.assertIsNone(criada.descricao)
        self.assertIsNone(criada.data_fim)
        self.assertEqual(criada.data_criacao, self.agora)

    def test_03_nome_vazio_ou_espacos_aborta_criacao(self) -> None:
        """U.02 RN-4: rejeita tarefa com nome vazio ou apenas espaços sem salvar no banco."""
        for nome_invalido in ("", "   ", "\t\n"):
            with self.assertRaises(DadosInvalidosException):
                self.controller.criar_tarefa(nome=nome_invalido)

        self.assertEqual(self.controller.listar_tarefas(), [])

    def test_04_data_fim_no_passado_aborta_criacao(self) -> None:
        """U.02 RN-3: rejeita tarefa cuja data/hora de fim seja anterior ao momento atual."""
        passado = self.agora - timedelta(minutes=1)
        with self.assertRaises(DadosInvalidosException):
            self.controller.criar_tarefa(nome="Prazo vencido", data_fim=passado)

        self.assertEqual(self.controller.listar_tarefas(), [])

        # Data igual ao momento atual deve ser aceita
        no_limite = self.controller.criar_tarefa(nome="Prazo exato", data_fim=self.agora)
        self.assertEqual(no_limite.data_fim, self.agora)

    def test_05_recompensa_invalida_aborta_criacao(self) -> None:
        """Valida que recompensa negativa ou booleana é rejeitada."""
        for invalida in (-1, -50, True):
            with self.assertRaises(DadosInvalidosException):
                self.controller.criar_tarefa(nome="Tarefa", recompensa=invalida)

        self.assertEqual(self.controller.listar_tarefas(), [])

    def test_06_administrador_nao_pode_criar_tarefa(self) -> None:
        """U.02 PC-1 e RNG-1: bloqueia criação de tarefa quando o perfil Administrador está ativo."""
        admin = Administrador()
        admin.definir_credenciais("12345", "Cor favorita?", "azul")
        self.admin_dao.salvar(admin)
        self.sessao.ativar_administrador("12345")

        with self.assertRaises(PermissaoNegadaException):
            self.controller.criar_tarefa(nome="Bloqueada para admin")

        self.assertEqual(self.controller.listar_tarefas(), [])

        # Administrador continua podendo visualizar a lista (Perfil.pode_visualizar() == True)
        self.assertTrue(self.sessao.perfil_ativo().pode_visualizar())

        # Voltar para Usuário desbloqueia criação
        self.sessao.ativar_usuario()
        criada = self.controller.criar_tarefa(nome="Permitida para usuário")
        self.assertEqual(criada.nome, "Permitida para usuário")

    def test_07_ordenacao_por_prioridade_prazo_e_data_criacao(self) -> None:
        """U.01 RN-2: ordena inicialmente por prioridade e permite reordenar por prazo e criação."""
        t_criacao_1 = self.agora
        t_criacao_2 = self.agora + timedelta(minutes=10)
        t_criacao_3 = self.agora + timedelta(minutes=20)
        t_criacao_4 = self.agora + timedelta(minutes=30)

        self.controller._relogio = lambda: t_criacao_1
        self.controller.criar_tarefa(
            nome="Baixa Sem Prazo",
            prioridade=Prioridade.BAIXA,
            data_fim=None,
        )

        self.controller._relogio = lambda: t_criacao_2
        self.controller.criar_tarefa(
            nome="Media Prazo Curto",
            prioridade=Prioridade.MEDIA,
            data_fim=self.agora + timedelta(hours=2),
        )

        self.controller._relogio = lambda: t_criacao_3
        self.controller.criar_tarefa(
            nome="Alta Prazo Longo",
            prioridade=Prioridade.ALTA,
            data_fim=self.agora + timedelta(days=5),
        )

        self.controller._relogio = lambda: t_criacao_4
        self.controller.criar_tarefa(
            nome="Baixa Prazo Medio",
            prioridade=Prioridade.BAIXA,
            data_fim=self.agora + timedelta(days=1),
        )

        # Padrão: PRIORIDADE (ALTA -> MEDIA -> BAIXA)
        por_prioridade = self.controller.listar_tarefas()
        self.assertEqual(
            [t.nome for t in por_prioridade],
            ["Alta Prazo Longo", "Media Prazo Curto", "Baixa Prazo Medio", "Baixa Sem Prazo"],
        )

        # Por PRAZO (mais próximo primeiro; sem prazo por último)
        por_prazo = self.controller.listar_tarefas(CriterioOrganizacao.PRAZO)
        self.assertEqual(
            [t.nome for t in por_prazo],
            ["Media Prazo Curto", "Baixa Prazo Medio", "Alta Prazo Longo", "Baixa Sem Prazo"],
        )

        # Por DATA_CRIACAO (ordem cronológica de cadastro)
        por_criacao = self.controller.listar_tarefas(CriterioOrganizacao.DATA_CRIACAO)
        self.assertEqual(
            [t.nome for t in por_criacao],
            ["Baixa Sem Prazo", "Media Prazo Curto", "Alta Prazo Longo", "Baixa Prazo Medio"],
        )

    def test_08_criterio_ordenacao_ou_enums_invalidos_lancam_excecao(self) -> None:
        """Rejeita valores inválidos para critério de ordenação, prioridade e repetição."""
        with self.assertRaises(DadosInvalidosException):
            self.controller.listar_tarefas("INVALIDO")

        with self.assertRaises(DadosInvalidosException):
            self.controller.criar_tarefa(nome="Teste", prioridade="URGENTE")

        with self.assertRaises(DadosInvalidosException):
            self.controller.criar_tarefa(nome="Teste", repeticao="ANUAL")

        tarefa = Tarefa(nome="Valida", data_criacao=self.agora, data_fim=self.agora - timedelta(seconds=1))
        with self.assertRaises(DadosInvalidosException):
            tarefa.validar(self.agora)

    def test_09_completar_tarefa_credita_moedas_remove_e_atualiza_dashboard(self) -> None:
        """U.03 RN-2/RN-3 e UC.04: credita recompensa, remove tarefa e registra histórico/transação."""
        saldo_inicial = self.carteira_dao.obter().get_saldo()
        criada = self.controller.criar_tarefa(
            nome="Finalizar relatório",
            data_fim=self.agora + timedelta(hours=4),
            recompensa=40,
            prioridade=Prioridade.ALTA,
        )

        self.controller.completar_tarefa(criada.id)

        self.assertEqual(self.carteira_dao.obter().get_saldo(), saldo_inicial + 40)
        self.assertEqual(self.controller.listar_tarefas(), [])
        self.assertIsNone(self.tarefa_dao.buscar_por_id(criada.id))

        registros = self.registro_dao.listar(self.agora - timedelta(days=1), self.agora + timedelta(days=1))
        self.assertEqual(len(registros), 1)
        self.assertEqual(registros[0].tarefa_nome, "Finalizar relatório")
        self.assertTrue(registros[0].no_prazo)

        transacoes = self.transacao_dao.listar_recentes(5)
        self.assertEqual(len(transacoes), 1)
        self.assertEqual(transacoes[0].tipo, TipoTransacao.GANHO)
        self.assertEqual(transacoes[0].origem, OrigemMoeda.TAREFA)
        self.assertEqual(transacoes[0].valor, 40)

        dash = Dashboard(
            self.registro_dao,
            self.transacao_dao,
            CompraDAO(self.db_path),
            self.usuario_dao,
            self.tarefa_dao,
            self.carteira_dao,
            MetaDAO(self.db_path),
            relogio=lambda: self.agora,
        )
        self.assertEqual(dash.tarefas_completadas(Periodo.DIA), 1)
        self.assertEqual(dash.moedas_ganhas(Periodo.DIA), 40)

    def test_10_completar_tarefa_recompensa_zero_e_fora_do_prazo(self) -> None:
        """U.03: aceita recompensa 0 sem erro e registra no_prazo=False quando concluída após o prazo."""
        saldo_inicial = self.carteira_dao.obter().get_saldo()
        criada = self.controller.criar_tarefa(
            nome="Tarefa atrasada",
            data_fim=self.agora + timedelta(hours=1),
            recompensa=0,
        )

        # Avança o relógio para depois do prazo
        self.controller._relogio = lambda: self.agora + timedelta(hours=3)
        self.controller.completar_tarefa(criada.id)

        self.assertEqual(self.carteira_dao.obter().get_saldo(), saldo_inicial)
        self.assertEqual(self.controller.listar_tarefas(), [])
        registros = self.registro_dao.listar(self.agora - timedelta(days=1), self.agora + timedelta(days=1))
        self.assertEqual(len(registros), 1)
        self.assertFalse(registros[0].no_prazo)
        self.assertEqual(self.transacao_dao.listar_recentes(5), [])

    def test_11_completar_tarefa_inexistente_ou_admin_ativo_falha(self) -> None:
        """U.03: bloqueia conclusão com Administrador ativo ou tarefa inexistente sem alterar o BD."""
        saldo_inicial = self.carteira_dao.obter().get_saldo()
        with self.assertRaises(TarefaNaoEncontradaException):
            self.controller.completar_tarefa(99999)

        criada = self.controller.criar_tarefa(nome="Tarefa protegida", recompensa=25)
        admin = Administrador()
        admin.definir_credenciais("12345", "Cor favorita?", "azul")
        self.admin_dao.salvar(admin)
        self.sessao.ativar_administrador("12345")

        with self.assertRaises(PermissaoNegadaException):
            self.controller.completar_tarefa(criada.id)

        self.assertEqual(self.carteira_dao.obter().get_saldo(), saldo_inicial)
        self.assertIsNotNone(self.tarefa_dao.buscar_por_id(criada.id))

    def test_12_completar_tarefa_rollback_em_falha_de_persistencia(self) -> None:
        """RNF-5: garante atomicidade revertendo saldo e remoção caso ocorra falha na transação."""
        saldo_inicial = self.carteira_dao.obter().get_saldo()
        criada = self.controller.criar_tarefa(nome="Tarefa atômica", recompensa=60)

        with patch.object(
            self.controller.registro_dao,
            "inserir",
            side_effect=RuntimeError("Falha simulada ao gravar histórico"),
        ):
            with self.assertRaises(RuntimeError):
                self.controller.completar_tarefa(criada.id)

        self.assertEqual(self.carteira_dao.obter().get_saldo(), saldo_inicial)
        self.assertIsNotNone(self.tarefa_dao.buscar_por_id(criada.id))
        self.assertEqual(self.transacao_dao.listar_recentes(5), [])


@unittest.skipUnless(FLASK_DISPONIVEL, "Flask não está instalado neste ambiente.")
class TestTarefasRotasFlask(unittest.TestCase):
    """Testes de integração HTTP/PRG para a aba Tarefas (U.01 e U.02)."""

    def setUp(self) -> None:
        """Inicializa a aplicação Flask em modo TESTING com banco isolado."""
        from app import create_app

        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test_tarefas_flask.db"
        self.agora = datetime(2026, 12, 5, 18, 0, 0)
        init_db(self.db_path)
        self.app = create_app(db_path=self.db_path, relogio=lambda: self.agora)
        self.app.config["TESTING"] = True
        self.client = self.app.test_client()

    def tearDown(self) -> None:
        """Remove o banco temporário após cada teste."""
        self.temp_dir.cleanup()

    def test_criar_listar_reordenar_e_preservar_dados_em_erro(self) -> None:
        """Valida criação via POST/PRG, ordenação na view e preservação de formulário em erro."""
        resp_get = self.client.get("/tarefas")
        self.assertEqual(resp_get.status_code, 200)
        self.assertIn("Minhas Tarefas", resp_get.get_data(as_text=True))

        # Criação válida
        resp_post = self.client.post(
            "/tarefas/criar",
            data={
                "nome": "Ler capítulo 4",
                "descricao": "Engenharia de Software",
                "data_fim": "2026-12-07T15:30",
                "recompensa": "25",
                "repeticao": "DIARIA",
                "prioridade": "ALTA",
            },
            follow_redirects=True,
        )
        html = resp_post.get_data(as_text=True)
        self.assertEqual(resp_post.status_code, 200)
        self.assertIn("Tarefa criada com sucesso!", html)
        self.assertIn("Ler capítulo 4", html)
        self.assertIn("07/12/2026 15:30", html)

        # Erro de prazo no passado preserva os campos informados (UC.02)
        resp_erro = self.client.post(
            "/tarefas/criar",
            data={
                "nome": "Tarefa Passada",
                "descricao": "Manter texto",
                "data_fim": "2026-12-01T10:00",
                "recompensa": "10",
                "repeticao": "SEMANAL",
                "prioridade": "MEDIA",
            },
            follow_redirects=True,
        )
        html_erro = resp_erro.get_data(as_text=True)
        self.assertIn("não pode ser anterior", html_erro)
        self.assertIn("Tarefa Passada", html_erro)
        self.assertIn("Manter texto", html_erro)

        # Reordenação via query string
        self.assertEqual(self.client.get("/tarefas?ordenar_por=PRAZO").status_code, 200)
        self.assertEqual(self.client.get("/tarefas?ordenar_por=DATA_CRIACAO").status_code, 200)

        # Conclusão da tarefa via POST/PRG (U.03)
        tarefa_id = TarefaDAO(self.db_path).buscar_todas()[0].id
        resp_concluir = self.client.post(
            f"/tarefas/{tarefa_id}/completar",
            data={"ordenar_por": "PRIORIDADE"},
            follow_redirects=True,
        )
        html_concluir = resp_concluir.get_data(as_text=True)
        self.assertEqual(resp_concluir.status_code, 200)
        self.assertIn("+25 moedas", html_concluir)
        self.assertIn("175", html_concluir)
        self.assertEqual(TarefaDAO(self.db_path).buscar_todas(), [])


if __name__ == "__main__":
    unittest.main()
