from datetime import datetime

from dao.base_dao import BaseDAO
from database.connection import datetime_de_bd, para_bd
from models.entidades import Tarefa
from models.enums import Categoria, CriterioOrganizacao, Prioridade, Repeticao


class TarefaDAO(BaseDAO):
    """DAO responsável pela persistência e consulta de tarefas no SQLite."""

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
        return [
            Tarefa(
                nome=l["nome"],
                data_criacao=datetime_de_bd(l["data_criacao"]),
                id=l["id"],
                descricao=l["descricao"],
                data_fim=datetime_de_bd(l["data_fim"]),
                recompensa=l["recompensa"],
                repeticao=Repeticao(l["repeticao"]),
                prioridade=Prioridade(l["prioridade"]),
                categoria=Categoria[l["categoria"]],
            )
            for l in linhas
        ]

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
