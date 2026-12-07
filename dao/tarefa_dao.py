from datetime import datetime

from dao.base_dao import BaseDAO
from database.connection import datetime_de_bd, get_connection, para_bd
from models.entidades import Tarefa
from models.enums import Categoria, CriterioOrganizacao, Prioridade, Repeticao


class TarefaDAO(BaseDAO):
    """DAO responsável pela persistência e consulta de tarefas no SQLite."""

    @staticmethod
    def _linha_para_tarefa(linha) -> Tarefa:
        """Converte uma linha retornada pelo SQLite em uma instância de `Tarefa`."""
        return Tarefa(
            nome=linha["nome"],
            data_criacao=datetime_de_bd(linha["data_criacao"]),
            id=linha["id"],
            descricao=linha["descricao"],
            data_fim=datetime_de_bd(linha["data_fim"]),
            recompensa=linha["recompensa"],
            repeticao=Repeticao(linha["repeticao"]),
            prioridade=Prioridade(linha["prioridade"]),
            categoria=Categoria[linha["categoria"]],
        )

    def buscar_por_id(self, id_tarefa: int) -> Tarefa | None:
        """Busca e retorna uma tarefa pelo seu identificador, ou `None` se não existir (U.03)."""
        with self._conexao() as con:
            linha = con.execute("SELECT * FROM tarefa WHERE id = ?", (id_tarefa,)).fetchone()
        return self._linha_para_tarefa(linha) if linha is not None else None

    def buscar_todas(self, ordenar_por: CriterioOrganizacao = CriterioOrganizacao.PRIORIDADE) -> list[Tarefa]:
        """Retorna todas as tarefas ordenadas por prioridade, prazo ou data de criação (U.01)."""
        if isinstance(ordenar_por, str):
            ordenar_por = CriterioOrganizacao(ordenar_por)
        if ordenar_por is CriterioOrganizacao.PRAZO:
            ordem_sql = "CASE WHEN data_fim IS NULL THEN 1 ELSE 0 END ASC, data_fim ASC, id ASC"
        elif ordenar_por is CriterioOrganizacao.DATA_CRIACAO:
            ordem_sql = "data_criacao ASC, id ASC"
        else:
            ordem_sql = (
                "CASE prioridade WHEN 'ALTA' THEN 1 WHEN 'MEDIA' THEN 2 ELSE 3 END ASC, "
                "CASE WHEN data_fim IS NULL THEN 1 ELSE 0 END ASC, data_fim ASC, id ASC"
            )
        with self._conexao() as con:
            linhas = con.execute(f"SELECT * FROM tarefa ORDER BY {ordem_sql}").fetchall()
        return [self._linha_para_tarefa(l) for l in linhas]

    def contar_vencidas_abertas(
        self,
        inicio,
        fim,
        categoria: Categoria | None = None,
        agora: datetime | None = None,
    ) -> int:
        """Conta tarefas ainda abertas cujo prazo está no intervalo informado e já venceu."""
        agora = agora or datetime.now()
        extra, args = (" AND categoria = ?", [categoria.name]) if categoria else ("", [])
        with self._conexao() as con:
            return con.execute(
                "SELECT COUNT(*) FROM tarefa WHERE data_fim IS NOT NULL AND data_fim >= ? "
                "AND data_fim < ? AND data_fim < ?" + extra,
                [para_bd(inicio), para_bd(fim), para_bd(agora), *args],
            ).fetchone()[0]

    def inserir(self, tarefa: Tarefa) -> Tarefa:
        """Persiste uma nova tarefa no banco de dados e preenche seu `id` gerado (U.02)."""
        repeticao_val = tarefa.repeticao.value if isinstance(tarefa.repeticao, Repeticao) else str(tarefa.repeticao)
        prioridade_val = tarefa.prioridade.value if isinstance(tarefa.prioridade, Prioridade) else str(tarefa.prioridade)
        with self._conexao() as con:
            cur = con.execute(
                "INSERT INTO tarefa (nome, descricao, data_fim, recompensa, repeticao, prioridade, categoria, "
                "data_criacao) VALUES (?,?,?,?,?,?,?,?)",
                (
                    tarefa.nome,
                    tarefa.descricao,
                    para_bd(tarefa.data_fim),
                    tarefa.recompensa,
                    repeticao_val,
                    prioridade_val,
                    tarefa.categoria.name,
                    para_bd(tarefa.data_criacao),
                ),
            )
            con.commit()
            tarefa.id = cur.lastrowid
            return tarefa

    def remover(self, tarefa_ou_id: Tarefa | int, conn=None) -> Tarefa | None:
        """Remove uma tarefa do banco de dados por instância ou ID; aceita `conn` para transação atômica (U.03)."""
        if isinstance(tarefa_ou_id, Tarefa):
            id_tarefa = tarefa_ou_id.id
            tarefa_removida = tarefa_ou_id
        else:
            id_tarefa = tarefa_ou_id
            tarefa_removida = self.buscar_por_id(id_tarefa)

        if id_tarefa is None or tarefa_removida is None:
            return None

        owns_connection = conn is None
        active_conn = get_connection(self._caminho_bd) if owns_connection else conn
        try:
            active_conn.execute("DELETE FROM tarefa WHERE id = ?", (id_tarefa,))
            if owns_connection:
                active_conn.commit()
            return tarefa_removida
        finally:
            if owns_connection:
                active_conn.close()
