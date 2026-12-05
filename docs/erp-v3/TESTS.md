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

## Sprint 1

- Suite completa con bases desechables vacías y migradas. Definir
  `COLMADO_TEST_DATABASE_URL` y `COLMADO_V3_TEST_DATABASE_URL` con bases
  separadas, y ejecutar `python -m pytest -q --durations=5`. Se usó el rol
  `colmado_runtime`. Resultado local: 5 aprobadas, 0 fallidas, 9.55 s y
  la advertencia de deprecación anterior.
- Verificado redondeo comercial, conversiones, venta sin peso rechazada,
  dos solicitudes concurrentes con la misma clave, conflicto con contenido
  distinto, dos conexiones compitiendo por stock y conservación del kardex.
- Etiquetas PNG/PDF/SVG e historial dentro de la suite. ZXing decodificó las
  imágenes PNG Code 128, EAN-13, EAN-8 y UPC-A, incluido el cero inicial.
- Importación Excel con código de texto y CSV de 2,000 productos. Vista
  previa de duplicados por nombre y código, transacción que rechaza el lote
  inválido completo y repetición de la confirmación sin duplicar productos.
  Las operaciones de esa prueba ocuparon 2.54 s en el entorno local.
- Edge sin interfaz mediante Playwright verificó inicio de sesión, código
  desconocido, teclado de escaneo, fallback sin balanza, peso manual con
  coma y tara, venta por RD$225.00, vista de inventario y carga de CSV.
- Sobre la copia restaurada se verificaron 2,001 códigos internos distintos,
  2,001 movimientos de apertura, 48,004 unidades y RD$100.00 en ventas.
- Sin pruebas de hardware físico ni despliegue remoto de V3.
