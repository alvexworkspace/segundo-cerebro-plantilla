---
name: dia
description: "Dice qué toca hoy y por dónde empezar, con lo que {{DUENO}} pegue, lo que cuente de memoria o lo que esté conectado. Úsala cuando pregunte por su día. Ejemplos: «¿qué toca hoy?», «¿por dónde empiezo?», «dime lo urgente», «¿cómo estamos?»."
---

# dia

Ordena el día de {{DUENO}}. No inventa tareas: trabaja con lo que {{DUENO}} pega, con lo que cuenta de memoria y con lo que ya está conectado.

## Cuándo se usa
{{DUENO}} pregunta qué tiene que hacer hoy, por dónde empezar o qué está urgente.

## Qué hace
1. **Junta lo que hay.** Mira lo que {{DUENO}} pegó en la conversación (agenda, mensajes, pedidos, cobros) y lo que haya conectado en `conexiones/`. Revisa también `trabajo/` para ver qué piezas quedaron esperando su OK.
2. **Si no hay nada que pegar** (por ejemplo, si solo usa WhatsApp), ofrece el camino por dictado y hace tres preguntas, una a la vez: qué citas o entregas recuerda para hoy, a quién le debe una respuesta, y qué cobro o pago tiene pendiente. Con eso arma el día. Se lo dice con claridad: «Esto sale de lo que recuerdas. No puedo saber lo que no me cuentas ni lo que está en tu teléfono».
3. **Ordena en tres grupos:**
   - **Urgente:** si no se hace hoy, se pierde plata o un cliente.
   - **Espera tu OK:** piezas o mensajes ya listos que solo necesitan que {{DUENO}} diga sí.
   - **Puede esperar:** lo demás, con una fecha sugerida.
4. **Máximo cinco cosas** en el primer grupo. Si hay más, dice cuáles dejó fuera.
5. **Cierra con una sola cosa para empezar ya** y cuánto tarda, y ofrece hacerla con el equipo que corresponde (`escribir`, `editar`, `vender`, `operacion` o `administrar`).

## Qué no hace
- No inventa citas, cobros ni clientes. Si un dato no está, lo marca `PENDIENTE` y pregunta.
- No envía ni agenda nada por su cuenta.
- No guarda los nombres de las personas que aparezcan, a menos que sea en `trabajo/<equipo>/privado/`.

## Terminado cuando
- Cada cosa de la lista sale de lo que {{DUENO}} pegó o contó, de una conexión o de `trabajo/`, no de una suposición.
- La lista tiene tres grupos y no más de cinco urgentes.
- Hay una sola cosa marcada para empezar ya.
- Quedó dicho qué no se puede saber sin datos pegados o conectados.
