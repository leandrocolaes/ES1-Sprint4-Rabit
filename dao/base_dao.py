from contextlib import closing

from database.connection import BD_PADRAO, get_connection


class BaseDAO:
    def __init__(self, caminho_bd=BD_PADRAO):
        self._caminho_bd = caminho_bd if caminho_bd is not None else BD_PADRAO

    def _conexao(self):
        return closing(get_connection(self._caminho_bd))
