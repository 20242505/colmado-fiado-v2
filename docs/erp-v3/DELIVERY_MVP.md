# Delivery: alcance de la demostración

Rama independiente de ERP V3. La venta local usa los endpoints existentes.
Seleccionar Pedido con delivery reutiliza el carrito y la cotización del POS (incluido el pesaje obligatorio) y guarda un pedido operativo con tarifa separada.
No crea una venta, reserva ni mueve inventario, no contabiliza ni recibe cobros: los métodos de pago son únicamente previstos. No usar para pedidos reales.

## Demostración
1. Iniciar sesión como propietario. En Delivery · Demo crear una zona (p.ej. Zona demo, RD$75) y un repartidor de prueba.
2. Caja: agregar productos, confirmar peso si aplica, seleccionar Pedido con delivery, cliente, teléfono, dirección, zona y método previsto. Crear pedido.
3. Delivery: marcar urgente, pasar a preparación, listo, asignar repartidor, en ruta y entregado.
4. Abrir el seguimiento mediante enlace. La página no muestra nombre, teléfono, dirección ni importes. El acceso externo dependerá de la protección del despliegue Preview.

## Seguridad y despliegue
La migración agrega únicamente cinco tablas privadas; el rol técnico tiene permisos limitados, no hay acceso directo anónimo. La API verifica la sesión y rol de caja, y filtra por negocio. Repartidores se registran manualmente, no cuentan con login.
No aplicar la migración en producción para esta demostración; la vista previa usa colmado-v3-pruebas.
Rollback en supabase/rollback/delivery_mvp.sql; exportar registros antes de ejecutarlo.
Pendiente: integración de ventas, reservas/devoluciones de stock, crédito/ITBIS y contabilidad, liquidación, login del repartidor y optimización de rutas. Umbrales de alerta demo 15/45 minutos fijos.
