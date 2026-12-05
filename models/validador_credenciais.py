"""Regras da U.08 (RN-2 a RN-7): PIN de 5 dígitos, pergunta até 50, resposta de 1 palavra até 10."""
from models.excecoes import DadosInvalidosException


class ValidadorCredenciais:
    TAMANHO_PIN = 5
    MAX_PERGUNTA = 50
    MAX_RESPOSTA = 10

    def validar_pin(self, pin: str | None) -> None:
        if pin is None or pin == "":
            raise DadosInvalidosException("Informe um PIN.")
        if len(pin) != self.TAMANHO_PIN or not (pin.isascii() and pin.isdigit()):
            raise DadosInvalidosException(f"O PIN deve ter exatamente {self.TAMANHO_PIN} dígitos.")

    def validar_pergunta(self, pergunta: str | None) -> None:
        if pergunta is None or pergunta.strip() == "":
            raise DadosInvalidosException("Informe a pergunta de segurança.")
        if len(pergunta) > self.MAX_PERGUNTA:
            raise DadosInvalidosException(f"A pergunta deve ter no máximo {self.MAX_PERGUNTA} caracteres.")

    def validar_resposta(self, resposta: str | None) -> None:
        if resposta is None or resposta == "":
            raise DadosInvalidosException("Informe a resposta da pergunta de segurança.")
        if any(c.isspace() for c in resposta):
            raise DadosInvalidosException("A resposta deve ser uma única palavra, sem espaços.")
        if len(resposta) > self.MAX_RESPOSTA:
            raise DadosInvalidosException(f"A resposta deve ter no máximo {self.MAX_RESPOSTA} caracteres.")
