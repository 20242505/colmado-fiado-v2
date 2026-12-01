Responsable: Miguel Ángel (back end). Servicio REST de inventario, ventas de contado y proveedores, en Python o Java (a elegir), puerto 5002.

Dependencias: `requirements.txt` (Python) y `pom.xml` (Java). Al elegir el lenguaje, borrar el archivo y la carpeta de la opción que no se use (`app/` para Python, `src/` para Java).

## Guía por bloque (cada archivo de abajo solo tiene un comentario; ahí va la lógica)

**Entrada del servicio**
- Python: `app/main.py` — crea la app FastAPI, registra CORS (solo `http://localhost:5500` y `http://127.0.0.1:5500`, igual que `Fiado.Api/Program.cs`), incluye las rutas de `app/rutas/` y corre en el puerto **5002**.
- Java: `InventarioApplication.java` — clase `@SpringBootApplication` con el `main`. El puerto y el CORS van en `src/main/resources/application.properties`.

**Conexión a la base (`app/datos/` o `datos/Conexion.java`)**
- Leer la cadena de `DATABASE_URL` (variable de entorno o archivo `.env` en la raíz del repo), igual que hace `Fiado.Api/Datos/ConexionBaseDatos.cs`. No hardcodear la contraseña.
- Python: usar SQLAlchemy con `pyodbc` (ya está en `requirements.txt`).
- Java: usar Spring Data JPA con el driver `mssql-jdbc` (ya está en `pom.xml`).

**Modelos/entidades (`app/modelos/` o `modelos/Entidades.java`)**
Mapear las tablas que ya existen en [`db/schema.sql`](../../db/schema.sql) — no crear tablas nuevas sin avisar en el grupo, ese archivo lo mantiene Eddian:
- `categorias`, `productos` (incluye el stock actual y el mínimo para reposición).
- `ventas`, `detalle_venta` (solo las ventas **de contado**; las de fiado las registra `Fiado.Api`, no duplicar esa lógica).
- `proveedores`, `compras`, `detalle_compra`, `pagos_proveedor`.

**Rutas/controladores (`app/rutas/` o `controladores/`)**
- `productos.py` / `ProductosController.java`: CRUD de categorías y productos, consultar y ajustar stock.
- `ventas.py` / `VentasController.java`: registrar una venta de contado con su detalle (descuenta stock).
- `proveedores.py` / `ProveedoresController.java`: CRUD de proveedores, registrar compras (aumenta stock) y pagos a proveedor.

**Servicios/lógica de negocio (`app/servicios/` o `servicios/`)**
- `servicio_reposicion.py` / `ServicioReposicion.java`: la parte "inteligente" del proyecto — comparar stock actual contra el mínimo de cada producto y devolver/avisar qué productos hay que reponer (puede ser una lista simple por ahora; no hace falta IA real).
- El resto de servicios (productos, ventas, proveedores) van junto a este archivo, uno por tema, siguiendo el mismo patrón que `servicios/fiado/Fiado.Api/Servicios/`.

**Pruebas**
Agregar un proyecto de pruebas (pytest para Python, JUnit para Java) cuando tenga al menos un endpoint funcionando — no es obligatorio desde el día uno, pero sí antes de la entrega final.

Si se traba con la conexión a la base compartida o con Live Share, avisar en el grupo o a Eddian.
