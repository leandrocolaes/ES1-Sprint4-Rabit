from flask import jsonify

from models.excecoes import (DadosInvalidosException, ErroPersistenciaException, PermissaoNegadaException,
                             PinIncorretoException, PinNaoDefinidoException, RegraNegocioException)
from views.serializacao import para_dict


def _status(erro: Exception) -> int:
    if isinstance(erro, (PinIncorretoException, PermissaoNegadaException)):
        return 403
    if isinstance(erro, (PinNaoDefinidoException, DadosInvalidosException)):
        return 400
    return 500 if isinstance(erro, ErroPersistenciaException) else 400


class PerfilView:
    """Indicador de perfil ativo, alternância com PIN, criação do PIN (U.08) e controles da economia."""

    def __init__(self, perfil_controller, pin_controller, economia_controller):
        self._perfil = perfil_controller
        self._pin = pin_controller
        self._economia = economia_controller

    def _executar(self, acao, sucesso=200):
        try:
            return jsonify(para_dict(acao())), sucesso
        except (RegraNegocioException, ErroPersistenciaException) as erro:
            return self.exibir_erro(str(erro), _status(erro))

    def exibir_perfil(self):
        return self._executar(self._perfil.consultar_perfil)

    def alternar_para_administrador(self, pin: str | None):
        return self._executar(lambda: self._perfil.ativar_administrador(pin or ""))

    def alternar_para_usuario(self):
        return self._executar(self._perfil.ativar_usuario)

    def confirmar_criacao(self, pin, pergunta, resposta):
        def criar():
            self._pin.criar_pin(pin or "", pergunta or "", resposta or "")
            return self._perfil.consultar_perfil()
        return self._executar(criar, 201)

    def definir_saldo(self, valor):
        return self._executar(lambda: {"saldo": self._economia.definir_saldo(valor)})

    def exibir_erro(self, mensagem: str, status: int = 400):
        return jsonify({"erro": mensagem}), status
