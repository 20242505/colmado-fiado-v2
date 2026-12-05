from decimal import Decimal, ROUND_HALF_UP

CENTAVO = Decimal("0.01")
MICROUNIDAD = Decimal("0.000001")


def dinero(valor: Decimal) -> Decimal:
    return valor.quantize(CENTAVO, rounding=ROUND_HALF_UP)


def cantidad(valor: Decimal) -> Decimal:
    return valor.quantize(MICROUNIDAD, rounding=ROUND_HALF_UP)


def costo(valor: Decimal) -> Decimal:
    return cantidad(valor)
