from dao.base_dao import BaseDAO
from database.connection import datetime_de_bd, get_connection, para_bd
from models.entidades import TransacaoMoeda
from models.enums import OrigemMoeda, TipoTransacao


class TransacaoMoedaDAO(BaseDAO):
    def somar_valor(self, tipo: TipoTransacao, inicio, fim) -> int:
        with self._conexao() as con:
            return con.execute(
                "SELECT COALESCE(SUM(valor), 0) FROM transacao_moeda "
                "WHERE tipo = ? AND data_hora >= ? AND data_hora < ?",
                (tipo.value, para_bd(inicio), para_bd(fim)),
            ).fetchone()[0]

    def somar_total(self, tipo: TipoTransacao) -> int:
        with self._conexao() as con:
            return con.execute(
                "SELECT COALESCE(SUM(valor), 0) FROM transacao_moeda WHERE tipo = ?",
                (tipo.value,),
            ).fetchone()[0]

    def listar_recentes(self, limite: int) -> list[TransacaoMoeda]:
        with self._conexao() as con:
            linhas = con.execute(
                "SELECT * FROM transacao_moeda ORDER BY data_hora DESC, id DESC LIMIT ?",
                (limite,),
            ).fetchall()
        return [
            TransacaoMoeda(
                TipoTransacao(l["tipo"]),
                l["valor"],
                datetime_de_bd(l["data_hora"]),
                OrigemMoeda(l["origem"]),
                l["id"],
            )
            for l in linhas
        ]

    def inserir(self, t: TransacaoMoeda, conn=None) -> TransacaoMoeda:
        """Usado pela U.03 (GANHO), pela U.06 (GASTO) e pelo seed; aceita `conn` para transação atômica."""
        owns_connection = conn is None
        active_conn = get_connection(self._caminho_bd) if owns_connection else conn
        try:
            cur = active_conn.execute(
                "INSERT INTO transacao_moeda (tipo, valor, data_hora, origem) VALUES (?,?,?,?)",
                (t.tipo.value, t.valor, para_bd(t.data_hora), t.origem.value),
            )
            if owns_connection:
                active_conn.commit()
            t.id = cur.lastrowid
            return t
        finally:
            if owns_connection:
                active_conn.close()
