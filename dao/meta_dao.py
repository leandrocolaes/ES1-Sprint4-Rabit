from dao.base_dao import BaseDAO
from models.entidades import Meta
from models.enums import MetricaMeta, Periodo


class MetaDAO(BaseDAO):
    def listar(self) -> list[Meta]:
        with self._conexao() as con:
            linhas = con.execute("SELECT * FROM meta ORDER BY id").fetchall()
        return [Meta(l["nome"], MetricaMeta(l["metrica"]), l["alvo"], Periodo(l["periodo"]), l["id"]) for l in linhas]

    def inserir(self, meta: Meta) -> Meta:
        with self._conexao() as con:
            cur = con.execute(
                "INSERT INTO meta (nome, metrica, alvo, periodo) VALUES (?,?,?,?)",
                (meta.nome, meta.metrica.value, meta.alvo, meta.periodo.value),
            )
            con.commit()
            meta.id = cur.lastrowid
            return meta
