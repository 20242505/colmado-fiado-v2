# Responsable: Pedro Eusebio. Errores de negocio: main.py los convierte en {codigo, mensaje}, igual que fiado e inventario.


class ErrorNegocio(Exception):
    def __init__(self, mensaje: str, codigo: str = "DATOS_INVALIDOS", estado: int = 400):
        super().__init__(mensaje)
        self.mensaje = mensaje
        self.codigo = codigo
        self.estado = estado


class NoEncontradoError(ErrorNegocio):
    def __init__(self, mensaje: str):
        super().__init__(mensaje, "NO_ENCONTRADO", 404)
