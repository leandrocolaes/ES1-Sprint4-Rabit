"""Perfil ativo da aplicação (Usuário por padrão; Administrador após validar o PIN)."""
from dataclasses import dataclass

from models.entidades import Perfil
from models.excecoes import PinIncorretoException, PinNaoDefinidoException


@dataclass(frozen=True)
class PerfilAtivo:
    """DTO exibido no indicador de perfil da interface."""
    rotulo: str
    administrador: bool
    pin_definido: bool


class SessaoPerfil:
    def __init__(self, usuario_dao, administrador_dao):
        self._usuario_dao = usuario_dao
        self._administrador_dao = administrador_dao
        self._administrador_ativo = False

    def perfil_ativo(self) -> Perfil:
        if self._administrador_ativo:
            admin = self._administrador_dao.obter()
            if admin is not None:
                return admin
            self._administrador_ativo = False
        return self._usuario_dao.obter()

    def pin_definido(self) -> bool:
        return self._administrador_dao.existe()

    def ativar_administrador(self, pin: str) -> None:
        admin = self._administrador_dao.obter()
        if admin is None:
            raise PinNaoDefinidoException("Defina um PIN antes de ativar o perfil Administrador.")
        if not admin.validar_pin(pin):
            raise PinIncorretoException("PIN incorreto.")
        self._administrador_ativo = True

    def ativar_usuario(self) -> None:
        self._administrador_ativo = False

    def descrever(self) -> PerfilAtivo:
        perfil = self.perfil_ativo()
        return PerfilAtivo(perfil.rotulo, perfil.pode_gerir_loja(), self.pin_definido())
