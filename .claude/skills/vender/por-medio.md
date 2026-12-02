# Vender por entregable

Los pasos de cada entregable de la venta. Se lee solo la sección que toca. No trae precios ni voz: salen de `nucleo/oferta-y-precios.md` y `nucleo/voz.md`, que mandan.

## Antes de entregar, en cualquier entregable

- Cada precio sale de `nucleo/oferta-y-precios.md`. Ninguno sale de la memoria.
- Cada cifra sobre el cliente la dijo alguien y se sabe quién, dónde y cuándo.
- Lo que falta se muestra como «sin dato», nunca como cero.
- Nada se envía: lo manda {{DUENO}}.

## Precio y respuesta a un cliente

- Se identifica qué pide y se busca ese producto en la lista. Se aplican las reglas de precio escritas ahí (mínimos, descuentos, formas de pago).
- La respuesta es corta, en el idioma del cliente, con el precio, qué incluye y una pregunta que lleve al siguiente paso.
- Si el precio no está, se pregunta a {{DUENO}} y se ofrece guardarlo con `actualizar-contexto`.

## Preparar una llamada

- Se lee lo que ya se habló con esa persona y lo que {{DUENO}} sabe de su negocio.
- Se prepara el orden: entender su situación y su problema, medir cuánto le cuesta, y solo después el precio.
- Se anotan las objeciones probables (precio, tiempo, «lo tengo que pensar») y qué se responde a cada una con lo que sí ofrece el negocio.
- Al colgar, la llamada pasa por «Analizar una llamada».

## Cotización o propuesta

- Se parte de lo que el cliente dijo, con sus palabras. Las citas son textuales y nunca se arreglan.
- Se escribe el alcance cerrado: qué incluye y qué no, para que lo esperado y lo entregado coincidan. Lo que prometió la conversación de palabra tiene que estar escrito igual.
- El precio, la moneda y las condiciones se leen de `nucleo/oferta-y-precios.md`. Nunca se pone un descuento que {{DUENO}} no haya dicho.
- Antes de cotizar se mira el margen: por cuánto sale y cuánto cuesta hacerlo. Si falta el costo, se pregunta.
- La cifra de quien ejecuta el trabajo manda sobre la de quien lo vende.
- El texto va por `escribir` y el diseño del documento por `ui`.
- Si queda un marcador de doble llave sin reemplazar, el documento no está listo.

## Seguimiento

- Se escribe a quien pidió precio y no contestó y a quien compró hace tiempo y no ha vuelto, con algo de valor en cada mensaje y un tope de toques.
- La lista de a quién seguir sale del programa de {{DUENO}} o de lo que él cuente. Sin su lista no se sabe quién falta.

## Analizar una llamada

- Entrada: la transcripción pegada o un archivo. Si no tiene etiquetas de quién habla, se infiere y se dice.
- Se recorre entera: quién habló cuánto, si se entendió el problema antes de dar el precio, qué objeciones salieron y cuáles no se dijeron.
- Salida: qué se hizo bien, qué se hizo mal (lo malo primero, sin lamer), una ficha del prospecto con su problema y su criterio para decidir, y la objeción que quedó sin responder.
- Lo que se aprende de varias llamadas vale más que una sola: los patrones van a `nucleo/audiencias.md` con la fecha.
- Las llamadas pueden traer datos de personas: el análisis va a `trabajo/ventas/privado/`.
