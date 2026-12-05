# Decisiones del ERP V3

- Conservar HTML, CSS y JavaScript, FastAPI, PostgreSQL y las sesiones actuales.
- Trabajar en DOP y calcular la fecha de la jornada en America/Santo_Domingo.
- Usar una operación conectada como primer alcance. El modo sin conexión
  necesita cupos de inventario, reglas de turno y contingencia fiscal aprobada.
- Mantener precios, costos y cantidades con semántica decimal. Los límites de
  escala y el redondeo viven en un módulo central.
- Mantener los identificadores existentes. La vista de saldos seguirá leyendo
  ventas a crédito y abonos hasta que exista una fuente compatible con pagos mixtos.
- Aplicar el contrato del ERP por sprints y conservar la evidencia por entorno.
- Calcular los saldos financieros a partir de las partidas. Una transferencia
  entre cuentas líquidas modifica sus saldos individuales. El pago del
  principal de una deuda reduce la liquidez y el pasivo, y la comisión queda
  como gasto separado.
- Registrar la apertura financiera usando evidencia, fecha y responsable.
  Los movimientos del diario se conservan y cualquier reversión añade un
  asiento inverso enlazado al original.
- Registrar el peso bruto y la tara cuando estén disponibles. Una medición
  electrónica reportada como peso neto conserva ese valor directamente.

## Fuentes fiscales

- La [DGII anunció el 30 de noviembre de 2026](https://dgii.gov.do/noticias/Paginas/Nuevos-plazos-Facturacion-Electronica-colmados-pymes-otros-sectores.aspx)
  que publicaría nuevos plazos para colmados y otros grupos durante el primer
  trimestre de 2027. La clasificación y obligación del negocio deben comprobarse
  con su responsable antes de configurar la emisión. El mismo anuncio describe
  excepciones para los formatos 607 y 608, por lo que su aplicación requiere
  revisar el caso concreto.
- [Reglamentos y decretos oficiales de la DGII](https://www.dgii.gov.do/legislacion/decretos/Paginas/default.aspx)
  incluyen el Reglamento 587-24. Las fichas técnicas y el proveedor autorizado
  deben validarse antes de implementar reglas para comprobantes oficiales.
