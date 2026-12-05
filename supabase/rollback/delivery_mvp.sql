-- Destructivo: exportar los pedidos de demostración y confirmar antes de ejecutar.
BEGIN;
DROP TABLE colmado.delivery_eventos, colmado.delivery_items, colmado.deliveries, colmado.delivery_repartidores, colmado.delivery_zones;
COMMIT;
