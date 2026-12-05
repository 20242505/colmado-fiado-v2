# Presentación de Mi Colmado

Proyecto de Análisis y Diseño de Sistemas del Tecnólogo en Desarrollo de Software del ITLA.

## Cómo presentar la app

Mi Colmado es un punto de venta y administrador de negocios para pequeños comercios dominicanos. Reúne ventas de contado y a crédito, clientes, inventario, proveedores y cierre de caja. Su V3 incorpora pesaje, códigos de barras, importación de catálogo y un diario financiero manual para el propietario.

## Qué mostrar en la demostración

1. Abre la [vista previa escolar de la V3](https://colmado-fiado-v2-git-feature-erp-financiero-v3-20242505.vercel.app/) e inicia sesión con la cuenta asignada.
2. Busca un producto por código. Registra una venta por peso con tara y revisa cómo se descuenta la existencia.
3. Abre un estado de cuenta. Muestra el límite de crédito, las ventas pendientes y el registro de un abono.
4. Revisa el kardex y una compra a proveedor con su vencimiento y saldo pendiente.
5. Abre el cierre de caja. Explica el efectivo esperado y la diferencia frente al efectivo contado.
6. En Finanzas, muestra una cuenta, una transferencia registrada y, si corresponde al ejercicio, su reversión.

La vista previa usa una base de datos de pruebas. La [página principal](https://colmado-fiado-v2.vercel.app/) permite mostrar la versión publicada.

## Decisiones de diseño

- **Permisos por perfil.** Propietario, Caja e Inventario tienen funciones distintas. La API comprueba los permisos.
- **Consistencia.** Venta y existencias se actualizan juntas. La V3 admite claves de idempotencia para reintentos.
- **Trazabilidad.** Los movimientos guardan su referencia y su operador. Un asiento registrado se corrige con una reversión.
- **Despliegue.** Vercel ejecuta FastAPI y Supabase aloja PostgreSQL. GitHub dispara los despliegues según la rama.

[Equipo y funciones](../README.md) · [Modelo de datos](modelo_datos.md) · [Estado de la V3](https://github.com/20242505/colmado-fiado-v2/blob/feature/erp-financiero-v3/docs/erp-v3/STATUS.md)
