# Mi Colmado

**Punto de venta y gestión de negocios para colmados y pequeños comercios de República Dominicana.**

Mi Colmado reúne ventas, inventario, cuentas por cobrar, compras y caja. El propietario puede consultar qué vendió, qué debe reponer, cuánto le deben sus clientes y qué pagos tiene pendientes con sus proveedores.

[Probar Mi Colmado V3](https://colmado-fiado-v2-git-feature-erp-financiero-v3-20242505.vercel.app/) · [Abrir el sitio principal](https://colmado-fiado-v2.vercel.app/) · [Ver el código de la V3](https://github.com/20242505/colmado-fiado-v2/tree/feature/erp-financiero-v3)

## Funciones

| Área | Qué puedes hacer |
| --- | --- |
| **Punto de venta** | Registrar ventas de contado o a crédito, buscar por nombre o código y consultar el historial. La V3 agrega escaneo y venta por peso, con tara y opción de digitar el peso. |
| **Clientes y cuentas por cobrar** | Consultar saldos y estados de cuenta, registrar abonos, controlar el límite de crédito y dar seguimiento a cuentas atrasadas. |
| **Inventario** | Organizar productos, categorías, precios y alertas de reposición. La V3 agrega cantidades fraccionarias, kardex, etiquetas e importación CSV/XLSX. |
| **Compras y proveedores** | Registrar compras y vencimientos, actualizar existencias y aplicar pagos a las compras pendientes. |
| **Caja y finanzas** | Registrar gastos y cerrar la caja con efectivo esperado, efectivo contado y diferencia. En la V3 el propietario puede llevar un diario manual con apertura, transferencias, pagos de principal y reversiones. |

## Perfiles de acceso

- **Propietario.** Administra el negocio, el equipo, las compras y los cierres. En la V3 también gestiona el diario financiero.
- **Caja.** Registra ventas, clientes y abonos, y consulta su propio historial de ventas.
- **Inventario.** Gestiona catálogo, existencias y reposición. En la V3 puede importar productos, administrar códigos y generar etiquetas.

## Versiones y despliegue

| Entorno | Rama | Estado |
| --- | --- | --- |
| Sitio principal | `main` | Versión publicada |
| Vista previa V3 | `feature/erp-financiero-v3` | Despliegue automático desde GitHub. Usa una base de pruebas de Supabase y acceso por la cuenta escolar de Vercel. |

Se verificaron en la vista previa el inicio de sesión, una venta por peso, el descuento de inventario y el acceso a Finanzas. La integración automática de las operaciones con el diario, los pagos mixtos y la facturación fiscal siguen en desarrollo. Consulta el [estado de la V3](https://github.com/20242505/colmado-fiado-v2/blob/feature/erp-financiero-v3/docs/erp-v3/STATUS.md).

## Arquitectura

Vercel aloja las pantallas en HTML, CSS y JavaScript y la API en FastAPI. PostgreSQL en Supabase guarda la información en el esquema privado `colmado`. Los permisos se verifican en la API y las operaciones que mueven existencias o dinero se registran en transacciones. La aplicación usa pesos dominicanos y la zona horaria de Santo Domingo.

- [Arquitectura y tablas](docs/modelo_datos.md)
- [Flujos y perfiles](docs/diagrama_casos_de_uso.md)
- [Crédito y cuentas por cobrar](docs/api_fiado.md)
- [Instalación y publicación](docs/guia_equipo.md)

## Ejecutar en local

Requiere Python 3.12 y PostgreSQL 17. Usa una base independiente y aplica las [migraciones de la rama elegida](supabase/migrations) en orden.

1. Instala las dependencias con `python -m pip install -r requirements.txt`.
2. Copia `.env.example` a `.env` y configura `COLMADO_DATABASE_URL` con un usuario de base de datos de permisos limitados.
3. Crea la primera cuenta de propietario con `python -m backend.crear_dueno <usuario> "<nombre>"`. La contraseña se solicita en la terminal.
4. Ejecuta `python -m uvicorn app:app --reload` y abre [la aplicación local](http://127.0.0.1:8000) o la [documentación de la API](http://127.0.0.1:8000/api/docs).

Para ejecutar las pruebas, instala `pytest` y `httpx2`, configura `COLMADO_TEST_DATABASE_URL` con una base desechable migrada y ejecuta `python -m pytest -q`. La V3 usa una segunda base de pruebas para el catálogo y el diario financiero. Consulta la [evidencia de pruebas de la V3](https://github.com/20242505/colmado-fiado-v2/blob/feature/erp-financiero-v3/docs/erp-v3/TESTS.md).

## Proyecto académico

Proyecto de **Análisis y Diseño de Sistemas** del Tecnólogo en Desarrollo de Software del ITLA.

| Integrante | Aporte |
| --- | --- |
| Eddian Hernández | Diseño de datos, clientes y reglas de crédito |
| Miguel Ángel | Inventario, ventas de contado, proveedores y compras |
| Ian Lara | Pantallas de clientes y caja, diagramas |
| Pedro Eusebio | Pantallas de inventario, cierre y usuarios, gestión de sesiones y cierre diario |
