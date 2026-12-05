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
`20261205005156_historial_etiquetas`, con el complemento
`20261205011200_trazabilidad_peso`.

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

## Sprint 2 · Primera versión del diario financiero

Archivos modificados · módulo FastAPI de finanzas, modelos del diario,
pantalla Finanzas para el propietario, pruebas y documentación.

Migración creada · `20261205010700_diario_financiero`. Agrega cuentas
contables y financieras, encabezados de asientos y sus partidas al esquema
privado `colmado`. Los registros históricos de operaciones se conservan.

Implementado · cuentas por clase y medio financiero, apertura única con
referencia de evidencia, saldos a fecha de corte, transferencias, ingresos,
gastos, aportes, retiros, préstamos y pagos de principal. Los saldos de deuda
y crédito disponible se muestran por separado. El diario registra reversiones
y conserva los movimientos originales. La API requiere clave de idempotencia.

Probado en local · autorización del propietario, apertura, transferencias con
liquidez constante, pago de principal con menor liquidez y menor deuda,
comisión separada, reversión, reintentos y validaciones transaccionales de PostgreSQL.

Pendientes del sprint · períodos contables, conciliación bancaria y de
auxiliares contra el mayor, presupuestos y política de ajustes de apertura.
El diario registra operaciones manuales; la integración automática con
venta, compra, inventario, cuentas por cobrar y cuentas por pagar sigue
pendiente. Los saldos reales deben documentarse al corte.

Riesgos · una apertura incorrecta afecta todos los saldos posteriores.
El propietario debe verificar el respaldo de cada importe y acordar las
contrapartidas con el responsable contable antes del piloto.

Decisiones · el saldo se deriva de las partidas del diario. Las operaciones
históricas del sistema anterior no se convierten automáticamente en caja.
PostgreSQL exige partida doble y cierra cada asiento al finalizar su transacción.

## Estado de publicación

V3 desplegada en [Vista previa de la rama V3](https://colmado-fiado-v2-git-feature-erp-financiero-v3-20242505.vercel.app)
del proyecto escolar. Usa autenticación de Vercel y la base de Supabase de
pruebas con 28 tablas. GitHub disparó el despliegue de la revisión
`f992d03`. Verificados el inicio de sesión, una venta sintética con tara
por RD$225.00, existencias, reintento sin duplicado y acceso a Finanzas.

El dominio principal sigue en la rama `main`. La promoción requiere
un respaldo reciente restaurado, verificación de la migración sobre una
copia y aprobación para aplicar cambios a la base de producción.

Prioridad de continuación · terminar el corte contable y la conciliación;
después integrar pagos mixtos, devoluciones, ventas y compras con el diario.
La emisión fiscal necesita validación oficial y un proveedor habilitado.
También quedan pendientes los reportes avanzados, el piloto y la verificación
física de los periféricos.
