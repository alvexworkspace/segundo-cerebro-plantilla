# Molde para sumar un equipo

Copia esta carpeta a `equipos/<nombre-del-equipo>/`, con el nombre en minúsculas y sin tildes. Después sigue estos pasos.

1. Cambia el título de este archivo por el nombre del equipo y la frase de abajo por lo que hace, en una línea.
2. Escribe uno o dos roles en `roles/`, copiando `roles/rol.md`. Un rol es un archivo que la habilidad lee en la misma conversación. Si el equipo saca piezas a nombre de {{DUENO}}, suma un rol revisor, que es una pasada propia con su archivo y que no le pide nada a {{DUENO}}.
3. Llena `contexto.md` con lo que ya se sabe y deja `PENDIENTE: <qué falta y a quién se le pregunta>` en lo demás.
4. Crea la habilidad del equipo en `.agents/skills/<nombre-del-equipo>/SKILL.md`, copiando la de `operacion`. Lleva `name` igual al nombre de la carpeta, `description` con frases de ejemplo entre «comillas» y cierra con `## Terminado cuando` de 3 a 6 comprobaciones.
5. Agrega una fila al enrutador de `AGENTS.md` con lo que se pide, frases de ejemplo y la habilidad.
6. Corre `python herramientas/sincronizar.py` y después `python verificar.py`.

Cada tarea del equipo se marca como trabajo tuyo que la IA acelera o como algo repetido que se vuelve herramienta.

## Roles
- **Nombre del rol:** `roles/rol.md`. Qué hace en una frase.

## Flujo
rol (qué entrega) → {{DUENO}} aprueba

## Habilidad del equipo
`<nombre-del-equipo>`

## Qué es de quién
| Tarea | Tipo |
|---|---|
| PENDIENTE: la primera tarea | Tuyo, con ayuda de la IA, o repetido |

## Qué entrega hoy
- Resultados en `trabajo/<nombre-del-equipo>/`. Lo que lleve datos de personas va a `trabajo/<nombre-del-equipo>/privado/`, como borrador de una sola pieza y sin el nombre de la persona en el archivo.

## Queda para después
- PENDIENTE: lo que todavía no se puede hacer.

Su contexto: `equipos/<nombre-del-equipo>/contexto.md`
