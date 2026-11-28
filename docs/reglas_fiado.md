# Reglas de negocio del fiado

Responsable: Eddian Hernández. Estas reglas las aplica el servicio `servicios/fiado/` (clase `ServicioFiado`).

## 1. Reglas acordadas por el equipo

| # | Regla | Dónde se aplica |
|---|---|---|
| R1 | **Saldo del cliente = suma de ventas fiadas − suma de abonos.** | `ServicioFiado.CalcularSaldoAsync`, vista `vista_saldos_clientes` |
| R2 | Cada cliente tiene un **límite de crédito**. Un cliente nuevo empieza con el límite configurado en `configuracion.limite_credito_inicial`. | `ServicioClientes.RegistrarAsync` |
| R3 | Fiar una venta solo se permite si **saldo actual + monto de la venta ≤ límite**. Si lo supera, se rechaza con un mensaje claro. | `ServicioFiado.FiarVentaAsync` |
| R4 | Solo el **dueño** puede autorizar la excepción al límite. Se guarda **quién autorizó** (`ventas.autorizada_por`) y se marca `ventas.excede_limite = TRUE`. | `ServicioFiado.FiarVentaAsync` |
| R5 | Un **abono** puede ser parcial o total y se aplica al **saldo general** del cliente. | `ServicioFiado.RegistrarAbonoAsync` |
| R6 | **Cliente con atraso** = saldo > 0 y más de N días desde su último abono (o desde su primer fiado pendiente si nunca abonó). N = `configuracion.dias_para_atraso`. | `ServicioFiado.EvaluarAtraso` |
| R7 | Un **empleado** puede fiar dentro del límite. Solo el **dueño** cambia límites o autoriza excepciones. | `ServicioClientes.DefinirLimiteAsync`, `ServicioFiado.FiarVentaAsync` |
| R8 | Los valores configurables van en la tabla `configuracion`, no fijos en el código. | `ServicioConfiguracion` |

## 2. Decisiones tomadas donde la regla era ambigua

Se eligió siempre la opción más simple de explicar y de programar.

| # | Duda | Decisión |
|---|---|---|
| D1 | ¿Se guarda el saldo en una columna? | **No.** Se calcula cada vez (R1). Evita saldos desactualizados. |
| D2 | ¿"No supera el límite" incluye llegar exacto al límite? | **Sí.** Si saldo + venta = límite, se permite. Solo se rechaza si es **mayor**. |
| D3 | ¿Cómo autoriza el dueño la excepción? | La petición trae `idUsuarioAutoriza`. El servicio verifica que ese usuario exista, esté activo y tenga rol `dueno`. Si el que vende ya es el dueño, igual debe enviar su id en `idUsuarioAutoriza`: así la excepción siempre es una decisión consciente y queda registrada. |
| D4 | ¿Cómo se sabe quién hace la petición si el login todavía no existe? | Cada petición trae `idUsuario`. El servicio valida que el usuario exista, esté activo y tenga el rol necesario. Cuando el módulo de login esté listo, ese id saldrá de la sesión. |
| D5 | ¿Un abono puede ser mayor que el saldo? | **No.** Se rechaza. El saldo nunca queda negativo (no manejamos "saldo a favor"). Tampoco se acepta abono si el saldo es 0. |
| D6 | ¿Qué es exactamente el "primer fiado pendiente"? | Se recorren los movimientos en orden de fecha llevando el saldo. El **primer fiado pendiente** es el primer fiado que se hizo después de la última vez que el saldo quedó en 0 (o desde el inicio). La **fecha de referencia** del atraso es la más reciente entre el último abono y ese primer fiado pendiente. Ejemplos: <br>• Nunca abonó → cuenta desde su primer fiado. <br>• Abonó parcial hace 25 días y no ha vuelto a pagar → cuenta desde ese abono. <br>• Saldó todo hace 100 días y hoy fió de nuevo → cuenta desde hoy (no sale atrasado de una vez). |
| D7 | ¿"Más de N días" es > o ≥? | **Mayor estricto.** Con N = 15, a los 15 días todavía no está atrasado; a los 16 sí. Se cuentan días completos. |
| D8 | ¿A un cliente con atraso se le puede fiar? | **Sí**, si no pasa el límite. La respuesta trae un **aviso** para que el cajero se lo recuerde. Bloquearlo no lo pide ninguna regla. |
| D9 | ¿A un cliente inactivo se le puede fiar? | **No.** Se rechaza. |
| D10 | ¿Quién pone el precio de la venta fiada? | El servicio toma `productos.precio_venta` de la base. El front solo manda producto y cantidad, así nadie cambia precios desde la caja. |
| D11 | ¿Fiar descuenta inventario? | **Sí.** La venta fiada es una venta: se valida existencia y se descuenta `productos.existencia` en la misma operación (todo o nada). Si un producto no tiene existencia suficiente, se rechaza la venta completa. |
| D12 | ¿Al registrar un cliente se puede escoger su límite? | **No.** Siempre empieza con el límite inicial configurado (R2). Para cambiarlo, el dueño usa "Definir límite de crédito" (R7). Editar cliente tampoco cambia el límite. |
| D13 | ¿Cómo se "envía" el recordatorio? | Fuera de alcance enviar mensajes automáticos. El listado de atrasados trae un **texto de recordatorio listo** y el teléfono del cliente para que el dueño lo mande por WhatsApp o llamada. |
| D14 | ¿Puede bajarse el límite por debajo del saldo actual? | **Sí.** El dueño decide. El cliente simplemente no podrá fiar más hasta que abone. |
| D15 | ¿Cédula obligatoria? | **No.** Muchos clientes de colmado no la dan. Si se da, no puede repetirse. |

## 3. Mensajes de rechazo

El servicio responde con un código y un mensaje claro en español. Ejemplo de límite excedido:

```
Límite de crédito excedido: Ramón Batista debe RD$1,140.00 y su límite es RD$1,000.00.
Con esta venta de RD$250.00 quedaría en RD$1,390.00 (RD$390.00 por encima).
Solo el dueño puede autorizar la excepción.
```

| Código | Cuándo |
|---|---|
| `LIMITE_EXCEDIDO` | La venta pasa el límite y no viene autorización. |
| `AUTORIZACION_INVALIDA` | El autorizador no existe, está inactivo o no es dueño. |
| `PERMISO_DENEGADO` | Un empleado intenta cambiar un límite. |
| `CLIENTE_INACTIVO` | Se intenta fiar a un cliente inactivo. |
| `SIN_EXISTENCIA` | Un producto no tiene suficientes unidades. |
| `ABONO_INVALIDO` | Abono ≤ 0, mayor que el saldo, o cliente sin deuda. |
| `DATOS_INVALIDOS` | Faltan datos o tienen formato incorrecto. |
| `NO_ENCONTRADO` | Cliente, usuario o producto no existe. |
