# Responsable: Miguelangel. Reposición inteligente: sugerir/avisar compra cuando el stock esté bajo.
from sqlalchemy.orm import Session
from backend.modelos import Producto

def productos_a_reponer(db: Session, negocio_id: int):
    prods = (db.query(Producto)
               .filter(Producto.activo, Producto.negocio_id == negocio_id,
                       Producto.existencia <= Producto.existencia_minima)
               .all())
    return [{
        "idProducto": p.id_producto,
        "nombre": p.nombre,
        "existencia": p.existencia,
        "existenciaMinima": p.existencia_minima,
        "agotado": p.existencia == 0,
        # sugerencia simple: llevar el stock al doble del mínimo
        "cantidadSugerida": max(p.existencia_minima * 2 - p.existencia, 1),
    } for p in prods]