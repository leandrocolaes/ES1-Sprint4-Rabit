import functools
import sqlite3

from models.excecoes import ErroPersistenciaException


def traduzir_erros_de_banco(mensagem: str):
    """Converte falhas do SQLite em ErroPersistenciaException (mensagem amigável, RNF-2)."""
    def decorador(funcao):
        @functools.wraps(funcao)
        def interno(*args, **kwargs):
            try:
                return funcao(*args, **kwargs)
            except sqlite3.Error as erro:
                raise ErroPersistenciaException(mensagem) from erro
        return interno
    return decorador
