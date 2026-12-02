# Equipo de Ventas

Responder a quien pregunta, dar el precio correcto y seguir a quien se enfrió o compró y no volvió.

## Roles
- **El cotizador:** `roles/cotizador.md`. Convierte una consulta en un precio de la lista y en una respuesta lista.
- **El seguimiento:** `roles/seguimiento.md`. Escribe a quien pidió precio y no avanzó, y a quien ya compró y no volvió.

## Flujo
cotizador (precio y respuesta) → {{DUENO}} aprueba y la manda → seguimiento (si la persona se enfría o no vuelve) → {{DUENO}} aprueba y la manda

## Habilidad del equipo
`vender`

## Qué es de quién
| Tarea | Tipo |
|---|---|
| Decidir un descuento o un caso especial | Tuyo, con ayuda de la IA |
| Redactar la respuesta a un cliente | Tuyo, con ayuda de la IA |
| Armar la lista de a quién seguir hoy | Repetido: a la tercera vez se vuelve habilidad o herramienta |
| Calcular un total con varias piezas | Repetido: se vuelve un script en `herramientas/` |

## Qué entrega hoy
- Borradores de una sola pieza en `trabajo/ventas/privado/`, sin el nombre del cliente en el archivo. El estado de cada trato vive en el programa de {{DUENO}}. Si no tiene uno, el cerebro se lo dice y lo deja como `PENDIENTE`.

## Queda para después
- Leer las conversaciones desde tu programa de clientes: hace falta conectarlo. Mientras tanto, {{DUENO}} pega lo que necesite o lo cuenta de memoria.
- Enviar mensajes: nunca desde el cerebro sin conexión y sin el OK de {{DUENO}}. Los envía {{DUENO}}.

Su contexto: `equipos/ventas/contexto.md`
