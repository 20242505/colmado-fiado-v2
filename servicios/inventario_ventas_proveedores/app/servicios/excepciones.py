# Responsable: Miguelangel. Excepciones de negocio: main.py las convierte en {codigo, mensaje}
# con el mismo formato que el servicio de fiado.
class ErrorNegocio(Exception):
    def __init__(self, mensaje: str, codigo: str, estado: int):
        super().__init__(mensaje)
        self.mensaje = mensaje
        self.codigo = codigo
        self.estado = estado


class NoEncontradoError(ErrorNegocio):
    """El recurso solicitado no existe."""

    def __init__(self, mensaje: str):
        super().__init__(mensaje, "NO_ENCONTRADO", 404)


class ReglaNegocioError(ErrorNegocio):
    """La operación viola una regla de negocio (stock insuficiente, pago mayor que la deuda, etc.)."""

    def __init__(self, mensaje: str, codigo: str = "DATOS_INVALIDOS", estado: int = 400):
        super().__init__(mensaje, codigo, estado)
