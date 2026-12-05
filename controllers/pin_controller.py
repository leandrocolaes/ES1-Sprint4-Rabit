"""U.08 – Criar PIN (primeira inicialização). Mesmo desenho do DCP/DSP da U.08."""
from controllers._persistencia import traduzir_erros_de_banco
from models.entidades import Administrador
from models.servico_hash import ServicoHash
from models.validador_credenciais import ValidadorCredenciais


class PinController:
    def __init__(self, administrador_dao, validador: ValidadorCredenciais | None = None,
                 servico_hash: ServicoHash | None = None):
        self._administrador_dao = administrador_dao
        self._validador = validador or ValidadorCredenciais()
        self._servico_hash = servico_hash or ServicoHash()

    @traduzir_erros_de_banco("Não foi possível verificar o PIN agora.")
    def verificar_primeira_inicializacao(self) -> bool:
        return not self._administrador_dao.existe()

    @traduzir_erros_de_banco("Não foi possível salvar o PIN. Tente novamente.")
    def criar_pin(self, pin: str, pergunta: str, resposta: str) -> None:
        self._validador.validar_pin(pin)
        self._validador.validar_pergunta(pergunta)
        self._validador.validar_resposta(resposta)
        pin_salt = self._servico_hash.gerar_salt()
        pin_hash = self._servico_hash.gerar_hash(pin, pin_salt)
        resposta_salt = self._servico_hash.gerar_salt()
        resposta_hash = self._servico_hash.gerar_hash(resposta, resposta_salt)
        admin = Administrador()
        admin.definir_credenciais(pin_hash, pin_salt, pergunta, resposta_hash, resposta_salt)
        self._administrador_dao.salvar(admin)
