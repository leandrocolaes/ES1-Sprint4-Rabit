import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app import create_app
from controllers.loja_controller import LojaController
from dao.item_dao import ItemDAO
from dao.usuario_dao import UsuarioDAO
from database.connection import init_db
from models.exceptions import (
    ItemNaoEncontradoException,
    QuantidadeInvalidaException,
    SaldoInsuficienteException,
)
from models.item import Item
from models.recibo_compra import ReciboCompra


class TestLojaMVP(unittest.TestCase):
    """Testes unitários e de integração para o Módulo Loja do Rabit."""

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test_rabit.db"
        init_db(self.db_path)
        self.controller = LojaController(db_path=self.db_path)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_01_listagem_inicial_seed_ordenada_por_data_criacao(self) -> None:
        itens = self.controller.listar_itens()
        self.assertEqual(len(itens), 5)
        self.assertTrue(all(isinstance(item, Item) for item in itens))

        datas = [item.data_criacao for item in itens]
        self.assertEqual(datas, sorted(datas))
        self.assertEqual(self.controller.obter_saldo_atual(), 150)

    def test_02_compra_uma_unidade_atualiza_saldo_e_quantidade(self) -> None:
        itens = self.controller.listar_itens()
        primeiro_item = itens[0]  # custo = 30
        saldo_inicial = self.controller.obter_saldo_atual()

        recibo = self.controller.comprar_item(primeiro_item.id, 1)

        self.assertIsInstance(recibo, ReciboCompra)
        self.assertEqual(recibo.nome_item, primeiro_item.nome)
        self.assertEqual(recibo.quantidade, 1)
        self.assertEqual(recibo.valor_pago, primeiro_item.custo)
        self.assertEqual(recibo.saldo_restante, saldo_inicial - primeiro_item.custo)

        self.assertEqual(self.controller.obter_saldo_atual(), saldo_inicial - primeiro_item.custo)
        item_atualizado = ItemDAO(self.db_path).buscar_por_id(primeiro_item.id)
        self.assertIsNotNone(item_atualizado)
        self.assertEqual(item_atualizado.quantidade_comprada, 1)

    def test_03_compra_multipla_com_saldo_exato(self) -> None:
        itens = self.controller.listar_itens()
        item_cafe = itens[0]  # custo = 30; 5 * 30 == 150 == saldo inicial

        recibo = self.controller.comprar_item(item_cafe.id, 5)

        self.assertEqual(recibo.quantidade, 5)
        self.assertEqual(recibo.valor_pago, 150)
        self.assertEqual(recibo.saldo_restante, 0)
        self.assertEqual(self.controller.obter_saldo_atual(), 0)

        item_atualizado = ItemDAO(self.db_path).buscar_por_id(item_cafe.id)
        self.assertEqual(item_atualizado.quantidade_comprada, 5)

    def test_04_compra_saldo_insuficiente_nao_altera_bd(self) -> None:
        itens = self.controller.listar_itens()
        item_caro = itens[4]  # custo = 200 > saldo 150

        with self.assertRaises(SaldoInsuficienteException):
            self.controller.comprar_item(item_caro.id, 1)

        self.assertEqual(self.controller.obter_saldo_atual(), 150)
        item_pos = ItemDAO(self.db_path).buscar_por_id(item_caro.id)
        self.assertEqual(item_pos.quantidade_comprada, 0)

    def test_05_quantidade_zero_ou_negativa_nao_altera_bd(self) -> None:
        itens = self.controller.listar_itens()
        item_alvo = itens[0]

        for qtd_invalida in (0, -1, -5, True):
            with self.assertRaises(QuantidadeInvalidaException):
                self.controller.comprar_item(item_alvo.id, qtd_invalida)

        self.assertEqual(self.controller.obter_saldo_atual(), 150)
        item_pos = ItemDAO(self.db_path).buscar_por_id(item_alvo.id)
        self.assertEqual(item_pos.quantidade_comprada, 0)

    def test_06_item_inexistente_lanca_excecao(self) -> None:
        with self.assertRaises(ItemNaoEncontradoException):
            self.controller.comprar_item(99999, 1)

        self.assertEqual(self.controller.obter_saldo_atual(), 150)

    def test_07_atomicidade_rollback_em_falha_de_persistencia(self) -> None:
        itens = self.controller.listar_itens()
        item_alvo = itens[0]

        with patch.object(
            self.controller.item_dao,
            "atualizar",
            side_effect=RuntimeError("Falha simulada ao gravar item"),
        ):
            with self.assertRaises(RuntimeError):
                self.controller.comprar_item(item_alvo.id, 2)

        # O débito do usuário deve ter sido revertido pelo rollback da mesma transação.
        usuario = UsuarioDAO(self.db_path).obter_usuario_atual()
        self.assertEqual(usuario.get_carteira().get_saldo(), 150)
        item_pos = ItemDAO(self.db_path).buscar_por_id(item_alvo.id)
        self.assertEqual(item_pos.quantidade_comprada, 0)

    def test_08_rotas_flask_e_padrao_prg(self) -> None:
        app = create_app(db_path=self.db_path)
        app.config["TESTING"] = True
        client = app.test_client()

        resp_root = client.get("/")
        self.assertEqual(resp_root.status_code, 302)
        self.assertIn("/loja", resp_root.headers["Location"])

        resp_loja = client.get("/loja")
        self.assertEqual(resp_loja.status_code, 200)
        html_loja = resp_loja.get_data(as_text=True)
        self.assertIn("Café Especial", html_loja)
        self.assertIn("150", html_loja)

        # Compra bem-sucedida usando Post-Redirect-Get
        itens = self.controller.listar_itens()
        resp_post = client.post(
            "/loja/comprar",
            data={"id_item": str(itens[0].id), "quantidade": "2"},
            follow_redirects=False,
        )
        self.assertEqual(resp_post.status_code, 302)

        resp_after = client.get("/loja")
        html_after = resp_after.get_data(as_text=True)
        self.assertIn("Compra realizada com sucesso!", html_after)
        self.assertIn("2x Café Especial", html_after)
        self.assertIn("60 moedas", html_after)
        self.assertIn("90 moedas", html_after)

        # Erro amigável com saldo insuficiente
        resp_erro = client.post(
            "/loja/comprar",
            data={"id_item": str(itens[4].id), "quantidade": "1"},
            follow_redirects=True,
        )
        self.assertEqual(resp_erro.status_code, 200)
        self.assertIn("Moedas insuficientes", resp_erro.get_data(as_text=True))

        # Placeholders
        self.assertEqual(client.get("/tarefas").status_code, 200)
        self.assertEqual(client.get("/dashboard").status_code, 200)


if __name__ == "__main__":
    unittest.main()
