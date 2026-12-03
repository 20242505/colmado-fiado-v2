# Responsable: Miguelangel. Excepciones de negocio para traducir a codigos HTTP en las rutas.
class NoEncontradoError(Exception):
    """El recurso solicitado no existe."""


class ReglaNegocioError(Exception):
    """La operacion viola una regla de negocio (stock insuficiente, limites, etc.)."""
