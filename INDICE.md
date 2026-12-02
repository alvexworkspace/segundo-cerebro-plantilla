# Índice para el sistema

Al día el 2026-12-02. Una línea por archivo de lo que importa y las preguntas más comunes con su fuente. Lo lee cualquier sistema después de `AGENTS.md` y antes de buscar. Se revisa cada mes con `python herramientas/prueba_en_frio.py`.

## Tres reglas para no responder con un dato muerto
1. **Manda lo más nuevo.** Si dos archivos no dicen lo mismo, gana el de fecha más reciente y se le dicen a {{DUENO}} las dos fechas. Una decisión de `nucleo/decisiones.md` manda sobre un archivo más viejo que ella.
2. **Un número solo sale de `nucleo/oferta-y-precios.md`** (precios) o de `registros/` (lo cobrado y lo pagado). Si otro archivo trae uno distinto, ese archivo está viejo.
3. **Lo que no está escrito se pregunta a {{DUENO}}.** Nunca se rellena. Un campo `PENDIENTE` es algo que todavía no se confirmó.

## Preguntas comunes y dónde está la respuesta
| Pregunta | Dónde |
|---|---|
| ¿Qué hace {{NEGOCIO}} y quién es {{DUENO}}? | `nucleo/tu.md` |
| ¿Qué vende y a qué precio? | `nucleo/oferta-y-precios.md` |
| ¿A quién le vende? | `nucleo/audiencias.md` |
| ¿Cómo habla {{DUENO}}? | `nucleo/voz.md` |
| ¿Quién trabaja en el negocio y con qué cargo? | `nucleo/equipo.md` |
| ¿Qué se decidió y por qué? | `nucleo/decisiones.md` |
| ¿Cómo se ve la marca? | `marca/guia.md`. Lo aprobado y lo corregido: `marca/aprobadas.md` |
| ¿Cómo se ven y suenan sus videos? | `marca/estilo-video.md` |
| ¿Dónde se guarda un pedido, un cobro o un pago? | `registros/README.md`: tablas `.csv`, nunca un `.md` |
| ¿Quién me debe? | `registros/cobros.csv`, cruzado con `registros/pedidos.csv` |
| ¿Qué cosas nunca se hacen sin el OK de {{DUENO}}? | `AGENTS.md`, «Reglas que no se rompen» y «Lo que nada te frena y debes frenar tú» |
| ¿Dónde va una corrección? | `.agents/skills/aprender/SKILL.md` |
| ¿Dónde va un archivo nuevo? | `AGENTS.md`, «Dónde va cada cosa» |
| ¿Qué habilidad se usa para cada pedido? | `AGENTS.md`, «El enrutador» |
| ¿Qué se hizo y en qué estado está? | `trabajo/`, una carpeta por equipo |
| ¿Cómo se conecta una herramienta? | `conexiones/README.md` |
| Pregunta del negocio 1 | PENDIENTE: una pregunta que solo se responde con un archivo de `nucleo/` o de `registros/`, y su fuente |
| Pregunta del negocio 2 | PENDIENTE: la etapa o el estado de algo que cambia, y su fuente |

## Una línea por archivo
**Núcleo**
- `AGENTS.md`: las reglas, el enrutador y el mapa. Se lee primero.
- `EMPIEZA-AQUI.md`: cómo abrirlo y qué pedirle.
- `nucleo/tu.md`: quién es {{DUENO}}, qué quiere lograr y los papeles de la empresa.
- `nucleo/oferta-y-precios.md`: la única fuente de precios.
- `nucleo/audiencias.md`: a quién le vende.
- `nucleo/voz.md`: cómo habla y lo que corrigió.
- `nucleo/equipo.md`: los cargos del equipo.
- `nucleo/decisiones.md`: lo decidido y su porqué, una línea por decisión. Solo se agrega al final.

**Marca y memoria**
- `marca/guia.md`: colores, letras y reglas de la marca.
- `marca/aprobadas.md`: lo visual que aprobó o corrigió, solo se agregan filas.
- `marca/estilo-video.md`: su estilo de video, que crece con lo que aprueba.
- `memoria/persona.md`: cómo le gusta que le hablen y decidan.
- `biblioteca/lo-que-funciona.md`: lo que ya trajo clientes.

**Registros y trabajo**
- `registros/pedidos.csv`, `registros/cobros.csv`, `registros/pagos.csv`: lo que cambia. Columnas en `registros/README.md`.
- `trabajo/`: lo que producen los equipos. Lo que trae datos de personas va en `privado/` y no se sube.
- `archivo/`: lo derogado. No se borra.

**Equipos y habilidades**
- `equipos/<equipo>/`: README, contexto y un archivo por rol. Hay marketing, ventas, operacion y administracion.
- `.agents/skills/`: las habilidades y las puertas (`escribir`, `editar`, `vender`, `administrar`, `ui`), cada una con su `SKILL.md`, su `INDICE.md` de principios y su `por-medio.md`.
- `.claude/skills/`: la copia de la anterior, hecha con `herramientas/sincronizar.py`.

**Herramientas**
- `verificar.py`: comprueba la estructura, las habilidades, los registros y las puertas.
- `herramientas/prueba_en_frio.py` y `herramientas/prueba_en_frio.json`: la prueba mensual de este índice.
- `herramientas/sincronizar.py`: la copia de habilidades.
- `herramientas/guardia_claves.py` y `herramientas/al_cerrar.py`: los dos avisos de Claude Code. El primero impide abrir un archivo de claves. El segundo, al cerrar, lista lo que falta guardar en GitHub y pide registrar lo concluido.
- `conexiones/`: una guía por herramienta. `.env.example` trae los nombres de las claves, sin valores.
