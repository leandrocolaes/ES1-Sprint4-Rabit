from datetime import date, datetime

from dao.base_dao import BaseDAO
from database.connection import date_de_bd, datetime_de_bd, get_connection, para_bd
from models.entidades import RegistroConclusao
from models.enums import Categoria


def _filtro_categoria(categoria: Categoria | None):
    return (" AND categoria = ?", [categoria.name]) if categoria else ("", [])


class RegistroConclusaoDAO(BaseDAO):
    def contar_concluidas(self, inicio, fim, categoria: Categoria | None = None) -> int:
        extra, args = _filtro_categoria(categoria)
        with self._conexao() as con:
            return con.execute(
                "SELECT COUNT(*) FROM registro_conclusao WHERE data_conclusao >= ? AND data_conclusao < ?" + extra,
                [para_bd(inicio), para_bd(fim), *args],
            ).fetchone()[0]

    def contar_fora_do_prazo(self, inicio, fim, categoria: Categoria | None = None) -> int:
        """Concluídas COM ATRASO (no_prazo = 0) dentro do intervalo."""
        extra, args = _filtro_categoria(categoria)
        with self._conexao() as con:
            return con.execute(
                "SELECT COUNT(*) FROM registro_conclusao WHERE no_prazo = 0 "
                "AND data_conclusao >= ? AND data_conclusao < ?" + extra,
                [para_bd(inicio), para_bd(fim), *args],
            ).fetchone()[0]

    def contar_por_dia(self, inicio, fim, categoria: Categoria | None = None) -> dict[date, int]:
        extra, args = _filtro_categoria(categoria)
        with self._conexao() as con:
            linhas = con.execute(
                "SELECT substr(data_conclusao, 1, 10) AS dia, COUNT(*) AS n FROM registro_conclusao "
                "WHERE data_conclusao >= ? AND data_conclusao < ?" + extra + " GROUP BY dia",
                [para_bd(inicio), para_bd(fim), *args],
            ).fetchall()
        return {date_de_bd(l["dia"]): l["n"] for l in linhas}

    def desempenho_por_categoria(self, inicio, fim) -> list[tuple[Categoria, int, int]]:
        """(categoria, concluídas, concluídas no prazo) de cada categoria com atividade."""
        with self._conexao() as con:
            linhas = con.execute(
                "SELECT categoria, COUNT(*) AS total, SUM(no_prazo) AS no_prazo FROM registro_conclusao "
                "WHERE data_conclusao >= ? AND data_conclusao < ? GROUP BY categoria",
                (para_bd(inicio), para_bd(fim)),
            ).fetchall()
        return [(Categoria[l["categoria"]], l["total"], l["no_prazo"] or 0) for l in linhas]

    def listar(self, inicio, fim, categoria: Categoria | None = None, limite: int = 50) -> list[RegistroConclusao]:
        extra, args = _filtro_categoria(categoria)
        with self._conexao() as con:
            linhas = con.execute(
                "SELECT * FROM registro_conclusao WHERE data_conclusao >= ? AND data_conclusao < ?"
                + extra
                + " ORDER BY data_conclusao DESC LIMIT ?",
                [para_bd(inicio), para_bd(fim), *args, limite],
            ).fetchall()
        return [
            RegistroConclusao(
                l["tarefa_nome"],
                datetime_de_bd(l["data_conclusao"]),
                bool(l["no_prazo"]),
                Categoria[l["categoria"]],
                l["id"],
            )
            for l in linhas
        ]

    def ultima_conclusao(self) -> datetime | None:
        with self._conexao() as con:
            l = con.execute("SELECT MAX(data_conclusao) AS ultima FROM registro_conclusao").fetchone()
        return datetime_de_bd(l["ultima"])

    def inserir(self, registro: RegistroConclusao, conn=None) -> RegistroConclusao:
        """Registra a conclusão de uma tarefa no histórico (U.03); aceita `conn` para transação atômica."""
        owns_connection = conn is None
        active_conn = get_connection(self._caminho_bd) if owns_connection else conn
        try:
            cur = active_conn.execute(
                "INSERT INTO registro_conclusao (tarefa_nome, categoria, data_conclusao, no_prazo) VALUES (?,?,?,?)",
                (
                    registro.tarefa_nome,
                    registro.categoria.name,
                    para_bd(registro.data_conclusao),
                    int(registro.no_prazo),
                ),
            )
            if owns_connection:
                active_conn.commit()
            registro.id = cur.lastrowid
            return registro
        finally:
            if owns_connection:
                active_conn.close()
