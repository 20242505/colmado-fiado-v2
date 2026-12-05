# Mi Colmado ERP V3

## Sprint 0 · Auditoría y entorno

Base de código `af5d0c75d6a052892f76176c7717edd868cf6b90`.
Rama de trabajo `feature/erp-financiero-v3`. La primera media hora de trabajo
corresponde a la instancia local PostgreSQL 17, separada del proyecto escolar.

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
