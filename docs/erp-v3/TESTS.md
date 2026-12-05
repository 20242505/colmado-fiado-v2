# Evidencia de pruebas

## Sprint 0

- PostgreSQL local 17, contenedor `colmado-erp-v3` y base `colmado_baseline`.
- Se aplicaron las dos migraciones de main con Supabase CLI 3.5.0.
- `python -m pytest -q` con `COLMADO_TEST_DATABASE_URL` apuntando a la base local.
  Resultado: 2 aprobadas, 0 fallidas. Se registró una advertencia de
  deprecación de OpenTelemetry.
- Copia en formato personalizado con `pg_dump -Fc` y restauración con
  `pg_restore --exit-on-error` en `colmado_restaurada`.
- Coincidieron los conteos de productos, ventas, detalles, abonos, compras
  y cierres. Coincidieron la existencia total (48,004), el saldo por cobrar
  (RD$40.00) y las ventas (RD$100.00). Todos esos datos son sintéticos.
- SHA-256 del respaldo de la prueba
  `8fa09ca7d471e6ce40643c3a76612515f353322917b438441757129285fef2bc`.
