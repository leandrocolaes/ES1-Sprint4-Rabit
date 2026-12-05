from dao.base_dao import BaseDAO
from models.entidades import Administrador


class AdministradorDAO(BaseDAO):
    def existe(self) -> bool:
        with self._conexao() as con:
            return con.execute("SELECT COUNT(*) FROM administrador").fetchone()[0] > 0

    def obter(self) -> Administrador | None:
        with self._conexao() as con:
            l = con.execute("SELECT * FROM administrador LIMIT 1").fetchone()
        if l is None:
            return None
        return Administrador(
            l["id"],
            l["pin_hash"],
            l["pin_salt"],
            l["pergunta_seguranca"],
            l["resposta_hash"],
            l["resposta_salt"],
        )

    def salvar(self, admin: Administrador) -> None:
        with self._conexao() as con:
            con.execute("DELETE FROM administrador")
            con.execute(
                "INSERT INTO administrador (id, pin_hash, pin_salt, pergunta_seguranca, resposta_hash, "
                "resposta_salt) VALUES (1,?,?,?,?,?)",
                (
                    admin.pin_hash,
                    admin.pin_salt,
                    admin.pergunta_seguranca,
                    admin.resposta_hash,
                    admin.resposta_salt,
                ),
            )
            con.commit()
