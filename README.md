# Mi Colmado

Proyecto final de **Análisis y Diseño de Sistemas** — Tecnólogo en Desarrollo de Software, ITLA (República Dominicana).

Administrador de negocio para ventas de contado y a crédito, inventario, proveedores, abonos y cierre de caja.

## Problemas que resuelve

| # | Problema real del colmadero | Cómo lo resuelve el sistema |
|---|---|---|
| 1 | **El fiado vive en una libreta:** se pierden apuntes y nadie sabe cuánto hay en la calle. | Saldo, historial y límite de crédito por cliente, con aviso de atrasos y total fiado en la calle. |
| 2 | **Se agota lo que más se vende:** el colmadero se entera cuando el cliente lo pide. | Alerta de reposición (existencia ≤ mínima) y sugerencia de qué pedir. |
| 3 | **No saben cuánto ganan:** el dinero del negocio se mezcla con el de la casa. | Cierre diario con ventas, gastos (separando negocio y casa), fiado y ganancia. |
| 4 | **Dependen de estar siempre presentes.** | Un empleado atiende con permisos limitados (fía dentro del límite) y el dueño revisa el cierre sin estar. |
| 5 | **Pedidos y deudas con proveedores de memoria.** | Registro de compras, pagos y recordatorios por fecha de vencimiento. |

**Actores:** Dueño (principal), Empleado/cajero. **Interesados:** Cliente con fiado, Proveedor, Familia del dueño.

**Fuera de alcance por ahora:** facturación con NCF/DGII, pagos electrónicos, varias sucursales, apps móviles.

## Equipo

| Integrante | Aporte |
|---|---|
| Eddian Hernández | Diseño de datos, clientes y reglas de fiado |
| Miguel Ángel | Inventario, ventas de contado, proveedores y compras |
| Ian Lara | Pantallas de clientes y caja, diagramas |
| Pedro Eusebio | Pantallas de inventario, cierre y usuarios, gestión de sesiones y cierre diario |

## Arquitectura

FastAPI sirve la interfaz en HTML, CSS y JavaScript desde `public/` y concentra la API en `/api`. Supabase aloja PostgreSQL con el esquema privado `colmado`. Las mutaciones usan la identidad de la sesión y las operaciones que cambian deuda, stock o pagos se ejecutan en transacciones.

El propietario tiene el panel, las compras, el cierre y el control de accesos. Caja registra ventas de contado y a crédito, gestiona clientes y abonos, y consulta sus propias ventas. Inventario mantiene productos, categorías y existencias. Las ventas conservan el costo de la mercancía al momento de vender. Después del cierre, la jornada no admite ventas, abonos ni gastos nuevos.

## Arranque local

Requiere Python 3.12 y una base PostgreSQL 17 con la [migración](supabase/migrations) aplicada. Puedes usar un proyecto de Supabase o el [entorno local de Supabase](https://supabase.com/docs/guides/local-development).

1. Instala las dependencias con `python -m pip install -r requirements.txt`.
2. Copia `.env.example` a `.env` y asigna `COLMADO_DATABASE_URL` a la conexión de la aplicación. La [guía del equipo](docs/guia_equipo.md) explica cómo crear un usuario de base de datos con permisos limitados.
3. En una base nueva, crea el primer dueño con `python -m backend.crear_dueno <usuario> "<nombre>"`. La contraseña se pide en la terminal. Los demás usuarios se crean desde la aplicación.
4. Ejecuta `python -m uvicorn app:app --reload` y abre [la aplicación](http://127.0.0.1:8000). La [API interactiva](http://127.0.0.1:8000/api/docs) y la [comprobación de conexión](http://127.0.0.1:8000/api/salud) están en el mismo servidor.

## Publicación

`vercel.json` configura Vercel para ejecutar FastAPI y servir la interfaz. La guía incluye los pasos de Supabase y Vercel. El arranque local usa el mismo código y funciona sin Vercel.

## Pruebas

Instala `pytest` y `httpx2`, configura `COLMADO_TEST_DATABASE_URL` con una base desechable y vacía que tenga aplicada la migración, y ejecuta `python -m pytest -q`. La prueba crea sus propios usuarios y registros.

## Documentación

- [Modelo de datos](docs/modelo_datos.md)
- [Clientes y fiado](docs/api_fiado.md)
- [Inventario, ventas y proveedores](docs/casos_de_uso_inventario_ventas_proveedores.md)
- [Cierre diario y usuarios](docs/casos_de_uso_cierre_y_usuarios.md)
- [Guía para la defensa](docs/guia_defensa.md)
