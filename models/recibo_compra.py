from dataclasses import dataclass


@dataclass
class ReciboCompra:
    """Comprovante retornado após a conclusão de uma compra."""

    nome_item: str
    quantidade: int
    valor_pago: int
    saldo_restante: int
