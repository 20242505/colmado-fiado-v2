# Mi Colmado ERP V3

## Sprint 0 · Auditoría y entorno

Base de código `af5d0c75d6a052892f76176c7717edd868cf6b90`.
Rama de trabajo `feature/erp-financiero-v3`. Las pruebas se ejecutan en una
instancia local PostgreSQL 17 separada del proyecto escolar.

Archivos modificados · este registro, DECISIONS.md, TESTS.md y MIGRATION_PLAN.md.

Migraciones creadas · la línea base usa `20261204230610` y `20261204233339`.

Pruebas ejecutadas · 2 aprobadas, 0 fallidas. Restauración sintética aprobada.
El inventario restaurado incluye 2,001 productos y 48,004 unidades de prueba.

Funcionalidades auditadas

| Área | Existe en main | Trabajo en V3 |
|---|---|---|
| Sesiones y perfiles | Cookie, roles, límites de acceso | Permisos finos, 2FA y aislamiento por negocio |
| Catálogo | SKU, categoría, precios, unidades enteras | Modalidades, conversiones, códigos, etiquetas e importación |
| POS | Contado, crédito, existencias y autorización | Pesaje y scanner, pagos mixtos, devoluciones y reintentos |
| Clientes | Límite, saldo y abonos generales | Documentos, vencimientos y aplicaciones |
| Inventario | Existencia y mínimo, costo histórico de ventas | Decimales, costo promedio y kardex |
| Compras | Compra, detalle, proveedor, pagos | Recepciones, conversiones, devoluciones y conciliación |
| Caja | Cierre diario y gastos | Turnos, fondo inicial y arqueos |
| Finanzas y contabilidad | Totales de operaciones | Cuentas, movimientos, partida doble y conciliación |
| Fiscal | Pendiente | Reglas DGII, proveedor, e-CF y contingencia |
| Reportes | Panel e historial | Reportes operativos y exportación |
| Hardware y offline | Pendiente | Adaptadores con pruebas, operación offline condicionada |

Pendientes · validación de un respaldo autorizado de producción, entorno Vercel
Preview con base independiente y pilotos. Los sprints de implementación siguen
su orden de dependencia.

Riesgos · conversión de columnas de inventario, origen de los saldos iniciales,
riesgo de delegar el tipo fiscal al medio de pago y de duplicar operaciones.

Decisiones · conservar las rutas de ventas existentes y los identificadores
históricos. Desarrollar con datos sintéticos y verificar integridad antes de
proponer la promoción.

## Sprint 1 · Catálogo, caja e inventario

Archivos modificados · rutas y servicios FastAPI, modelos SQLAlchemy, pantallas
de caja e inventario, dependencias de etiquetas y Excel, pruebas y este registro.

Migraciones creadas · `20261205004600_catalogo_pos_fraccionario` y
`20261205005156_historial_etiquetas`.

Implementado y probado en PostgreSQL local · catálogo por unidad, peso,
volumen o presentación. Etiquetas PNG, SVG y PDF. Historial de impresión.
Importación CSV/XLSX con vista previa, errores por fila y confirmación
transaccional. POS con cotización y captura de peso en servidor, código leído
por teclado y opción manual. Inventario fraccionario, kardex, costo promedio
en compras y protección contra operaciones duplicadas.

Pruebas ejecutadas · 5 aprobadas, 0 fallidas en la suite con el rol técnico.
El recorrido en Edge y la lectura de cuatro tipos de barras con ZXing se
registraron por separado. La copia con 2,001 productos preservó existencias,
historial y saldo. Los detalles están en TESTS.md.

Pendientes · publicación Preview, configuración de etiquetas de balanza con
peso embebido, lotes y conteo físico. Fueron simuladas las pulsaciones del
lector. Quedan por probar lector, balanza, impresión y papel físicos.

Riesgos · los equipos que requieran un protocolo de fabricante necesitan
un adaptador específico. El rendimiento medido fue local. Antes de vender
con conversiones se deben validar las unidades de cada artículo.

Decisiones · el backend calcula cantidad base y subtotal. Cada escaneo por
peso requiere una medición. Si falla la lectura electrónica se conserva el
flujo manual. La fecha local del negocio se rige por America/Santo_Domingo.
