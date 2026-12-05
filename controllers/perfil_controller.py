from controllers._persistencia import traduzir_erros_de_banco
from models.sessao_perfil import PerfilAtivo, SessaoPerfil


class PerfilController:
    def __init__(self, sessao: SessaoPerfil):
        self._sessao = sessao

    @traduzir_erros_de_banco("Não foi possível consultar o perfil agora.")
    def consultar_perfil(self) -> PerfilAtivo:
        return self._sessao.descrever()

    @traduzir_erros_de_banco("Não foi possível validar o PIN agora. Tente novamente.")
    def ativar_administrador(self, pin: str) -> PerfilAtivo:
        self._sessao.ativar_administrador(pin)
        return self._sessao.descrever()

    def ativar_usuario(self) -> PerfilAtivo:
        self._sessao.ativar_usuario()
        return self._sessao.descrever()
