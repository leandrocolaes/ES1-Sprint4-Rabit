"""Alias de compatibilidade para importações do módulo U.07 (Dashboard/Perfis)."""
from models.exceptions import (
    DadosInvalidosException,
    ErroPersistenciaException,
    ItemNaoEncontradoException,
    PermissaoNegadaException,
    PinIncorretoException,
    PinNaoDefinidoException,
    QuantidadeInvalidaException,
    RegraNegocioException,
    SaldoInsuficienteException,
    TarefaNaoEncontradaException,
)

__all__ = [
    "DadosInvalidosException",
    "ErroPersistenciaException",
    "ItemNaoEncontradoException",
    "PermissaoNegadaException",
    "PinIncorretoException",
    "PinNaoDefinidoException",
    "QuantidadeInvalidaException",
    "RegraNegocioException",
    "SaldoInsuficienteException",
    "TarefaNaoEncontradaException",
]
