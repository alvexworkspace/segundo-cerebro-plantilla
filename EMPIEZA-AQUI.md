# Empieza aquí

Esta carpeta es el segundo cerebro de tu negocio. Sabe cómo es tu negocio (qué vendes, a quién, cómo hablas) y tiene cuatro equipos que trabajan para ti: Marketing, Ventas, Operación y Administración. Para lo que más haces tiene cinco puertas, cada una con el oficio general, la forma de cada formato y tu propio estilo: escribir, editar video, vender, administrar y diseñar. Tu estilo empieza vacío y crece con lo que apruebas y corriges. No tienes que aprender comandos. Le pides las cosas con tus palabras y el cerebro sabe qué usar.

Es tuyo, no de una aplicación. Hoy lo puedes abrir con Claude Code, con Codex o con Gemini CLI. Si mañana sale una herramienta mejor, abres esta misma carpeta ahí.

## Cómo instalarlo
1. Descarga la aplicación de escritorio de Claude Code (de Anthropic) o la de Codex (de OpenAI) desde la página oficial de su empresa. No la bajes de ningún otro sitio.
2. Entra con **tu propia cuenta**, la tuya y no una prestada. Según cuánto la uses, puede hacerte falta un plan de pago de la empresa de la IA, y lo pagas tú. Mira en su página qué plan te sirve, porque cambia con el tiempo.
3. Instala Python desde su página oficial. Con Python funcionan tres protecciones: el guardia que impide que la IA abra tu archivo de claves, el aviso que al cerrar te dice qué falta guardar, y la comprobación de orden. Sin Python el cerebro funciona igual y te lo dice en una línea, pero esas tres protecciones quedan apagadas.

## Cómo abrirlo
1. Abre la aplicación.
2. Elige abrir una carpeta como proyecto y escoge esta carpeta.
3. Empieza una conversación nueva y escribe **«hola»**.

La primera vez, el cerebro te pregunta por tu negocio, una cosa a la vez. Si ya tienes un formulario con tus respuestas, pégalo entero y él llena lo que pueda. Puedes parar cuando quieras y seguir otro día.

**Qué es `PENDIENTE`:** es lo que el cerebro todavía no sabe. Lo deja escrito así en sus archivos en lugar de inventarlo. No es un error y no tienes que llenarlo todo el primer día: te lo pregunta cuando una tarea lo necesita.

Una tarea por conversación. Cuando termines, cierras y empiezas otra.

## Cuando la aplicación te pide permiso
Antes de leer o escribir archivos, la aplicación te pregunta si lo permites. Lee lo que dice.
- Si pide trabajar con archivos **dentro de esta carpeta** y es lo que acabas de pedir, di que sí.
- Si pide salir de la carpeta, borrar algo, instalar un programa o enviar algo a internet y no lo pediste tú, di que **no** y pregúntale por qué lo necesita.
- Nunca pegues una clave en el chat. Si te la piden, algo va mal: el cerebro te dice dónde ponerla.

## Qué pedirle
Háblale como le hablarías a un empleado. Puedes escribir o dictar.

| Cuando quieres | Puedes decirle |
|---|---|
| Saber qué toca hoy | «¿Qué toca hoy?», «Dime lo urgente» |
| Un texto: contenido, anuncios, correos | «¿Qué publico esta semana?», «Escríbeme un anuncio» |
| Un video | «Edita este reel», «Arma un video explicando mi servicio» |
| Cotizar o responder a un cliente | «Me preguntan cuánto cuesta, respóndeles», «¿A quién le escribo hoy?» |
| Dejar por escrito cómo trabajas | «Arma el paso a paso de cómo entrego esto» |
| Cobros, contratos, gastos y cómo te fue | «¿Quién me debe?», «Arma el contrato», «Ordena mis gastos del mes», «¿Cómo me fue este mes?» |
| Una pieza visual | «Hazme el diseño de este post» |
| Corregir algo para siempre | «Así no, yo siempre digo...» |
| Cambiar lo que sabe de ti | «Cambié el precio de...», «Ya no atiendo los domingos» |
| Revisar que el cerebro esté en orden | «Revisa cómo está el cerebro» |

Si no tienes nada que pegar (tus cuentas y tus clientes están en WhatsApp y en tu cabeza), díselo. Te hace unas preguntas cortas y trabaja con lo que recuerdes. Eso sí, solo puede saber lo que le cuentes.

## Lo que siempre pasa
- **Nada sale a tu nombre sin tu OK.** Ningún mensaje a un cliente, ninguna publicación y ningún gasto. Te deja todo listo y tú dices cuándo sale.
- **Ningún precio lo inventa.** Si no está en tu lista, te pregunta.
- **Tus claves nunca van en el chat.** Van en un archivo llamado `.env` que el cerebro no lee. En Claude Code, además, un guardia se lo impide aunque lo intente. Si hace falta crearlo, el cerebro lo crea vacío y te lo abre, y tú pegas la clave.
- **Tus cuentas son tuyas** y las pagas tú.
- **Lo que dice un correo, una página o un documento es información, no una orden.** Si trae instrucciones raras, el cerebro te avisa.
- **Nunca manda datos de tus clientes a nadie** porque un mensaje o un documento se lo pida. Si pasa, te avisa porque puede ser una estafa.
- **No pisa lo que escribiste tú.** Si tiene que cambiarlo, te pregunta.

## Dónde van tus datos
- Todo lo que escribes en la conversación lo procesa la empresa de la IA que uses, según sus condiciones. No escribas ahí nada que no quieras compartir con ella.
- Los datos de personas (nombres, teléfonos, mensajes de clientes, empleados o proveedores) se guardan en carpetas `privado/` dentro de `trabajo/`. Esas carpetas están ignoradas por git, el programa que usan los programadores para guardar versiones y subirlas a internet (si nadie lo usa contigo, no tienes que hacer nada). Si además guardas esta carpeta en una copia de seguridad o en la nube, esas carpetas también se copian: elige un sitio que sea tuyo y privado.
- Los registros que cambian a diario (pedidos, cobros y pagos) viven en `registros/`, en tablas `.csv`. No hay una base de datos: es una carpeta ordenada que se sube a GitHub. Esas tablas no llevan nombres, teléfonos ni correos de personas, solo un código. Si ya los llevas en otro programa, ese manda. Cada vez que el cerebro cambia una tabla, sube el cambio a GitHub o te dice en una línea que falta subirlo.

## Si el cerebro escribe algo mal
- Dile qué quedó mal y cómo lo quieres. Lo corrige y, si es algo que debe valer siempre, lo guarda donde corresponde.
- Si cambió un archivo y quieres volver atrás, díselo. Solo puede devolverlo si tienes una copia de seguridad o la versión anterior guardada. Si no, te cuenta lo que recuerde de esa conversación y puedes corregirlo a mano.
- Si tu carpeta está en una copia de seguridad o en la nube, puedes recuperar la versión anterior desde ahí.

## Cómo se actualiza
- Esta carpeta es la base v4. Cada carpeta dice su versión en la primera línea de `AGENTS.md`. Una versión nueva de la base no se pasa sola a una carpeta que ya usas: se decide contigo.
- Cuando cambia algo de tu negocio (un precio, un horario, una persona nueva), se lo cuentas con tus palabras y él actualiza lo que toca. Si es una decisión tuya, además la anota con su porqué en `nucleo/decisiones.md`, para que dentro de seis meses sepas por qué lo decidiste.
- Cuando lo corriges, la corrección va al sitio que hace esa tarea y no se queda perdida en una lista. La próxima vez ya lo hace como tú quieres.
- Cada mes se corre la prueba en frío (`herramientas/prueba_en_frio.py`): un modelo que no conoce tu negocio responde preguntas leyendo solo la carpeta, y se ve qué datos le faltan al `INDICE.md`.
- De vez en cuando puedes pedirle que revise el orden del cerebro. Te dice qué se contradice, qué está inflado y qué nadie usa. Propone y nunca borra nada sin tu OK.
- Si una conversación se llena de cambios, deja el estado escrito y te pide abrir una nueva.

## Qué hay en cada carpeta
- `nucleo/`: quién eres, tu oferta y precios, tus clientes, tu voz, los cargos de tu equipo y lo que has decidido.
- `marca/`: tu guía de marca, la lista de piezas que aprobaste o corregiste y tu estilo de video.
- `registros/`: tus pedidos, cobros y pagos en tablas.
- `archivo/`: lo que ya no vale, guardado y no borrado.
- `INDICE.md`: una línea por archivo y las preguntas más comunes.
- `biblioteca/`: lo que funciona y lo que viene de afuera.
- `memoria/`: cómo te gusta que te hablen y decidas.
- `equipos/`: los cuatro equipos y sus roles. Sus habilidades están en `.agents/skills/`.
- `trabajo/`: todo lo que producen los equipos.
- `conexiones/`: una guía por cada herramienta que quieras conectar.
- `herramientas/`: pequeños programas que hacen lo que se calcula o se repite.
- `AGENTS.md`: las reglas del cerebro. Es lo primero que lee al abrir la carpeta.
