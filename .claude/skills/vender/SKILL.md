---
name: vender
description: "La puerta de la venta: dar un precio, responder a un cliente, preparar una llamada, cotizar, armar una propuesta, hacer seguimiento y analizar cómo se vendió. Úsala siempre que {{DUENO}} hable de cotizar o de cerrar con alguien. Ejemplos: «un cliente pregunta cuánto cuesta», «respóndele a este mensaje», «¿a quién le escribo hoy?», «hazme una cotización», «prepárame la llamada de mañana»."
---

# vender

El oficio de vender va en tres capas, de lo más general a lo más tuyo:
1. **Lo general:** los principios de esta carpeta, que sirven a cualquier oferta.
2. **Lo del formato:** los pasos de cada entregable de la venta, en `por-medio.md`.
3. **La oferta de {{DUENO}}:** `nucleo/oferta-y-precios.md` (qué vende, a qué precio, qué descuentos) y `nucleo/voz.md`. **Esta capa manda.** Si un principio y la oferta chocan en una cifra, gana `nucleo/oferta-y-precios.md`.

## Cuándo se usa
Cuando alguien pregunta un precio, cuando hay que responder o seguir a un posible cliente, antes y después de una llamada de venta, y para armar una cotización o una propuesta.

## Qué hace
1. **Lee `equipos/ventas/contexto.md`, `nucleo/oferta-y-precios.md` y `nucleo/voz.md`.** Si la oferta está en `PENDIENTE`, no das ningún precio: preguntas qué se vende y a cuánto.
2. **Abre `INDICE.md`** y lee solo los principios que toquen. Abre `por-medio.md` y lee solo la sección del entregable.
3. **Entiende qué pide.** Si falta un dato para dar el precio, haz una sola pregunta.
4. **Rol cotizador** (`equipos/ventas/roles/cotizador.md`) para un precio o una respuesta. **Rol seguimiento** (`equipos/ventas/roles/seguimiento.md`) para escribir a quienes se enfriaron.
5. **Guarda el borrador** en `trabajo/ventas/privado/`, sin el nombre del cliente en el archivo. El estado del trato vive en `registros/` o en el programa de {{DUENO}}.
6. **Muestra la respuesta** y pide el OK. {{DUENO}} la envía desde su canal.
7. **Pasa lo que corrija {{DUENO}} por `aprender`:** una regla de precio va a `nucleo/oferta-y-precios.md` y una forma de decir algo a `nucleo/voz.md`.

## Qué no hace
- No envía nada ni firma. Prepara y {{DUENO}} manda.
- No da un precio ni un descuento que no estén en `nucleo/oferta-y-precios.md`. No contradice un precio que {{DUENO}} ya le dio a ese cliente.
- No promete un resultado: promete lo que se entrega.
- No inventa cifras sobre el negocio del cliente: cada una la dijo él o tiene su fuente.
- Si piden algo que no calza con ningún producto, avisa en vez de armar una oferta nueva.

## Terminado cuando
- Se leyó la oferta y la voz, y el precio de la respuesta sale de `nucleo/oferta-y-precios.md`, o se preguntó a {{DUENO}}.
- Cada cifra sobre el cliente tiene fuente y lo que falta está marcado «sin dato», nunca como cero.
- El borrador está en `trabajo/ventas/privado/`, sin nombres de clientes en el archivo.
- {{DUENO}} fijó el número final y dio su OK, y nada se envió desde el cerebro.
