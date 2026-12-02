# Registros

Aquí viven los registros que cambian: los pedidos, los cobros y los pagos. Son tablas `.csv`, una fila por hecho. **Nunca van en un archivo `.md`**: un `.md` se lee entero y se desactualiza, una tabla se cruza y se suma.

No hay una base de datos: es una carpeta ordenada que se sube a GitHub. Si {{DUENO}} ya lleva estos registros en otro programa, ese programa manda y aquí no se copian.

## Reglas
- Montos como número plano con punto decimal (`1500`, no `1.500` ni `$1500`) y fechas `AAAA-MM-DD`.
- Un dato que falta se deja vacío. Nunca cero.
- `fuente` dice de dónde salió la fila y cuándo: lo que {{DUENO}} dijo, un comprobante o un archivo. Sin fuente no entra.
- **Sin datos de personas.** La tabla no lleva nombres de personas, teléfonos, correos ni documentos. `cliente_ref` y `proveedor_ref` son un código corto (`C-001`) o el nombre de una empresa. El código de una persona se explica en `trabajo/<equipo>/privado/`, que git ignora.
- Una fila no se borra. Si algo cambia, se corrige el `estado` o se agrega una fila nueva. Una anulada queda con estado `anulado`.
- Cada habilidad que escribe aquí termina subiendo el cambio a GitHub (`git add` de cada archivo, `git commit` y `git push`, como dice `AGENTS.md`). Si no puede, le dice a {{DUENO}} en una línea que falta subirlo.

## Las tablas
- `pedidos.csv`: lo acordado. Columnas `pedido_id,fecha,cliente_ref,producto,monto,moneda,estado,fecha_entrega,fuente`. `estado` es `abierto`, `entregado` o `anulado`.
- `cobros.csv`: la plata que entra. Columnas `cobro_id,pedido_id,cliente_ref,concepto,monto,moneda,estado,fecha_esperada,fecha_pago,fuente`. `estado` es `esperado`, `pagado` o `anulado`. `pedido_id` enlaza con `pedidos.csv`.
- `pagos.csv`: la plata que sale. Columnas `pago_id,fecha,proveedor_ref,concepto,monto,moneda,estado,fecha_pago,fuente`. `estado` es `pendiente`, `pagado` o `anulado`.

Los precios no se copian aquí: salen de `nucleo/oferta-y-precios.md`. Si hace falta otra tabla (tratos, contactos), se agrega con su línea en esta lista.
