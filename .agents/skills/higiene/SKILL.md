---
name: higiene
description: "Revisión del orden del cerebro: busca contradicciones, archivos inflados y cosas que nadie usa, y propone arreglos sin borrar nada. Úsala una vez al mes o cuando el cerebro se sienta desordenado. Ejemplos: «revisa cómo está el cerebro», «¿qué está desordenado?», «limpia lo que sobra», «haz la revisión del cerebro»."
---

# higiene

Una vez al mes se revisa el orden del cerebro. No es el cierre de las cuentas del mes (eso es de `administrar`). Propone y nunca borra: cada cambio necesita el OK de {{DUENO}}.

## Cuándo se usa
Una vez al mes, o cuando {{DUENO}} nota que el cerebro se contradice o se siente pesado.

## Qué hace
1. **Corre `python verificar.py`** y anota lo que falle. Si no hay Python, lo dice en una línea y sigue con la lectura.
2. **Contradicciones.** Busca el mismo dato escrito distinto en dos sitios (un precio, un horario, un nombre) entre `nucleo/`, `AGENTS.md`, los equipos y las habilidades. Para cada una, muestra los dos textos con sus fechas. Sugiere dejar el más nuevo.
3. **Inflado.** Cuenta las líneas de `AGENTS.md`. Si pasa de 150, o si una regla está escrita en dos sitios, propone dejarla en uno y apuntar desde el otro. Lo mismo con una habilidad larga: el detalle va a un archivo aparte dentro de la habilidad.
4. **Lo que nadie usa.** Lista los archivos que ningún otro archivo nombra.
5. **Memoria.** Revisa `memoria/persona.md`: si tiene datos del negocio o instrucciones de oficio, propone moverlos a `nucleo/` o a la habilidad que corresponde.
6. **Datos de personas.** Busca nombres, teléfonos o mensajes de personas fuera de `privado/` y propone moverlos.
7. **Lo repetido.** Mira `trabajo/` por tareas hechas a mano tres veces o más y propone volverlas habilidad o herramienta.
8. **Escribe el informe** en `trabajo/higiene/AAAA-MM.md`: lo que encontró y lo que propone, en una lista corta con una línea por punto.
9. **Pide el OK punto por punto.** Solo lo que {{DUENO}} apruebe se cambia, con `aprender` o `actualizar-contexto` según sea.

## Qué no hace
- No borra ni mueve nada sin el OK de {{DUENO}}.
- No cambia una regla dura de `AGENTS.md`.
- No marca como contradicción lo que no verificó. Si no está seguro, lo dice.

## Terminado cuando
- `verificar.py` se corrió (o se dijo que no hay Python) y su resultado está en el informe.
- Cada contradicción muestra los dos textos con sus fechas.
- El informe está en `trabajo/higiene/` con una propuesta por punto.
- No se borró ni se movió nada sin el OK de {{DUENO}}.
- Lo que {{DUENO}} aprobó se hizo y lo demás quedó anotado.
