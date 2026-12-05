import sqlite3
import tempfile
import unittest
from datetime import date, datetime, timedelta
from pathlib import Path

from app import create_app
from dao.carteira_dao import CarteiraDAO
from dao.compra_dao import CompraDAO
from dao.meta_dao import MetaDAO
from dao.registro_conclusao_dao import RegistroConclusaoDAO
from dao.tarefa_dao import TarefaDAO
from dao.transacao_moeda_dao import TransacaoMoedaDAO
from dao.usuario_dao import UsuarioDAO
from database.connection import inicializar_bd, init_db
from models.carteira import Carteira
from models.dashboard import Dashboard
from models.entidades import Administrador, RegistroConclusao, Tarefa, TransacaoMoeda
from models.enums import Categoria, CriterioOrganizacao, OrigemMoeda, Periodo, Prioridade, Repeticao, TipoTransacao
from models.exceptions import DadosInvalidosException
from models.item import Item


class TestIntegracaoLojaDashboard(unittest.TestCase):
    """Testa a integração ponta a ponta entre Loja (U.05/U.06) e Dashboard/Perfis/PIN (U.07/U.08/A.03)."""

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "integracao_rabit.db"
        init_db(self.db_path)
        self.app = create_app(db_path=self.db_path)
        self.app.config["TESTING"] = True
        self.client = self.app.test_client()

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_compra_na_loja_atualiza_dashboard_gastos_ranking_e_saldo(self) -> None:
        # Compra 2x Café Especial (custo 30 => 60 moedas, saldo 150 -> 90)
        resp = self.client.post(
            "/loja/comprar",
            data={"id_item": "1", "quantidade": "2"},
            follow_redirects=False,
        )
        self.assertEqual(resp.status_code, 302)

        dash = self.client.get("/api/dashboard?periodo=SEMANA").get_json()
        self.assertEqual(dash["saldo"], 90)
        self.assertEqual(dash["moedas_gastas"]["DIA"], 60)
        self.assertEqual(dash["moedas_gastas"]["SEMANA"], 60)
        self.assertEqual(dash["moedas_gastas"]["MES"], 60)
        self.assertEqual(len(dash["ranking_itens"]), 1)
        self.assertEqual(dash["ranking_itens"][0]["nome_item"], "Café Especial")
        self.assertEqual(dash["ranking_itens"][0]["quantidade_total"], 2)
        self.assertEqual(dash["ranking_itens"][0]["valor_total"], 60)

        # Detalhamento do saldo deve exibir a compra recente
        det = self.client.get("/api/detalhe?tipo=saldo&periodo=SEMANA").get_json()
        self.assertEqual(det["linhas"][0]["titulo"], "Compra na loja")
        self.assertIn("60", det["linhas"][0]["valor"])

    def test_admin_nao_pode_comprar_mas_pode_alterar_saldo_refletido_na_loja(self) -> None:
        # Criar PIN (U.08) e ativar Administrador
        r_pin = self.client.post(
            "/api/pin",
            json={"pin": "12345", "pergunta": "Cor favorita?", "resposta": "azul"},
        )
        self.assertEqual(r_pin.status_code, 201)

        r_admin = self.client.post("/api/perfil/administrador", json={"pin": "12345"})
        self.assertEqual(r_admin.status_code, 200)
        self.assertTrue(r_admin.get_json()["administrador"])

        # Perfil Administrador não pode comprar na Loja (Perfil.pode_comprar_item() == False)
        resp_bloqueio = self.client.post(
            "/loja/comprar",
            data={"id_item": "1", "quantidade": "1"},
            follow_redirects=True,
        )
        html_bloqueio = resp_bloqueio.get_data(as_text=True)
        self.assertIn("Apenas o perfil Usuário pode comprar itens", html_bloqueio)

        # Saldo não mudou
        self.assertEqual(self.client.get("/api/dashboard").get_json()["saldo"], 150)

        # Administrador redefine saldo (A.03) e a Loja passa a exibir o novo saldo
        r_saldo = self.client.post("/api/economia/saldo", json={"valor": 500})
        self.assertEqual(r_saldo.status_code, 200)
        self.assertEqual(r_saldo.get_json(), {"saldo": 500})

        html_loja = self.client.get("/loja").get_data(as_text=True)
        self.assertIn("500", html_loja)

        # Voltar para Usuário permite comprar normalmente com o novo saldo
        self.client.post("/api/perfil/usuario")
        resp_ok = self.client.post(
            "/loja/comprar",
            data={"id_item": "5", "quantidade": "1"},  # Noite da Pizza = 200
            follow_redirects=True,
        )
        self.assertIn("Compra realizada com sucesso!", resp_ok.get_data(as_text=True))
        self.assertEqual(self.client.get("/api/dashboard").get_json()["saldo"], 300)

    def test_dashboard_html_e_api_funcionam_com_bd_inicializar_bd(self) -> None:
        db_vazio = Path(self.temp_dir.name) / "vazio.db"
        inicializar_bd(db_vazio)
        app_vazio = create_app(db_path=db_vazio, registrar_uso=True)
        client = app_vazio.test_client()

        resp_dash = client.get("/dashboard")
        self.assertEqual(resp_dash.status_code, 200)
        html = resp_dash.get_data(as_text=True)
        self.assertIn('id="dados-iniciais"', html)
        self.assertIn("dashboard.js", html)

        # registrar_uso atualizou streak para 1
        usuario = UsuarioDAO(db_vazio).obter()
        self.assertEqual(usuario.streak_atual, 1)
        self.assertEqual(usuario.ultimo_dia_de_uso, date.today())

        # PIN nunca guardado em texto puro
        client.post("/api/pin", json={"pin": "13579", "pergunta": "Cor?", "resposta": "azul"})
        with sqlite3.connect(db_vazio) as con:
            linha = " ".join(str(c) for c in con.execute("SELECT * FROM administrador").fetchone())
        self.assertNotIn("13579", linha)
        self.assertNotIn("azul", linha)

    def test_aderencia_contratos_diagrama_r1(self) -> None:
        # Carteira.creditar
        c = Carteira(saldo=50)
        c.creditar(25)
        self.assertEqual(c.get_saldo(), 75)

        # Item.validar e atualizar_dados (emoji padrão "😀")
        item = Item(id=1, nome="Café", custo=10)
        self.assertEqual(item.emoji, "😀")
        item.validar()
        item.atualizar_dados("☕", "Café Expresso", "Forte", 15)
        self.assertEqual((item.emoji, item.nome, item.custo), ("☕", "Café Expresso", 15))
        with self.assertRaises(DadosInvalidosException):
            item.atualizar_dados("☕", "", "Inválido", 10)

        # Administrador: definir_credenciais (3 args R1), validar_resposta, redefinir_pin, get_pergunta_seguranca
        admin = Administrador()
        admin.definir_credenciais("12345", "Nome do pet?", "rex")
        self.assertEqual(admin.get_pergunta_seguranca(), "Nome do pet?")
        self.assertTrue(admin.validar_pin("12345"))
        self.assertTrue(admin.validar_resposta("rex"))
        self.assertFalse(admin.validar_resposta("outro"))
        admin.redefinir_pin("54321")
        self.assertFalse(admin.validar_pin("12345"))
        self.assertTrue(admin.validar_pin("54321"))

        # Tarefa + TarefaDAO.buscar_todas(CriterioOrganizacao)
        agora = datetime.now()
        t1 = Tarefa("Baixa", agora, prioridade=Prioridade.BAIXA, repeticao=Repeticao.DIARIA, data_fim=agora + timedelta(hours=2))
        t2 = Tarefa("Alta", agora, prioridade=Prioridade.ALTA, repeticao=Repeticao.NENHUMA, data_fim=agora - timedelta(hours=1))
        t1.validar(agora)
        self.assertFalse(t1.esta_vencida(agora))
        self.assertTrue(t1.concluida_no_prazo(agora))
        self.assertTrue(t2.esta_vencida(agora))
        self.assertFalse(t2.concluida_no_prazo(agora))
        tdao = TarefaDAO(self.db_path)
        tdao.inserir(t1)
        tdao.inserir(t2)
        por_prioridade = tdao.buscar_todas(CriterioOrganizacao.PRIORIDADE)
        self.assertEqual([t.nome for t in por_prioridade], ["Alta", "Baixa"])

        # Dashboard métodos chamados sem `hoje` (conforme R1.drawio)
        dash = Dashboard(
            RegistroConclusaoDAO(self.db_path),
            TransacaoMoedaDAO(self.db_path),
            CompraDAO(self.db_path),
            UsuarioDAO(self.db_path),
            tdao,
            CarteiraDAO(self.db_path),
            MetaDAO(self.db_path),
        )
        self.assertEqual(dash.tarefas_completadas(Periodo.SEMANA), 0)
        self.assertGreaterEqual(dash.tarefas_fora_do_prazo(), 1)
        self.assertEqual(dash.streak(), 0)
        self.assertEqual(dash.moedas_ganhas(Periodo.MES), 0)
        self.assertEqual(dash.moedas_gastas(Periodo.MES), 0)
        self.assertEqual(dash.ranking_itens(), [])


if __name__ == "__main__":
    unittest.main()
