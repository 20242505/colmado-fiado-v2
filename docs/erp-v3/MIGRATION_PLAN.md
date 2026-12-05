# Migración y recuperación

## Secuencia comprobada en pruebas

1. Registrar la revisión de código y las migraciones aplicadas.
2. Hacer una copia lógica en formato personalizado con PostgreSQL 17.
3. Verificar el hash y restaurar en una base independiente con el rol técnico
   disponible. Registrar conteos y sumas de control.
4. Aplicar las migraciones V3 sobre la copia. Verificar tipos de columnas,
   claves, permisos, saldo, existencias y regresión de la API.
5. Probar los movimientos nuevos y su efecto esperado. Comparar con consultas
   independientes antes de preparar una promoción.

## Riesgos y reversión

- Los campos de cantidades pasan de entero a NUMERIC(18,6). Se conservan los
  enteros previos y los identificadores. Antes de promover, medir los bloqueos
  de las tablas y probar la versión anterior con la migración aditiva aplicada.
- La vista de saldos depende de ventas, clientes y abonos. Mantener su fórmula
  durante la primera fase y comparar saldos por cliente antes y después.
- Después de registrar cantidades fraccionarias, volver a enteros truncaría
  información. Priorizar corrección hacia adelante. Si hay que restaurar,
  registrar el corte, preservar las nuevas operaciones y reconciliarlas antes
  de reabrir la caja.
- La promoción requiere respaldo reciente autorizado y restaurado, una base
  independiente para Preview, verificación de permisos y conciliación, y
  aprobación del propietario.
- El diario financiero se instala vacío. Para iniciar la operación, reconciliar
  efectivo real, bancos, inventario, deudas y auxiliares al corte. Registrar la
  referencia de la evidencia y proteger el acceso de escritura al propietario.
- Revalidar los roles al aplicar el diario. El rol técnico puede insertar
  asientos y partidas durante la misma transacción. La base rechaza asientos
  descuadrados y partidas agregadas después de que el asiento quede registrado.

## Despliegues del proyecto escolar

- Vercel está conectado a GitHub en el repositorio
  `20242505/colmado-fiado-v2`. Los cambios de `main` disparan un despliegue
  de producción. Los cambios de otras ramas disparan una vista previa.
- La base Supabase `colmado-v3-pruebas` está conectada solo a Preview. Ahí se
  aplican y prueban las migraciones antes de preparar la publicación al
  dominio principal. Usar registros sintéticos en ese entorno.
- Configurar `COLMADO_DATABASE_URL` como variable secreta de cada entorno con el
  rol técnico de la aplicación. Tras agregar o cambiar esa variable, desplegar
  de nuevo la rama para que la revisión use la conexión asignada.
- Verificar `/api/salud`, inicio de sesión y una venta de prueba antes de
  considerar lista una vista previa. La vista previa usa autenticación de
  Vercel y una cuenta de aplicación separada.
